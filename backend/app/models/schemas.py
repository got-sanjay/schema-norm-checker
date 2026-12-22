from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class ConnectionRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(max_length=1024)
    host: str = Field(min_length=1, max_length=253)
    port: int = Field(default=1521, ge=1, le=65535)
    service_name: str = Field(min_length=1, max_length=128)
    timeout: float = Field(default=5, gt=0, le=30)

    @field_validator("host")
    @classmethod
    def validate_host(cls, value: str) -> str:
        import re

        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", value):
            raise ValueError("Host must be a hostname or IPv4 address.")
        return value

    @field_validator("service_name")
    @classmethod
    def validate_service_name(cls, value: str) -> str:
        import re

        if not re.fullmatch(r"[A-Za-z0-9_.-]+", value):
            raise ValueError("Service name may contain letters, numbers, '.', '_' or '-'.")
        return value


class TableSummary(BaseModel):
    name: str
    row_count: int | None = None


class ConnectResponse(BaseModel):
    connected: Literal[True] = True
    username: str
    tables: list[TableSummary]


class FunctionalDependency(BaseModel):
    determinant: list[str] = Field(min_length=1)
    dependent: list[str] = Field(min_length=1)


class AnalysisRequest(BaseModel):
    connection: ConnectionRequest
    dependencies: list[FunctionalDependency] = Field(default_factory=list)


class ColumnMetadata(BaseModel):
    name: str
    data_type: str
    nullable: bool
    position: int


class KeyMetadata(BaseModel):
    name: str
    columns: list[str]
    kind: Literal["primary", "unique"]


class ForeignKeyMetadata(BaseModel):
    name: str
    columns: list[str]
    referenced_table: str
    referenced_columns: list[str]


class NormalFormResult(BaseModel):
    form: Literal["1NF", "2NF", "3NF", "BCNF"]
    status: Literal["passed", "violated", "not_assessed"]
    reason: str


class RecommendedTable(BaseModel):
    name: str
    columns: list[str]
    primary_key: list[str]


class AnalysisResponse(BaseModel):
    table: str
    columns: list[ColumnMetadata]
    keys: list[KeyMetadata]
    foreign_keys: list[ForeignKeyMetadata]
    sample_rows: list[dict[str, Any]]
    normal_forms: list[NormalFormResult]
    findings: list[str]
    ddl: str
    recommended_tables: list[RecommendedTable] = Field(default_factory=list)
    recommended_ddl: str | None = None
