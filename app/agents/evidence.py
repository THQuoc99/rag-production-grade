"""Small, testable policy for missing facts, conflicting evidence and invalidation."""
from dataclasses import dataclass
from enum import StrEnum


class Outcome(StrEnum):
    ANSWER = "answer"
    CLARIFY = "clarify"
    PARTIAL = "partial"
    CONFLICT = "conflict"
    ABSTAIN = "insufficient_evidence"


@dataclass(frozen=True)
class Evidence:
    field: str
    value: str
    source: str
    revision: int
    verified: bool = True


@dataclass(frozen=True)
class Decision:
    outcome: Outcome
    missing: tuple[str, ...]
    conflicts: tuple[str, ...]
    dependencies: frozenset[tuple[str,int]]

    def affected_by(self, source: str, revision: int) -> bool:
        return (source, revision) in self.dependencies


def decide(required: set[str], facts: list[Evidence], askable: set[str]) -> Decision:
    values = {k: set() for k in required}
    used = set()
    for f in facts:
        if f.verified and f.field in required:
            values[f.field].add(f.value)
            used.add((f.source, f.revision))
    missing = {k for k in values if not values[k]}
    conflicts = {k for k in values if len(values[k]) > 1}
    if conflicts:
        outcome = Outcome.CONFLICT
    elif missing & askable:
        outcome = Outcome.CLARIFY
    elif not used:
        outcome = Outcome.ABSTAIN
    elif missing:
        outcome = Outcome.PARTIAL
    else:
        outcome = Outcome.ANSWER
    return Decision(outcome,tuple(sorted(missing)),tuple(sorted(conflicts)),frozenset(used))
