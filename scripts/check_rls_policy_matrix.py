from __future__ import annotations

"""Fail-closed documentation coverage check for NOVA's RLS table matrix.

This does not validate SQL policies. It prevents a newly declared SQLAlchemy
model table from silently being omitted from the security review matrix.
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_FILE = ROOT / "helpu.py"
MATRIX_FILE = ROOT / "docs" / "security" / "NOVA_RLS_POLICY_MATRIX.md"


def extract_model_tables(source: str) -> set[str]:
    tree = ast.parse(source)
    tables: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        is_model = any(
            isinstance(base, ast.Name) and base.id == "Base"
            for base in node.bases
        )
        if not is_model:
            continue
        for statement in node.body:
            if isinstance(statement, ast.Assign):
                for target in statement.targets:
                    if isinstance(target, ast.Name) and target.id == "__tablename__":
                        if isinstance(statement.value, ast.Constant) and isinstance(statement.value.value, str):
                            tables.add(statement.value.value)
    return tables


def extract_matrix_tables(markdown: str) -> set[str]:
    tables: set[str] = set()
    for line in markdown.splitlines():
        match = re.match(r"^\|\s*`([a-z][a-z0-9_]*)`\s*\|", line)
        if match:
            tables.add(match.group(1))
    return tables


def validate_coverage(model_tables: set[str], matrix_tables: set[str]) -> list[str]:
    missing = sorted(model_tables - matrix_tables)
    stale = sorted(matrix_tables - model_tables)
    errors = []
    if missing:
        errors.append("Tables missing from RLS matrix: " + ", ".join(missing))
    if stale:
        errors.append("Matrix references unknown model tables: " + ", ".join(stale))
    return errors


def main() -> int:
    model_tables = extract_model_tables(MODEL_FILE.read_text(encoding="utf-8"))
    matrix_tables = extract_matrix_tables(MATRIX_FILE.read_text(encoding="utf-8"))
    errors = validate_coverage(model_tables, matrix_tables)
    if errors:
        for error in errors:
            print("FAIL: " + error)
        return 1
    print(f"PASS: all {len(model_tables)} SQLAlchemy model tables are represented in the RLS matrix.")
    print("Note: this checks inventory coverage only; it does not validate policy SQL.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
