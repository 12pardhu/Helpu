from helpu_services.tenant_context import (
    _restore_context_after_transaction_begin,
    set_tenant_context,
)


class FakeDialect:
    def __init__(self, name):
        self.name = name


class FakeConnection:
    def __init__(self):
        self.statements = []

    def execute(self, statement, params):
        self.statements.append((str(statement), params))


class FakeSession:
    def __init__(self, dialect):
        self.dialect = FakeDialect(dialect)
        self.info = {}
        self.current_connection = FakeConnection()
        self.active = dialect == "postgresql"

    def get_bind(self):
        return type("Bind", (), {"dialect": self.dialect})()

    def in_transaction(self):
        return self.active

    def connection(self):
        return self.current_connection


def test_tenant_context_is_noop_for_sqlite():
    session = FakeSession("sqlite")
    assert set_tenant_context(session, 42, 7) is False
    assert session.info == {}
    assert session.current_connection.statements == []


def test_tenant_context_sets_current_postgres_transaction():
    session = FakeSession("postgresql")
    assert set_tenant_context(session, 42, 7) is True
    assert session.info["nova_tenant_context"] == ("42", "7")
    statements = session.current_connection.statements
    assert len(statements) == 2
    assert statements[0][1] == {"user_id": "42"}
    assert statements[1][1] == {"workspace_id": "7"}
    assert all("set_config" in sql and ", true)" in sql for sql, _ in statements)


def test_tenant_context_is_restored_for_later_transactions():
    session = FakeSession("postgresql")
    set_tenant_context(session, 42, 7)
    next_connection = FakeConnection()
    _restore_context_after_transaction_begin(session, None, next_connection)
    assert len(next_connection.statements) == 2
    assert next_connection.statements[0][1] == {"user_id": "42"}
    assert next_connection.statements[1][1] == {"workspace_id": "7"}


def test_tenant_context_clears_workspace_when_not_selected():
    session = FakeSession("postgresql")
    set_tenant_context(session, 42)
    assert session.current_connection.statements[1][1] == {"workspace_id": ""}



def test_tenant_context_rejects_non_positive_user_id():
    import pytest

    session = FakeSession("postgresql")
    with pytest.raises(ValueError, match="user_id must be a positive integer"):
        set_tenant_context(session, 0)
    assert "nova_tenant_context" not in session.info
    assert session.current_connection.statements == []


def test_tenant_context_rejects_boolean_user_id():
    import pytest

    session = FakeSession("postgresql")
    with pytest.raises(ValueError, match="user_id must be a positive integer"):
        set_tenant_context(session, True)
    assert "nova_tenant_context" not in session.info
    assert session.current_connection.statements == []


def test_tenant_context_rejects_non_integer_workspace_id():
    import pytest

    session = FakeSession("postgresql")
    with pytest.raises(ValueError, match="workspace_id must be a positive integer"):
        set_tenant_context(session, 42, "7")
    assert "nova_tenant_context" not in session.info
    assert session.current_connection.statements == []


def test_tenant_context_rejects_negative_workspace_id():
    import pytest

    session = FakeSession("postgresql")
    with pytest.raises(ValueError, match="workspace_id must be a positive integer"):
        set_tenant_context(session, 42, -7)
    assert "nova_tenant_context" not in session.info
    assert session.current_connection.statements == []
