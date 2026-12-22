import logging
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import oracledb

from app.models.schemas import (
    AnalysisResponse,
    ColumnMetadata,
    ConnectionRequest,
    ForeignKeyMetadata,
    FunctionalDependency,
    KeyMetadata,
    TableSummary,
)
from app.services.normalizer_engine import (
    analyze_normal_forms,
    build_3nf_recommendation,
    build_ddl,
)

logger = logging.getLogger(__name__)
_IDENTIFIER_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


class OracleOperationError(Exception):
    pass


def _connect(credentials: ConnectionRequest) -> oracledb.Connection:
    dsn = f"{credentials.host}:{credentials.port}/{credentials.service_name}"
    try:
        return oracledb.connect(
            user=credentials.username,
            password=credentials.password,
            dsn=dsn,
            tcp_connect_timeout=credentials.timeout,
        )
    except oracledb.Error as exc:
        logger.warning("Oracle connection failed.")
        raise OracleOperationError("Could not connect to Oracle. Check the connection details.") from exc


def _quote_identifier(identifier: str) -> str:
    if not identifier or len(identifier) > 128 or _IDENTIFIER_CONTROL_CHARS.search(identifier):
        raise OracleOperationError("Oracle returned an unsupported identifier.")
    return '"' + identifier.replace('"', '""') + '"'


def _serialize_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, bytes):
        return value[:1000].decode("utf-8", errors="replace")
    if hasattr(value, "read"):
        return value.read(1, 1000)
    return str(value)


def list_tables(credentials: ConnectionRequest) -> list[TableSummary]:
    connection = _connect(credentials)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT table_name, num_rows FROM user_tables ORDER BY table_name"
            )
            return [
                TableSummary(name=name, row_count=row_count)
                for name, row_count in cursor.fetchall()
            ]
    except oracledb.Error as exc:
        logger.exception("Could not list Oracle tables.")
        raise OracleOperationError("Connected to Oracle, but could not list schema tables.") from exc
    finally:
        connection.close()


def analyze_table(
    credentials: ConnectionRequest,
    table_name: str,
    dependencies: list[FunctionalDependency],
) -> AnalysisResponse:
    connection = _connect(credentials)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT table_name FROM user_tables WHERE table_name = :table_name",
                table_name=table_name,
            )
            table_row = cursor.fetchone()
            if table_row is None:
                raise OracleOperationError("The requested table was not found in the connected schema.")
            actual_table_name = table_row[0]

            cursor.execute(
                """
                SELECT column_name, data_type, nullable, column_id,
                       data_length, data_precision, data_scale, char_length, char_used
                FROM user_tab_columns
                WHERE table_name = :table_name
                ORDER BY column_id
                """,
                table_name=actual_table_name,
            )
            raw_columns = cursor.fetchall()
            columns = [
                ColumnMetadata(
                    name=row[0],
                    data_type=row[1],
                    nullable=row[2] == "Y",
                    position=row[3],
                )
                for row in raw_columns
            ]

            cursor.execute(
                """
                SELECT c.constraint_name, c.constraint_type, cc.column_name, cc.position
                FROM user_constraints c
                JOIN user_cons_columns cc ON cc.constraint_name = c.constraint_name
                WHERE c.table_name = :table_name
                  AND c.constraint_type IN ('P', 'U')
                ORDER BY c.constraint_name, cc.position
                """,
                table_name=actual_table_name,
            )
            key_rows = cursor.fetchall()
            key_groups: dict[str, dict[str, Any]] = {}
            for name, kind, column, _position in key_rows:
                group = key_groups.setdefault(name, {"kind": kind, "columns": []})
                group["columns"].append(column)
            keys = [
                KeyMetadata(
                    name=name,
                    columns=group["columns"],
                    kind="primary" if group["kind"] == "P" else "unique",
                )
                for name, group in key_groups.items()
            ]

            cursor.execute(
                """
                SELECT c.constraint_name, cc.column_name, rc.table_name,
                       rcc.column_name, cc.position
                FROM user_constraints c
                JOIN user_cons_columns cc ON cc.constraint_name = c.constraint_name
                JOIN user_constraints rc ON rc.constraint_name = c.r_constraint_name
                JOIN user_cons_columns rcc
                  ON rcc.constraint_name = rc.constraint_name
                 AND rcc.position = cc.position
                WHERE c.table_name = :table_name
                  AND c.constraint_type = 'R'
                ORDER BY c.constraint_name, cc.position
                """,
                table_name=actual_table_name,
            )
            foreign_key_rows = cursor.fetchall()
            foreign_key_groups: dict[str, dict[str, Any]] = {}
            for name, column, referenced_table, referenced_column, _position in foreign_key_rows:
                group = foreign_key_groups.setdefault(
                    name,
                    {
                        "columns": [],
                        "referenced_table": referenced_table,
                        "referenced_columns": [],
                    },
                )
                group["columns"].append(column)
                group["referenced_columns"].append(referenced_column)
            foreign_keys = [
                ForeignKeyMetadata(name=name, **group)
                for name, group in foreign_key_groups.items()
            ]

            quoted_table = _quote_identifier(actual_table_name)
            cursor.execute(f"SELECT * FROM {quoted_table} WHERE ROWNUM <= :sample_limit", sample_limit=5)
            sample_rows = [
                {
                    columns[index].name: _serialize_value(value)
                    for index, value in enumerate(row)
                }
                for row in cursor.fetchall()
            ]

        forms, findings = analyze_normal_forms(
            [column.name for column in columns],
            [key.columns for key in keys],
            dependencies,
        )
        ddl_columns = [
            {
                "name": row[0],
                "data_type": row[1],
                "data_length": row[4],
                "data_precision": row[5],
                "data_scale": row[6],
                "char_length": row[7],
                "char_used": row[8],
                "nullable": row[2] == "Y",
            }
            for row in raw_columns
        ]
        recommended_tables, recommended_ddl = build_3nf_recommendation(
            actual_table_name,
            ddl_columns,
            [key.columns for key in keys],
            dependencies,
        )
        return AnalysisResponse(
            table=actual_table_name,
            columns=columns,
            keys=keys,
            foreign_keys=foreign_keys,
            sample_rows=sample_rows,
            normal_forms=forms,
            findings=findings,
            ddl=build_ddl(actual_table_name, ddl_columns, keys, foreign_keys),
            recommended_tables=recommended_tables,
            recommended_ddl=recommended_ddl,
        )
    except oracledb.Error as exc:
        logger.exception("Could not analyze Oracle table.")
        raise OracleOperationError("Could not read the requested table metadata or sample rows.") from exc
    finally:
        connection.close()
