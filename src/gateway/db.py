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

    def close(self) -> None:
        self._conn.close()
