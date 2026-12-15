from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TenantRecord:
    id: str
    name: str
    api_key: str


@dataclass(frozen=True)
class TeamRecord:
    id: str
    tenant_id: str
    name: str
    monthly_budget_usd: float
    warning_threshold: float


@dataclass(frozen=True)
class AuditLogRecord:
    request_id: str
    tenant_id: str
    team_id: str
    user_id: str
    timestamp: str
    year_month: str
    model: str
    routing_reason: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    status: str
    pii_redacted_count: int


SCHEMA_DDL = """
CREATE TABLE IF NOT EXISTS tenants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    api_key TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS teams (
    id TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    monthly_budget_usd REAL NOT NULL,
    warning_threshold REAL NOT NULL DEFAULT 0.8,
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id) REFERENCES tenants(id)
);

CREATE TABLE IF NOT EXISTS audit_logs (
    request_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    team_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    year_month TEXT NOT NULL,
    model TEXT NOT NULL,
    routing_reason TEXT NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    cost_usd REAL NOT NULL,
    status TEXT NOT NULL,
    pii_redacted_count INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (tenant_id, team_id) REFERENCES teams(tenant_id, id)
);

CREATE INDEX IF NOT EXISTS idx_audit_tenant_team_month
    ON audit_logs (tenant_id, team_id, year_month);

CREATE INDEX IF NOT EXISTS idx_audit_tenant_timestamp
    ON audit_logs (tenant_id, timestamp DESC);
"""


class GatewayDB:
    """Camada de persistência SQLite com isolamento lógico estrito por tenant_id."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON;")

    def init_schema(self) -> None:
        with self._conn:
            self._conn.executescript(SCHEMA_DDL)

    def seed_demo_data(self) -> None:
        """Provisiona dois tenants isolados (vertice e acme) com equipes distintas."""
        tenants = [
            ("vertice", "Vértice Serviços Digitais", "orbita-vertice-key"),
            ("acme", "Acme Corp", "orbita-acme-key"),
        ]
        teams = [
            ("engenharia", "vertice", "Engenharia Vértice", 50.0, 0.8),
            ("juridico", "vertice", "Jurídico Vértice", 25.0, 0.8),
            ("financeiro", "vertice", "Financeiro Vértice", 20.0, 0.8),
            ("engenharia", "acme", "Engenharia Acme", 40.0, 0.8),
            ("operacoes", "acme", "Operações Acme", 15.0, 0.8),
        ]
        with self._conn:
            self._conn.executemany(
                "INSERT OR IGNORE INTO tenants (id, name, api_key) VALUES (?, ?, ?)",
                tenants,
            )
            self._conn.executemany(
                """
                INSERT OR IGNORE INTO teams
                    (id, tenant_id, name, monthly_budget_usd, warning_threshold)
                VALUES (?, ?, ?, ?, ?)
                """,
                teams,
            )

    def get_tenant_by_api_key(self, api_key: str) -> TenantRecord | None:
        row = self._conn.execute(
            "SELECT id, name, api_key FROM tenants WHERE api_key = ?",
            (api_key,),
        ).fetchone()
        if row is None:
            return None
        return TenantRecord(id=row["id"], name=row["name"], api_key=row["api_key"])

    def get_team(self, tenant_id: str, team_id: str) -> TeamRecord | None:
        row = self._conn.execute(
            """
            SELECT id, tenant_id, name, monthly_budget_usd, warning_threshold
            FROM teams
            WHERE tenant_id = ? AND id = ?
            """,
            (tenant_id, team_id),
        ).fetchone()
        if row is None:
            return None
        return TeamRecord(
            id=row["id"],
            tenant_id=row["tenant_id"],
            name=row["name"],
            monthly_budget_usd=row["monthly_budget_usd"],
            warning_threshold=row["warning_threshold"],
        )

    def list_teams(self, tenant_id: str) -> list[TeamRecord]:
        rows = self._conn.execute(
            """
            SELECT id, tenant_id, name, monthly_budget_usd, warning_threshold
            FROM teams
            WHERE tenant_id = ?
            ORDER BY id ASC
            """,
            (tenant_id,),
        ).fetchall()
        return [
            TeamRecord(
                id=row["id"],
                tenant_id=row["tenant_id"],
                name=row["name"],
                monthly_budget_usd=row["monthly_budget_usd"],
                warning_threshold=row["warning_threshold"],
            )
            for row in rows
        ]

    def insert_audit_log(self, entry: AuditLogRecord) -> None:
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO audit_logs (
                    request_id, tenant_id, team_id, user_id, timestamp, year_month,
                    model, routing_reason, input_tokens, output_tokens,
                    cost_usd, status, pii_redacted_count
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.request_id,
                    entry.tenant_id,
                    entry.team_id,
                    entry.user_id,
                    entry.timestamp,
                    entry.year_month,
                    entry.model,
                    entry.routing_reason,
                    entry.input_tokens,
                    entry.output_tokens,
                    entry.cost_usd,
                    entry.status,
                    entry.pii_redacted_count,
                ),
            )

    def get_monthly_spend(self, tenant_id: str, team_id: str, year_month: str) -> float:
        row = self._conn.execute(
            """
            SELECT COALESCE(SUM(cost_usd), 0.0) AS total
            FROM audit_logs
            WHERE tenant_id = ? AND team_id = ? AND year_month = ? AND status = 'completed'
            """,
            (tenant_id, team_id, year_month),
        ).fetchone()
        return float(row["total"]) if row is not None else 0.0

    def list_audit_logs(
        self,
        tenant_id: str,
        team_id: str | None = None,
        limit: int = 50,
    ) -> list[AuditLogRecord]:
        if team_id is not None:
            rows = self._conn.execute(
                """
                SELECT request_id, tenant_id, team_id, user_id, timestamp, year_month,
                       model, routing_reason, input_tokens, output_tokens,
                       cost_usd, status, pii_redacted_count
                FROM audit_logs
                WHERE tenant_id = ? AND team_id = ?
                ORDER BY timestamp DESC, rowid DESC
                LIMIT ?
                """,
                (tenant_id, team_id, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT request_id, tenant_id, team_id, user_id, timestamp, year_month,
                       model, routing_reason, input_tokens, output_tokens,
                       cost_usd, status, pii_redacted_count
                FROM audit_logs
                WHERE tenant_id = ?
                ORDER BY timestamp DESC, rowid DESC
                LIMIT ?
                """,
                (tenant_id, limit),
            ).fetchall()

        return [
            AuditLogRecord(
                request_id=row["request_id"],
                tenant_id=row["tenant_id"],
                team_id=row["team_id"],
                user_id=row["user_id"],
                timestamp=row["timestamp"],
                year_month=row["year_month"],
                model=row["model"],
                routing_reason=row["routing_reason"],
                input_tokens=row["input_tokens"],
                output_tokens=row["output_tokens"],
                cost_usd=row["cost_usd"],
                status=row["status"],
                pii_redacted_count=row["pii_redacted_count"],
            )
            for row in rows
        ]

    def set_team_budget(
        self,
        tenant_id: str,
        team_id: str,
        monthly_budget_usd: float,
        warning_threshold: float = 0.8,
    ) -> None:
        with self._conn:
            self._conn.execute(
                """
                UPDATE teams
                SET monthly_budget_usd = ?, warning_threshold = ?
                WHERE tenant_id = ? AND id = ?
                """,
                (monthly_budget_usd, warning_threshold, tenant_id, team_id),
            )

    def close(self) -> None:
        self._conn.close()
