"""Adapter contracts for human review, Ragas-style metrics and pairwise judges."""
from dataclasses import dataclass
from typing import Literal, Protocol

from app.core.types import AnswerOut


class Judge(Protocol):
    def score(self, question: str, answer: AnswerOut, reference: str) -> dict[str,float]: ...


class PairJudge(Protocol):
    def choose(self, question: str, left: str, right: str) -> Literal["A","B","tie"]: ...


def swap_judge(judge: PairJudge, question: str, a: str, b: str):
    first = judge.choose(question, a, b)
    second = judge.choose(question, b, a)
    if (first, second) == ("A", "B"):
        return "win"
    if (first, second) == ("B", "A"):
        return "lose"
    return "tie"


@dataclass(frozen=True)
class ReviewedPair:
    question: str
    positive: str
    hard_negative: str
    approved: bool
    source_revision: str
    split: str


def training_pairs(rows: list[ReviewedPair]):
    """Only explicit, de-identified, reviewed training rows may leave the evaluation boundary."""
    reserved = {row.question for row in rows if row.split != "train"}
    return [(r.question, r.positive, r.hard_negative) for r in rows
            if r.approved and r.split == "train" and r.question not in reserved
            and r.source_revision and r.positive != r.hard_negative]


class AdapterTrainer(Protocol):
    def train(self, base_revision: str, approved_rows: list[ReviewedPair], seed: int) -> str:
        """Return a candidate model revision. Promotion requires an independent quality gate."""
        ...


@dataclass(frozen=True)
class ReleaseGate:
    min_recall: float
    max_p95_ms: float
    max_false_answers: int

    def accepts(self, *, recall: float, p95_ms: float, false_answers: int, leaks: int,
                duplicate_writes: int, rollback_tested: bool) -> bool:
        return (rollback_tested and leaks == duplicate_writes == 0 and recall >= self.min_recall
                and p95_ms <= self.max_p95_ms and false_answers <= self.max_false_answers)
