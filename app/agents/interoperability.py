"""Application contracts for gateways. Implement the wire protocols in separate adapters."""
from dataclasses import dataclass
from typing import Protocol

from app.agents.workflow import Observation
from app.core.types import Principal


class MCPReadGateway(Protocol):
    def call_read_tool(self, actor: Principal, server_alias: str, allowlisted_tool: str,
                       arguments: dict, deadline: float) -> Observation:
        """Use server-side credentials scoped to this audience, never forward the RAG key."""
        ...


@dataclass(frozen=True)
class Task:
    task_id: str
    state: str
    artifact_ids: tuple[str, ...]


class A2AGateway(Protocol):
    def submit(self, actor: Principal, agent_alias: str, goal: str, deadline: float) -> Task: ...
    def poll(self, actor: Principal, task_id: str) -> Task: ...
    def cancel(self, actor: Principal, task_id: str) -> Task: ...


@dataclass(frozen=True)
class Handoff:
    goal: str
    missing: tuple[str, ...]
    source_ids: tuple[str, ...]
    receipt: str | None = None


class HumanDesk(Protocol):
    def open(self, user: Principal, approved: Handoff, idempotency_key: str) -> str:
        """Re-check recipient access to each source. Return an actual ticket receipt."""
        ...
