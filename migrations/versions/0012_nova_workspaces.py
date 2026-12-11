"""Add organization/workspace tenancy foundation and backfill personal workspaces."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0012_nova_workspaces"
down_revision = "0011_nova_team_audit"
branch_labels = None
depends_on = None


def _create_tables_if_missing(bind):
    inspector = inspect(bind)
    if not inspector.has_table("organizations"):
        op.create_table(
            "organizations",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(160), nullable=False),
            sa.Column("slug", sa.String(180), nullable=False, unique=True),
            sa.Column("status", sa.String(20), nullable=False, server_default="active"),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
    inspector = inspect(bind)
    if not inspector.has_table("workspaces"):
        op.create_table(
            "workspaces",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(120), nullable=False),
            sa.Column("slug", sa.String(140), nullable=False),
            sa.Column("kind", sa.String(20), nullable=False, server_default="team"),
            sa.Column("status", sa.String(20), nullable=False, server_default="active"),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("created", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("organization_id", "slug", name="uq_workspace_org_slug"),
        )
    inspector = inspect(bind)
    if not inspector.has_table("organization_memberships"):
        op.create_table(
            "organization_memberships",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("role", sa.String(20), nullable=False, server_default="member"),
            sa.Column("status", sa.String(20), nullable=False, server_default="active"),
            sa.Column("created", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("organization_id", "user_id", name="uq_org_membership_user"),
        )
    inspector = inspect(bind)
    if not inspector.has_table("workspace_memberships"):
        op.create_table(
            "workspace_memberships",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("role", sa.String(20), nullable=False, server_default="member"),
            sa.Column("status", sa.String(20), nullable=False, server_default="active"),
            sa.Column("created", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("workspace_id", "user_id", name="uq_workspace_membership_user"),
        )


def upgrade():
    bind = op.get_bind()
    _create_tables_if_missing(bind)

    scoped_tables = ("copilot_sessions", "knowledge_collections", "documents", "resumes")
    for table in scoped_tables:
        columns = {column["name"] for column in inspect(bind).get_columns(table)}
        if "workspace_id" not in columns:
            op.add_column(table, sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id", ondelete="SET NULL"), nullable=True))
        indexes = {item["name"] for item in inspect(bind).get_indexes(table)}
        index_name = "ix_" + table + "_workspace_id"
        if index_name not in indexes:
            op.create_index(index_name, table, ["workspace_id"])

    # One personal organization/workspace per existing user. The operation is idempotent.
    users = bind.execute(sa.text("SELECT id, name, email FROM users")).mappings().all()
    for user in users:
        org_slug = "personal-" + str(user["id"])
        org_id = bind.execute(sa.text("SELECT id FROM organizations WHERE slug=:slug"), {"slug": org_slug}).scalar()
        if org_id is None:
            bind.execute(
                sa.text("INSERT INTO organizations (name, slug, status, created_by_user_id, created) VALUES (:name, :slug, 'active', :uid, CURRENT_TIMESTAMP)"),
                {"name": (user.get("name") or user.get("email") or "User") + " Personal", "slug": org_slug, "uid": user["id"]},
            )
            org_id = bind.execute(sa.text("SELECT id FROM organizations WHERE slug=:slug"), {"slug": org_slug}).scalar()
        workspace_id = bind.execute(
            sa.text("SELECT id FROM workspaces WHERE organization_id=:oid AND kind='personal'"),
            {"oid": org_id},
        ).scalar()
        if workspace_id is None:
            bind.execute(
                sa.text("INSERT INTO workspaces (organization_id, name, slug, kind, status, created_by_user_id, created) VALUES (:oid, 'Personal', 'personal', 'personal', 'active', :uid, CURRENT_TIMESTAMP)"),
                {"oid": org_id, "uid": user["id"]},
            )
            workspace_id = bind.execute(
                sa.text("SELECT id FROM workspaces WHERE organization_id=:oid AND kind='personal'"),
                {"oid": org_id},
            ).scalar()
        org_member = bind.execute(
            sa.text("SELECT id FROM organization_memberships WHERE organization_id=:oid AND user_id=:uid"),
            {"oid": org_id, "uid": user["id"]},
        ).scalar()
        if org_member is None:
            bind.execute(
                sa.text("INSERT INTO organization_memberships (organization_id, user_id, role, status, created) VALUES (:oid, :uid, 'owner', 'active', CURRENT_TIMESTAMP)"),
                {"oid": org_id, "uid": user["id"]},
            )
        workspace_member = bind.execute(
            sa.text("SELECT id FROM workspace_memberships WHERE workspace_id=:wid AND user_id=:uid"),
            {"wid": workspace_id, "uid": user["id"]},
        ).scalar()
        if workspace_member is None:
            bind.execute(
                sa.text("INSERT INTO workspace_memberships (workspace_id, user_id, role, status, created) VALUES (:wid, :uid, 'owner', 'active', CURRENT_TIMESTAMP)"),
                {"wid": workspace_id, "uid": user["id"]},
            )

    for table in scoped_tables:
        bind.execute(sa.text(
            "UPDATE " + table + " SET workspace_id = ("
            "SELECT w.id FROM workspaces w JOIN organizations o ON o.id=w.organization_id "
            "WHERE o.created_by_user_id=" + table + ".user_id AND w.kind='personal' LIMIT 1"
            ") WHERE workspace_id IS NULL"
        ))


def downgrade():
    bind = op.get_bind()
    for table in ("resumes", "documents", "knowledge_collections", "copilot_sessions"):
        columns = {column["name"] for column in inspect(bind).get_columns(table)}
        index_name = "ix_" + table + "_workspace_id"
        indexes = {item["name"] for item in inspect(bind).get_indexes(table)}
        if index_name in indexes:
            op.drop_index(index_name, table_name=table)
        if "workspace_id" in columns:
            op.drop_column(table, "workspace_id")
    for table in ("workspace_memberships", "organization_memberships", "workspaces", "organizations"):
        if inspect(bind).has_table(table):
            op.drop_table(table)
