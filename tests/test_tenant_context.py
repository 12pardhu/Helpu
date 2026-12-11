from helpu_services.tenant_context import set_tenant_context


class FakeBind:
    def __init__(self, name):
        self.dialect = type("Dialect", (), {"name": name})()


class FakeSession:
    def __init__(self, dialect):
        self.bind = FakeBind(dialect)
        self.statements = []

    def get_bind(self):
        return self.bind

    def execute(self, statement, params):
        self.statements.append((str(statement), params))


def test_tenant_context_is_noop_for_sqlite():
    session = FakeSession("sqlite")
    assert set_tenant_context(session, 42, 7) is False
    assert session.statements == []


def test_tenant_context_sets_transaction_local_postgres_settings():
    session = FakeSession("postgresql")
    assert set_tenant_context(session, 42, 7) is True
    assert len(session.statements) == 2
    assert session.statements[0][1] == {"user_id": "42"}
    assert session.statements[1][1] == {"workspace_id": "7"}
    assert all("set_config" in sql and ", true)" in sql for sql, _ in session.statements)


def test_tenant_context_clears_workspace_when_not_selected():
    session = FakeSession("postgresql")
    set_tenant_context(session, 42)
    assert session.statements[1][1] == {"workspace_id": ""}
