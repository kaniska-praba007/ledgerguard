from typing import Literal

from app.api.models.story import Contract


class MigrationHealth(Contract):
    database: str | None  # the revision the database is at
    code: str | None  # the newest revision this build knows
    at_head: bool


class ModelHealth(Contract):
    configured: bool
    reachable: bool | None  # null: not asked (nothing configured, or the kill switch is on)


class DeepHealth(Contract):
    status: Literal["ok", "degraded"]
    database: bool
    migrations: MigrationHealth
    kill_switch: bool
    demo_mode: bool
    runtime: Literal["local", "lyzr"]
    rule_packs: dict[str, int]  # pack id -> newest version
    agent_registry: int
    gstin_lookup: Literal["off", "test", "live"]
    model: ModelHealth
