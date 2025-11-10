from __future__ import annotations

import pyodbc
from dataclasses import dataclass
from datetime import date
from typing import List, Optional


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
    ) -> None:
        self._connection_string = connection_string
        self._connect_timeout = connect_timeout
        self._query_timeout = query_timeout

    def _get_connection(self) -> pyodbc.Connection:
        """Create and return a pyodbc connection to SQL Server.
        
        Note: Connection timeout is set via the timeout parameter.
        Query timeout is not directly settable in pyodbc, but connection
        timeout provides reasonable protection against hanging connections.
        """
        return pyodbc.connect(
            self._connection_string,
            timeout=self._connect_timeout,
            autocommit=False,
        )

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

