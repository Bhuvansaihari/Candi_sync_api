from __future__ import annotations

import pyodbc
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from queue import Empty, Full, Queue
from threading import Lock
from typing import Iterator, List, Optional


pyodbc.pooling = True


@dataclass
class CandidateRecord:
    candidate_id: int
    first_name: Optional[str]
    last_name: Optional[str]
    email: Optional[str]
    password: Optional[str]
    birth_date: Optional[date]
    ssn: Optional[str]
    over_18_age: Optional[bool]
    mobile: Optional[str]
    home: Optional[str]
    work: Optional[str]
    work_ext: Optional[str]
    relocation: Optional[bool]


class SQLServerRepository:
    """Repository for fetching candidates from SQL Server."""

    def __init__(
        self,
        connection_string: str,
        connect_timeout: int = 5,
        query_timeout: int = 10,
        pool_size: int = 15,
        max_overflow: int = 5,
    ) -> None:
        self._connection_string = connection_string
        self._connect_timeout = connect_timeout
        self._query_timeout = query_timeout
        self._pool_size = pool_size
        self._max_overflow = max_overflow
        self._pool: Queue[pyodbc.Connection] = Queue(maxsize=pool_size)
        self._lock = Lock()
        self._total_connections = 0

    def _create_connection(self) -> pyodbc.Connection:
        connection = pyodbc.connect(
            self._connection_string,
            timeout=self._connect_timeout,
            autocommit=False,
        )
        connection.timeout = self._query_timeout
        return connection

    def _acquire(self) -> pyodbc.Connection:
        try:
            return self._pool.get_nowait()
        except Empty:
            with self._lock:
                if self._total_connections < (self._pool_size + self._max_overflow):
                    connection = self._create_connection()
                    self._total_connections += 1
                    return connection
        # Wait for an available connection
        return self._pool.get()

    def _release(self, connection: pyodbc.Connection) -> None:
        try:
            connection.rollback()
        except pyodbc.Error:
            # Connection is no longer usable
            try:
                connection.close()
            except pyodbc.Error:
                pass
            with self._lock:
                self._total_connections = max(0, self._total_connections - 1)
            return

        try:
            self._pool.put_nowait(connection)
        except Full:
            # Pool is full; close extra connections
            try:
                connection.close()
            except pyodbc.Error:
                pass
            with self._lock:
                self._total_connections = max(0, self._total_connections - 1)

    @contextmanager
    def _get_connection(self) -> Iterator[pyodbc.Connection]:
        connection = self._acquire()
        try:
            yield connection
        finally:
            self._release(connection)

    def fetch_candidates_by_email(self, email: str) -> List[CandidateRecord]:
        query = """
            SELECT
                CandidateID,
                FirstName,
                LastName,
                Email,
                Password,
                Birthdate,
                SSN,
                Over18Age,
                Mobile,
                Home,
                Work,
                WorkExt,
                Relocation
            FROM TalentArbor.dbo.CandidateMaster WITH (NOLOCK)
            WHERE UPPER(Email) = UPPER(?)
        """
        with self._get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute(query, email)
            rows = cursor.fetchall()

        return [
            CandidateRecord(
                candidate_id=row.CandidateID,
                first_name=row.FirstName,
                last_name=row.LastName,
                email=row.Email,
                password=row.Password,
                birth_date=row.Birthdate if row.Birthdate else None,
                ssn=row.SSN,
                over_18_age=bool(row.Over18Age) if row.Over18Age is not None else None,
                mobile=row.Mobile,
                home=row.Home,
                work=row.Work,
                work_ext=row.WorkExt,
                relocation=bool(row.Relocation) if row.Relocation is not None else None,
            )
            for row in rows
        ]

