import itertools
import re
from typing import Any

from app.models.schemas import (
    ForeignKeyMetadata,
    FunctionalDependency,
    KeyMetadata,
    NormalFormResult,
    RecommendedTable,
)


def _normalize_columns(values: list[str], columns: set[str]) -> frozenset[str]:
    normalized = frozenset(value.strip().upper() for value in values)
    unknown = normalized - columns
    if not normalized or unknown:
        names = ", ".join(sorted(unknown)) or "empty dependency"
        raise ValueError(f"Functional dependency references invalid column(s): {names}.")
    return normalized


def _closure(
    attributes: frozenset[str],
    dependencies: list[tuple[frozenset[str], frozenset[str]]],
) -> frozenset[str]:
    result = set(attributes)
    changed = True
    while changed:
        changed = False
        for determinant, dependent in dependencies:
            if determinant.issubset(result) and not dependent.issubset(result):
                result.update(dependent)
                changed = True
    return frozenset(result)


def _candidate_keys(
    attributes: frozenset[str],
    declared_keys: list[frozenset[str]],
    dependencies: list[tuple[frozenset[str], frozenset[str]]],
) -> list[frozenset[str]]:
    keys: list[frozenset[str]] = []
    for candidate in sorted(set(declared_keys), key=lambda key: (len(key), sorted(key))):
        if not any(key.issubset(candidate) for key in keys):
            keys.append(candidate)
    if dependencies and len(attributes) <= 16:
        ordered = sorted(attributes)
        for size in range(1, len(ordered) + 1):
            for combination in itertools.combinations(ordered, size):
                candidate = frozenset(combination)
                if any(key.issubset(candidate) for key in keys):
                    continue
                if _closure(candidate, dependencies) == attributes:
                    keys.append(candidate)
    minimal_keys: list[frozenset[str]] = []
    for candidate in sorted(set(keys), key=lambda key: (len(key), sorted(key))):
        if not any(key.issubset(candidate) for key in minimal_keys):
            minimal_keys.append(candidate)
    return minimal_keys


def analyze_normal_forms(
    column_names: list[str],
    declared_keys: list[list[str]],
    declared_dependencies: list[Any],
) -> tuple[list[NormalFormResult], list[str]]:
    columns = frozenset(name.upper() for name in column_names)
    dependencies = []
    for item in declared_dependencies:
        determinant = _normalize_columns(item.determinant, set(columns))
        dependent = _normalize_columns(item.dependent, set(columns))
        if dependent - determinant:
            dependencies.append((determinant, dependent))
    keys = [
        _normalize_columns(key, set(columns))
        for key in declared_keys
        if key
    ]
    candidate_keys = _candidate_keys(columns, keys, dependencies)
    prime_attributes = frozenset().union(*candidate_keys) if candidate_keys else frozenset()

    first_nf = NormalFormResult(
        form="1NF",
        status="passed",
        reason=(
            "Oracle exposes the table as rows and columns. Embedded lists or repeated values "
            "inside text fields cannot be verified automatically."
        ),
    )

    if not candidate_keys:
        second_nf = NormalFormResult(
            form="2NF",
            status="not_assessed",
            reason="No declared or dependency-derived candidate key is available.",
        )
    elif not any(len(key) > 1 for key in candidate_keys):
        second_nf = NormalFormResult(
            form="2NF",
            status="passed",
            reason="No composite candidate key exists, so partial-key dependencies cannot occur.",
        )
    elif not dependencies:
        second_nf = NormalFormResult(
            form="2NF",
            status="not_assessed",
            reason="Composite candidate keys exist, but no functional dependencies were provided.",
        )
    else:
        partial_dependencies = [
            (determinant, dependent)
            for determinant, dependent in dependencies
            if any(determinant < key for key in candidate_keys)
            and any(attribute not in prime_attributes for attribute in dependent - determinant)
        ]
        second_nf = NormalFormResult(
            form="2NF",
            status="violated" if partial_dependencies else "passed",
            reason=(
                "A non-prime attribute depends on part of a candidate key."
                if partial_dependencies
                else "No partial dependency on a proper subset of a candidate key was found."
            ),
        )

    if not dependencies:
        third_nf = NormalFormResult(
            form="3NF",
            status="not_assessed",
            reason="Functional dependencies are required to assess transitive dependencies.",
        )
        bcnf = NormalFormResult(
            form="BCNF",
            status="not_assessed",
            reason="Functional dependencies are required to assess whether every determinant is a superkey.",
        )
    else:
        nontrivial_dependencies = [
            (determinant, dependent - determinant)
            for determinant, dependent in dependencies
            if dependent - determinant
        ]

        def is_superkey(determinant: frozenset[str]) -> bool:
            return (
                any(key.issubset(determinant) for key in candidate_keys)
                or _closure(determinant, dependencies) == columns
            )

        third_nf_violations = [
            (determinant, dependent)
            for determinant, dependent in nontrivial_dependencies
            if not is_superkey(determinant)
            and any(attribute not in prime_attributes for attribute in dependent)
        ]
        bcnf_violations = [
            (determinant, dependent)
            for determinant, dependent in nontrivial_dependencies
            if not is_superkey(determinant)
        ]
        third_nf = NormalFormResult(
            form="3NF",
            status="violated" if third_nf_violations else "passed",
            reason=(
                "A non-prime attribute depends on a determinant that is not a superkey."
                if third_nf_violations
                else "No 3NF-violating functional dependency was found in the supplied rules."
            ),
        )
        bcnf = NormalFormResult(
            form="BCNF",
            status="violated" if bcnf_violations else "passed",
            reason=(
                "A non-trivial functional dependency has a determinant that is not a superkey."
                if bcnf_violations
                else "Every supplied non-trivial dependency has a superkey as its determinant."
            ),
        )

    forms = [first_nf, second_nf, third_nf, bcnf]
    findings = [
        f"{form.form}: {form.reason}"
        for form in forms
        if form.status != "passed"
    ]
    if not dependencies:
        findings.append(
            "Normal-form results beyond key-based checks are provisional until functional dependencies are supplied."
        )
    return forms, findings


def _minimal_cover(
    dependencies: list[tuple[frozenset[str], frozenset[str]]],
) -> list[tuple[frozenset[str], frozenset[str]]]:
    cover = [
        (determinant, frozenset({attribute}))
        for determinant, dependent in dependencies
        for attribute in dependent
        if attribute not in determinant
    ]

    for index, (determinant, dependent) in enumerate(cover):
        for attribute in sorted(determinant):
            reduced = determinant - {attribute}
            other_rules = cover[:index] + cover[index + 1 :]
            if dependent.issubset(_closure(reduced, other_rules)):
                cover[index] = (reduced, dependent)
                determinant = reduced

    index = 0
    while index < len(cover):
        rule = cover[index]
        other_rules = cover[:index] + cover[index + 1 :]
        if rule[1].issubset(_closure(rule[0], other_rules)):
            cover.pop(index)
        else:
            index += 1

    combined: dict[frozenset[str], set[str]] = {}
    for determinant, dependent in cover:
        combined.setdefault(determinant, set()).update(dependent)
    return [
        (determinant, frozenset(dependent))
        for determinant, dependent in combined.items()
    ]


def _sql_identifier(value: str) -> str:
    if not value or len(value) > 128 or any(ord(char) < 32 for char in value):
        raise ValueError("Unsupported Oracle identifier in metadata.")
    return '"' + value.replace('"', '""') + '"'


def _column_type(column: dict[str, Any]) -> str:
    data_type = str(column["data_type"]).upper()
    if data_type in {"VARCHAR2", "CHAR", "NVARCHAR2", "NCHAR"}:
        length = column.get("char_length") if column.get("char_used") in {"C", "c"} else column.get("data_length")
        unit = " CHAR" if column.get("char_used") in {"C", "c"} else ""
        if not length:
            raise ValueError(f"Missing length metadata for Oracle type {data_type}.")
        return f"{data_type}({int(length)}{unit})"
    if data_type == "RAW":
        return f"RAW({int(column['data_length'])})"
    if data_type == "NUMBER":
        precision = column.get("data_precision")
        scale = column.get("data_scale")
        if precision is None:
            return "NUMBER"
        return f"NUMBER({int(precision)}" + (f",{int(scale)}" if scale is not None else "") + ")"
    if data_type in {
        "DATE", "CLOB", "NCLOB", "BLOB", "BFILE", "XMLTYPE",
        "BINARY_FLOAT", "BINARY_DOUBLE", "FLOAT", "LONG", "LONG RAW",
        "ROWID", "UROWID", "JSON",
    }:
        return data_type
    if re.fullmatch(r"TIMESTAMP(?:\(\d+\))?(?: WITH (?:LOCAL )?TIME ZONE)?", data_type):
        return data_type
    if re.fullmatch(r"INTERVAL (?:YEAR\(\d+\) TO MONTH|DAY\(\d+\) TO SECOND(?:\(\d+\))?)", data_type):
        return data_type
    raise ValueError(f"DDL generation does not support Oracle type {data_type}.")


def build_ddl(
    table_name: str,
    columns: list[dict[str, Any]],
    keys: list[KeyMetadata],
    foreign_keys: list[ForeignKeyMetadata],
) -> str:
    definitions = []
    for column in columns:
        definition = f"  {_sql_identifier(column['name'])} {_column_type(column)}"
        if not column["nullable"]:
            definition += " NOT NULL"
        definitions.append(definition)
    for key in keys:
        constraint_type = "PRIMARY KEY" if key.kind == "primary" else "UNIQUE"
        key_columns = ", ".join(_sql_identifier(column) for column in key.columns)
        definitions.append(
            f"  CONSTRAINT {_sql_identifier(key.name)} {constraint_type} ({key_columns})"
        )

    statements = [
        f"CREATE TABLE {_sql_identifier(table_name)} (\n"
        + ",\n".join(definitions)
        + "\n);"
    ]
    for foreign_key in foreign_keys:
        local_columns = ", ".join(_sql_identifier(column) for column in foreign_key.columns)
        referenced_columns = ", ".join(
            _sql_identifier(column) for column in foreign_key.referenced_columns
        )
        statements.append(
            f"ALTER TABLE {_sql_identifier(table_name)} ADD CONSTRAINT "
            f"{_sql_identifier(foreign_key.name)} FOREIGN KEY ({local_columns}) "
            f"REFERENCES {_sql_identifier(foreign_key.referenced_table)} ({referenced_columns});"
        )
    return "\n\n".join(statements)


def build_3nf_recommendation(
    table_name: str,
    columns: list[dict[str, Any]],
    declared_keys: list[list[str]],
    declared_dependencies: list[FunctionalDependency],
) -> tuple[list[RecommendedTable], str | None]:
    if not declared_dependencies or not columns:
        return [], None

    attribute_names = frozenset(str(column["name"]).upper() for column in columns)
    dependencies = []
    for item in declared_dependencies:
        determinant = _normalize_columns(item.determinant, set(attribute_names))
        dependent = _normalize_columns(item.dependent, set(attribute_names))
        if dependent - determinant:
            dependencies.append((determinant, dependent))
    cover = _minimal_cover(dependencies)
    if not cover:
        return [], None
    keys = [
        _normalize_columns(key, set(attribute_names))
        for key in declared_keys
        if key
    ]
    candidate_keys = _candidate_keys(attribute_names, keys, cover)
    if not candidate_keys:
        candidate_keys = [attribute_names]

    relation_keys: dict[frozenset[str], set[frozenset[str]]] = {}
    for determinant, dependent in cover:
        relation = determinant | dependent
        relation_keys.setdefault(relation, set()).add(determinant)
    if not any(key.issubset(relation) for relation in relation_keys for key in candidate_keys):
        relation_keys.setdefault(candidate_keys[0], set()).add(candidate_keys[0])

    relations = [
        relation
        for relation in relation_keys
        if not any(relation < other for other in relation_keys)
    ]
    source_columns = {
        str(column["name"]).upper(): column
        for column in columns
    }
    original_order = [str(column["name"]).upper() for column in columns]
    recommended_tables: list[RecommendedTable] = []
    ddl_statements: list[str] = []

    for index, relation in enumerate(relations, start=1):
        relation_name = f"{table_name[:120]}_N{index}"
        ordered_columns = [name for name in original_order if name in relation]
        possible_keys = relation_keys[relation]
        primary_key = min(
            possible_keys,
            key=lambda key: (len(key), sorted(key)),
        )
        key_columns = [name for name in ordered_columns if name in primary_key]
        recommended_tables.append(
            RecommendedTable(
                name=relation_name,
                columns=[source_columns[name]["name"] for name in ordered_columns],
                primary_key=[source_columns[name]["name"] for name in key_columns],
            )
        )
        key_metadata = [
            KeyMetadata(
                name=f"PK_{relation_name}"[:128],
                columns=key_columns,
                kind="primary",
            )
        ]
        ddl_statements.append(
            build_ddl(
                relation_name,
                [source_columns[name] for name in ordered_columns],
                key_metadata,
                [],
            )
        )

    return recommended_tables, "\n\n".join(ddl_statements)
