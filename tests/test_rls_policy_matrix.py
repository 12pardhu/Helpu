from pathlib import Path

from scripts.check_rls_policy_matrix import (
    extract_matrix_tables,
    extract_model_tables,
    validate_coverage,
)

ROOT = Path(__file__).resolve().parents[1]


def test_every_sqlalchemy_model_table_is_in_rls_policy_matrix():
    model_tables = extract_model_tables((ROOT / "helpu.py").read_text(encoding="utf-8"))
    matrix_tables = extract_matrix_tables(
        (ROOT / "docs/security/NOVA_RLS_POLICY_MATRIX.md").read_text(encoding="utf-8")
    )
    assert len(model_tables) >= 30
    assert validate_coverage(model_tables, matrix_tables) == []


def test_matrix_rejects_unreviewed_model_table():
    assert validate_coverage({"copilot_sessions", "new_sensitive_table"}, {"copilot_sessions"}) == [
        "Tables missing from RLS matrix: new_sensitive_table"
    ]


def test_matrix_rejects_stale_table_entry():
    assert validate_coverage({"copilot_sessions"}, {"copilot_sessions", "deleted_table"}) == [
        "Matrix references unknown model tables: deleted_table"
    ]
