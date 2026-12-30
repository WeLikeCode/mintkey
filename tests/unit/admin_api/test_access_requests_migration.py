"""
Unit tests: the access-request changelog and Core table.

Requirement: agent-access-requests › The schema stores access requests

  - the changelog creates `service_access_requests` with its columns, the
    checks, the indexes, RLS and the grant (`032-service-access-requests.yaml`)
  - the master changelog includes it exactly once, and the ORM mirror
    `mintkey_models/db.py` gains `ServiceAccessRequest` while
    `tests/architecture/test_rls_coverage.py` lists it in `TENANT_SCOPED`.

Sources:
  - `openspec/changes/agent-access-requests/specs/agent-access-requests/spec.md`
    — The schema stores access requests
  - `openspec/changes/agent-access-requests/design.md` — D2, D5, Failure cases
"""
from __future__ import annotations

import ast
import importlib.util
import re
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from sqlalchemy import Text
from sqlalchemy.dialects.postgresql import ARRAY

REPO_ROOT = Path(__file__).resolve().parents[3]
CHANGELOG_DIR = REPO_ROOT / "apps" / "admin-api" / "db" / "changelog"
MIGRATION_FILE = CHANGELOG_DIR / "032-service-access-requests.yaml"
MASTER_FILE = CHANGELOG_DIR / "db.changelog-master.yaml"
MODELS_SRC = REPO_ROOT / "packages" / "python" / "mintkey-models"
RLS_TEST = REPO_ROOT / "tests" / "architecture" / "test_rls_coverage.py"
TABLE = "service_access_requests"

if str(MODELS_SRC) not in sys.path:
    sys.path.insert(0, str(MODELS_SRC))

EXPECTED_COLUMN_TYPES = {
    "id": "UUID",
    "tenant_id": "UUID",
    "service_id": "UUID",
    "requester_agent_id": "UUID",
    "actions": "TEXT[]",
    "reason": "TEXT",
    "requested_ttl_seconds": "INTEGER",
    "status": "TEXT",
    "decided_by_type": "TEXT",
    "decided_by_id": "UUID",
    "decided_at": "TIMESTAMPTZ",
    "decision_note": "TEXT",
    "grant_id": "UUID",
    "created_at": "TIMESTAMPTZ",
    "pending_until": "TIMESTAMPTZ",
}

NULLABLE_COLUMNS = {
    "reason",
    "decided_by_type",
    "decided_by_id",
    "decided_at",
    "decision_note",
    "grant_id",
}

SQL_CHECKS = (
    "cardinality(actions) = 1",
    "char_length(reason) <= 500",
    "char_length(decision_note) <= 500",
    "requested_ttl_seconds between 60 and 7776000",
    "status in ('pending', 'approved', 'denied', 'cancelled', 'expired')",
    "decided_by_type in ('operator', 'agent')",
)

_SQL_INDEX_RE = re.compile(
    r"create\s+(unique\s+)?index\s+([a-z0-9_]+)\s+on\s+([a-z0-9_.]+)\s*"
    r"\(([^)]*)\)([^;]*)"
)


def _normalise(text: str) -> str:
    """Lower-case and collapse runs of whitespace so fragments match."""
    return " ".join(text.lower().split())


def _normalise_type(column: dict[str, Any]) -> str:
    return str(column.get("type", "")).strip().upper().replace(" ", "")


def _change_sets(changelog: Any) -> list[dict[str, Any]]:
    return [
        entry["changeSet"]
        for entry in changelog["databaseChangeLog"]
        if isinstance(entry, dict) and "changeSet" in entry
    ]


def _all_changes(changelog: Any) -> list[dict[str, Any]]:
    changes: list[dict[str, Any]] = []
    for change_set in _change_sets(changelog):
        for change in change_set.get("changes") or []:
            if isinstance(change, dict):
                changes.append(change)
    return changes


def _create_table(changelog: Any) -> dict[str, Any] | None:
    for change in _all_changes(changelog):
        create = change.get("createTable")
        if (
            isinstance(create, dict)
            and str(create.get("tableName", "")).split(".")[-1] == TABLE
        ):
            return create
    return None


def _table_columns(changelog: Any) -> dict[str, dict[str, Any]]:
    create = _create_table(changelog)
    assert create is not None, (
        f"the changelog has no createTable for {TABLE}"
    )
    columns: dict[str, dict[str, Any]] = {}
    for entry in create.get("columns") or []:
        if not isinstance(entry, dict):
            continue
        column = entry.get("column")
        if isinstance(column, dict) and "name" in column:
            columns[str(column["name"])] = column
    return columns


def _default_value(column: dict[str, Any]) -> str:
    for key in ("defaultValue", "defaultValueComputed", "defaultValueNumeric"):
        if key in column:
            return str(column[key]).strip().strip("'\"").lower()
    return ""


def _constraint(column: dict[str, Any], name: str) -> Any:
    constraints = column.get("constraints") or {}
    if not isinstance(constraints, dict):
        return None
    return constraints.get(name)


def _column_names(value: Any) -> set[str]:
    if isinstance(value, str):
        return {part.strip() for part in value.split(",") if part.strip()}
    if isinstance(value, list):
        return {str(part).strip() for part in value if str(part).strip()}
    return set()


def _sql_texts(changelog: Any) -> list[str]:
    texts: list[str] = []
    for change in _all_changes(changelog):
        sql = change.get("sql")
        if isinstance(sql, dict) and isinstance(sql.get("sql"), str):
            texts.append(_normalise(sql["sql"]))
    return texts


def _has_primary_key(changelog: Any, column: dict[str, Any], name: str) -> bool:
    if _constraint(column, "primaryKey") is True:
        return True
    for change in _all_changes(changelog):
        primary_key = change.get("addPrimaryKey")
        if not isinstance(primary_key, dict):
            continue
        if str(primary_key.get("tableName", "")).split(".")[-1] != TABLE:
            continue
        if name in _column_names(primary_key.get("columnNames")):
            return True
    return False


def _foreign_key_from_column(
    column: dict[str, Any],
) -> tuple[str, str | None] | None:
    constraints = column.get("constraints") or {}
    if not isinstance(constraints, dict):
        return None
    references = constraints.get("references")
    if not references:
        return None
    referenced = str(references).split("(")[0].strip().strip('"')
    on_delete = constraints.get("onDelete")
    if constraints.get("deleteCascade") is True:
        on_delete = "CASCADE"
    return (
        referenced.split(".")[-1].lower(),
        str(on_delete).strip().upper() if on_delete else None,
    )


def _foreign_keys(changelog: Any) -> dict[str, tuple[str, str | None]]:
    foreign_keys: dict[str, tuple[str, str | None]] = {}
    for name, column in _table_columns(changelog).items():
        from_column = _foreign_key_from_column(column)
        if from_column is not None:
            foreign_keys[name] = from_column
    for change in _all_changes(changelog):
        constraint = change.get("addForeignKeyConstraint")
        if not isinstance(constraint, dict):
            continue
        if str(constraint.get("baseTableName", "")).split(".")[-1] != TABLE:
            continue
        referenced = (
            str(constraint.get("referencedTableName", ""))
            .strip()
            .strip('"')
            .split(".")[-1]
            .lower()
        )
        on_delete = constraint.get("onDelete")
        value = str(on_delete).strip().upper() if on_delete else None
        for name in _column_names(constraint.get("baseColumnNames")):
            foreign_keys[name] = (referenced, value)
    return foreign_keys


def _index_definitions(changelog: Any) -> list[dict[str, Any]]:
    definitions: list[dict[str, Any]] = []
    for change in _all_changes(changelog):
        index = change.get("createIndex")
        if not isinstance(index, dict):
            continue
        columns: list[str] = []
        for entry in index.get("columns") or []:
            if not isinstance(entry, dict):
                continue
            column = entry.get("column")
            if isinstance(column, dict) and "name" in column:
                columns.append(str(column["name"]))
            elif "name" in entry:
                columns.append(str(entry["name"]))
        definitions.append(
            {
                "name": str(index.get("indexName", "")),
                "table": str(index.get("tableName", "")),
                "columns": columns,
                "unique": bool(index.get("unique", False)),
                "where": _normalise(str(index.get("where", ""))),
            }
        )
    for text in _sql_texts(changelog):
        for match in _SQL_INDEX_RE.finditer(text):
            definitions.append(
                {
                    "name": match.group(2),
                    "table": match.group(3),
                    "columns": [
                        column.strip()
                        for column in match.group(4).split(",")
                        if column.strip()
                    ],
                    "unique": match.group(1) is not None,
                    "where": _normalise(match.group(5)),
                }
            )
    return definitions


def _rls_sql(changelog: Any) -> str:
    texts = [
        text
        for text in _sql_texts(changelog)
        if "enable row level security" in text and TABLE in text
    ]
    return " ".join(texts)


def _tenant_scoped_names(source: str) -> set[str]:
    tree = ast.parse(source)
    value: ast.expr | None = None
    for node in tree.body:
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "TENANT_SCOPED"
        ):
            value = node.value
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "TENANT_SCOPED":
                    value = node.value
    assert value is not None, "test_rls_coverage.py defines no TENANT_SCOPED"
    if isinstance(value, ast.Call) and value.args:
        value = value.args[0]
    if isinstance(value, (ast.List, ast.Set, ast.Tuple)):
        return {str(ast.literal_eval(element)) for element in value.elts}
    return {str(name) for name in ast.literal_eval(value)}


@pytest.mark.l4("C-589afffe")
def test_C_589afffe_changelog_creates_the_request_table() -> None:
    assert MIGRATION_FILE.is_file(), (
        f"missing changelog {MIGRATION_FILE.name}: {TABLE} is never created"
    )
    changelog = yaml.safe_load(MIGRATION_FILE.read_text(encoding="utf-8"))
    assert isinstance(changelog, dict), "the changelog must parse as a YAML mapping"

    columns = _table_columns(changelog)
    assert set(columns) == set(EXPECTED_COLUMN_TYPES), (
        "the createTable columns differ from the spec: "
        f"{sorted(set(columns) ^ set(EXPECTED_COLUMN_TYPES))}"
    )

    for name, expected_type in EXPECTED_COLUMN_TYPES.items():
        actual_type = _normalise_type(columns[name])
        if name == "actions":
            assert actual_type in {"TEXT[]", "TEXTARRAY"}, (
                "actions must be a TEXT[] column"
            )
        else:
            assert actual_type == expected_type, (
                f"{name} must be a {expected_type} column, got {actual_type}"
            )
        nullable = _constraint(columns[name], "nullable")
        if name in NULLABLE_COLUMNS:
            assert nullable is not False, f"{name} must be nullable"
        else:
            assert nullable is False, f"{name} must be NOT NULL"

    assert _has_primary_key(changelog, columns["id"], "id"), (
        "id must be the primary key"
    )
    assert _default_value(columns["status"]) == "pending", (
        "status must default to pending"
    )
    assert _default_value(columns["created_at"]) in {
        "now()",
        "current_timestamp",
    }, "created_at must default to now()"

    foreign_keys = _foreign_keys(changelog)
    assert foreign_keys.get("tenant_id", (None, None))[0] == "tenants", (
        "tenant_id must reference tenants"
    )
    for name, referenced, on_delete in (
        ("service_id", "services", "CASCADE"),
        ("requester_agent_id", "agents", "CASCADE"),
        ("grant_id", "permission_grants", "SET NULL"),
    ):
        assert foreign_keys.get(name) == (referenced, on_delete), (
            f"{name} must reference {referenced} ON DELETE {on_delete}"
        )

    sql_text = " ".join(_sql_texts(changelog))
    for fragment in SQL_CHECKS:
        assert fragment in sql_text, f"the changelog is missing check {fragment!r}"

    indexes = _index_definitions(changelog)
    partial = [
        index
        for index in indexes
        if index["name"] == "uq_service_access_requests_pending"
    ]
    assert len(partial) == 1, (
        "the changelog needs one partial unique index "
        "uq_service_access_requests_pending"
    )
    assert partial[0]["table"].split(".")[-1] == TABLE
    assert partial[0]["columns"] == [
        "tenant_id",
        "service_id",
        "requester_agent_id",
    ], "the partial index must cover (tenant_id, service_id, requester_agent_id)"
    assert partial[0]["unique"] is True
    assert "status = 'pending'" in partial[0]["where"], (
        "the partial unique index must be WHERE status = 'pending'"
    )

    for expected_columns in (
        ["tenant_id", "service_id", "status"],
        ["tenant_id", "requester_agent_id", "status"],
    ):
        assert any(
            index["table"].split(".")[-1] == TABLE
            and index["columns"] == expected_columns
            for index in indexes
        ), f"the changelog needs an index on {expected_columns}"

    rls_sql = _rls_sql(changelog)
    assert (
        "tenant_id = current_setting('app.current_tenant', true)::uuid" in rls_sql
    ), "the RLS policy must pin tenant_id to app.current_tenant"
    assert "app.platform_admin_view" in rls_sql, (
        "the RLS policy must keep the platform-admin escape"
    )
    assert "create policy tenant_isolation" in rls_sql, (
        "the RLS changeset must create the tenant_isolation policy"
    )

    sql_changes = _sql_texts(changelog)
    assert any(
        all(
            fragment in text
            for fragment in (
                "grant select, insert, update, delete",
                TABLE,
                "to mintkey_app",
            )
        )
        for text in sql_changes
    ), f"one SQL change must GRANT SELECT, INSERT, UPDATE, DELETE on {TABLE}"

    change_sets = _change_sets(changelog)
    assert change_sets, "the changelog has no changesets"
    for change_set in change_sets:
        assert change_set.get("rollback"), (
            f"changeset {change_set.get('id')!r} has no rollback"
        )

    master = yaml.safe_load(MASTER_FILE.read_text(encoding="utf-8"))
    includes = [
        entry["include"]
        for entry in master["databaseChangeLog"]
        if isinstance(entry, dict) and "include" in entry
    ]
    matching = [
        include
        for include in includes
        if Path(str(include.get("file", ""))).name == MIGRATION_FILE.name
    ]
    assert len(matching) == 1, (
        f"db.changelog-master.yaml must include {MIGRATION_FILE.name} exactly once"
    )


@pytest.mark.l4("C-dc862764")
def test_C_dc862764_mirror_and_rls_list_know_the_table() -> None:
    from mintkey_models import db as models_db

    assert MIGRATION_FILE.is_file(), (
        f"missing changelog {MIGRATION_FILE.name}: there is no createTable to "
        "compare the model against"
    )
    changelog = yaml.safe_load(MIGRATION_FILE.read_text(encoding="utf-8"))
    changelog_columns = set(_table_columns(changelog))

    model = getattr(models_db, "ServiceAccessRequest", None)
    assert model is not None, (
        "mintkey_models/db.py has no ServiceAccessRequest model"
    )
    assert model.__tablename__ == TABLE
    assert set(model.__table__.columns.keys()) == changelog_columns, (
        "ServiceAccessRequest columns must match the createTable columns"
    )

    actions_type = model.__table__.columns["actions"].type
    assert isinstance(actions_type, ARRAY), "actions must be an ARRAY column"
    assert isinstance(actions_type.item_type, Text), (
        "actions must be an ARRAY(Text) column"
    )

    source = RLS_TEST.read_text(encoding="utf-8")
    assert TABLE in _tenant_scoped_names(source), (
        f'tests/architecture/test_rls_coverage.py must list "{TABLE}" '
        "in TENANT_SCOPED"
    )


@pytest.mark.l4("C-589afffe")
def test_C_589afffe_changesets_are_named_and_roll_back() -> None:
    """Each named changeset exists, rolls back, and the master includes it once."""
    assert MIGRATION_FILE.is_file(), (
        f"missing changelog {MIGRATION_FILE.name}: the five changesets are absent"
    )
    changelog = yaml.safe_load(MIGRATION_FILE.read_text(encoding="utf-8"))
    change_sets = _change_sets(changelog)

    ids = {str(change_set.get("id", "")) for change_set in change_sets}
    expected = {
        "032-service-access-requests",
        "032-service-access-requests-checks",
        "032-service-access-requests-indexes",
        "032-service-access-requests-rls",
        "032-service-access-requests-grant",
    }
    missing = expected - ids
    assert not missing, f"the changelog is missing changesets {sorted(missing)}"
    for change_set in change_sets:
        assert change_set.get("rollback"), (
            f"changeset {change_set.get('id')!r} has no rollback"
        )

    master_text = MASTER_FILE.read_text(encoding="utf-8")
    assert master_text.count(f"file: {MIGRATION_FILE.name}") == 1, (
        f"db.changelog-master.yaml must include {MIGRATION_FILE.name} exactly once"
    )


@pytest.mark.l4("C-dc862764")
def test_C_dc862764_mirror_acceptance_tests_pass_for_the_table() -> None:
    """The table's model exists and the acceptance mirror checks pass on it."""
    from mintkey_models import db as models_db

    model = getattr(models_db, "ServiceAccessRequest", None)
    assert model is not None, (
        "mintkey_models/db.py has no ServiceAccessRequest model to mirror the table"
    )
    assert model.__tablename__ == TABLE

    source = RLS_TEST.read_text(encoding="utf-8")
    assert TABLE in _tenant_scoped_names(source), (
        f'tests/architecture/test_rls_coverage.py must list "{TABLE}" '
        "in TENANT_SCOPED"
    )

    mirror_test = REPO_ROOT / "tests" / "acceptance" / "test_sqlalchemy_mirror.py"
    spec = importlib.util.spec_from_file_location(
        "acceptance_sqlalchemy_mirror_for_access_requests", mirror_test
    )
    assert spec is not None and spec.loader is not None, (
        f"cannot load the acceptance mirror test at {mirror_test}"
    )
    mirror = importlib.util.module_from_spec(spec)
    getattr(spec.loader, "exec_module")(mirror)

    getattr(mirror, "test_liquibase_tables_have_sqlalchemy_models")()
    getattr(mirror, "test_tenant_scoped_models_match_rls_test_table_list")()


@pytest.mark.l4("C-589afffe")
def test_C_589afffe_create_table_has_the_documented_shape() -> None:
    """`createTable` declares every column, the defaults and a rollback."""
    assert MIGRATION_FILE.is_file(), (
        f"missing changelog {MIGRATION_FILE.name}: the createTable is absent"
    )
    changelog = yaml.safe_load(MIGRATION_FILE.read_text(encoding="utf-8"))

    columns = _table_columns(changelog)
    assert set(columns) == set(EXPECTED_COLUMN_TYPES), (
        "the createTable columns differ from the spec: "
        f"{sorted(set(columns) ^ set(EXPECTED_COLUMN_TYPES))}"
    )
    assert _default_value(columns["status"]) == "pending", (
        "status must default to pending"
    )
    assert _default_value(columns["created_at"]) in {
        "now()",
        "current_timestamp",
    }, "created_at must default to now()"
    assert _constraint(columns["pending_until"], "nullable") is False, (
        "pending_until must be NOT NULL"
    )
    assert _normalise_type(columns["pending_until"]) == "TIMESTAMPTZ", (
        "pending_until must be a TIMESTAMPTZ column"
    )
    assert _normalise_type(columns["requested_ttl_seconds"]) == "INTEGER", (
        "requested_ttl_seconds must be an INTEGER column"
    )

    for change_set in _change_sets(changelog):
        assert change_set.get("rollback"), (
            f"changeset {change_set.get('id')!r} has no rollback"
        )


@pytest.mark.l4("C-dc862764")
def test_C_dc862764_model_columns_match_the_create_table() -> None:
    """The ORM model mirrors the createTable columns the migration declares."""
    assert MIGRATION_FILE.is_file(), (
        f"missing changelog {MIGRATION_FILE.name}: there is no table to mirror"
    )
    changelog = yaml.safe_load(MIGRATION_FILE.read_text(encoding="utf-8"))
    changelog_columns = set(_table_columns(changelog))

    from mintkey_models import db as models_db

    model = getattr(models_db, "ServiceAccessRequest", None)
    assert model is not None, (
        "mintkey_models/db.py has no ServiceAccessRequest model"
    )
    assert model.__tablename__ == TABLE
    assert set(model.__table__.columns.keys()) == changelog_columns, (
        "ServiceAccessRequest columns must match the createTable columns"
    )

    actions_type = model.__table__.columns["actions"].type
    assert isinstance(actions_type, ARRAY), "actions must be an ARRAY column"
    assert isinstance(actions_type.item_type, Text), (
        "actions must be an ARRAY(Text) column"
    )

    source = RLS_TEST.read_text(encoding="utf-8")
    assert TABLE in _tenant_scoped_names(source), (
        f'tests/architecture/test_rls_coverage.py must list "{TABLE}" '
        "in TENANT_SCOPED"
    )
