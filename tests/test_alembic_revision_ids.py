from pathlib import Path
import ast


MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations" / "versions"


def _literal_assignment(tree: ast.Module, name: str):
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(isinstance(target, ast.Name) and target.id == name for target in node.targets):
                return ast.literal_eval(node.value)
    raise AssertionError(f"Migration is missing {name}")


def test_alembic_revision_identifiers_fit_default_version_column():
    identifiers = []
    for path in sorted(MIGRATIONS.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        revision = _literal_assignment(tree, "revision")
        assert isinstance(revision, str), f"{path.name} revision must be a string"
        assert len(revision) <= 32, (
            f"{path.name} revision is {len(revision)} chars; Alembic default "
            "version_num column allows 32"
        )
        identifiers.append(revision)
    assert len(identifiers) == len(set(identifiers)), "Duplicate Alembic revision IDs"
