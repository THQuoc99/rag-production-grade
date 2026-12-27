"""Server-side read tools and an explicitly confirmed write boundary.

No endpoint accepts tool names or authority directly from an LLM or public caller.
A business backend provides durable idempotency and an atomic expected-version check.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
import time
from typing import Protocol
from uuid import uuid4

from app.core.errors import Problem
from app.core.types import Principal


@dataclass(frozen=True)
class Read:
    tool: str
    resource_id: str


@dataclass(frozen=True)
class Observation:
    source_id: str
    fields: dict[str, str]
    version: str


class ReadTool(Protocol):
    def read(self, actor: Principal, resource_id: str, *, timeout: float) -> Observation: ...


class Planner(Protocol):
    def choose(self, query: str, results: tuple[Observation,...], allowed: tuple[str,...]) -> Read | None: ...


def investigate(user: Principal, query: str, planner: Planner, tools: dict[str, ReadTool],
                authorize, *, max_steps=3, seconds=8.0):
    """Bound read actions. Adapters enforce remaining timeout at their network boundary."""
    stop = time.monotonic() + seconds
    seen, results = set(), []
    for _ in range(min(8,max_steps)):
        if time.monotonic() >= stop:
            break
        plan = planner.choose(query, tuple(results), tuple(tools))
        if not plan or plan in seen:
            break
        if plan.tool not in tools or not authorize(user, plan.tool, plan.resource_id):
            raise Problem(403,"read_tool_denied")
        remaining = stop - time.monotonic()
        if remaining <= 0:
            break
        seen.add(plan)
        results.append(tools[plan.tool].read(user, plan.resource_id, timeout=remaining))
    return results


@dataclass(frozen=True)
class Preview:
    action_id: str
    key_id: str
    tenant: str
    operation: str
    resource: str
    version: str
    canonical_payload: str
    expires: float

    @property
    def fingerprint(self):
        return sha256(self.canonical_payload.encode()).hexdigest()


class BusinessService(Protocol):
    """Persist previews and receipts server-side. Never reconstruct them from user JSON."""
    def save(self, action: Preview) -> None: ...
    def load(self, actor: Principal, action_id: str) -> Preview | None: ...
    def allowed(self, actor: Principal, operation: str, resource: str) -> bool: ...
    def execute_once(self, action: Preview) -> str:
        """Compare version and commit with a unique action_id. Return a stable receipt."""
        ...
    def reconcile(self, actor: Principal, action_id: str) -> str | None: ...


def prepare(service: BusinessService, user: Principal, operation: str, resource: str,
            version: str, fields: dict) -> Preview:
    if not service.allowed(user, operation, resource):
        raise Problem(403, "write_tool_denied")
    record = Preview(uuid4().hex,user.key_id,user.tenant,operation,resource,version,
                     json.dumps(fields,sort_keys=True,allow_nan=False),time.time()+300)
    service.save(record)
    return record


def confirm(service: BusinessService, user: Principal, action_id: str, fingerprint: str):
    action = service.load(user,action_id)
    if (not action or action.action_id != action_id or action.key_id != user.key_id or action.tenant != user.tenant
            or action.fingerprint != fingerprint or time.time() >= action.expires
            or not service.allowed(user, action.operation, action.resource)):
        raise Problem(403, "approval_invalid")
    try:
        return service.execute_once(action)
    except TimeoutError:
        result = service.reconcile(user, action_id)
        if not result:
            raise Problem(409, "outcome_unknown") from None
        return result
