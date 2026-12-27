"""Extension point for multi-query rewriting and HyDE. No synthetic text becomes evidence."""
from dataclasses import dataclass
import re
from typing import Protocol

from app.core.text import codes, normalize
from app.core.types import SearchIn


@dataclass(frozen=True)
class Plan:
    variants: tuple[str, ...] = ()
    hypothesis: str | None = None


class Planner(Protocol):
    def plan(self, query: SearchIn) -> Plan: ...


class AliasPlanner:
    def __init__(self, aliases: dict[str, str]):
        self.aliases = aliases

    def plan(self, query: SearchIn) -> Plan:
        text = query.question
        for key, value in self.aliases.items():
            text = re.sub(r"(?<!\w)" + re.escape(key) + r"(?!\w)", lambda _: value,
                          text, flags=re.IGNORECASE)
        return Plan((text,)) if text != query.question else Plan()


def _locked(s: str):
    return (codes(s), re.findall(r"\b\d+\b", s), normalize(s).split().count("khong"))


def queries(query: SearchIn, planner: Planner | None) -> tuple[list[str], list[str]]:
    original = query.question
    plan = planner.plan(query) if planner else Plan()
    variants = [original]
    for v in plan.variants[:2]:
        if v.strip() and len(v) <= 1200 and v not in variants and _locked(v) == _locked(original):
            variants.append(v)
    dense = list(variants)
    if plan.hypothesis and len(plan.hypothesis) <= 1200 and _locked(plan.hypothesis) == _locked(original):
        dense.append(plan.hypothesis)
    return variants, dense
