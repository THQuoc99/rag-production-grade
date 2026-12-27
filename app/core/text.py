import re
import unicodedata


def normalize(text: str) -> str:
    plain = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return " ".join(re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", "".join(
        ch for ch in plain if not unicodedata.combining(ch))))


# Exclude only high-frequency question words. Keep negation and quantities.
STOP = frozenset("toi minh cho hoi co duoc nao vay the la gi cua nhieu may nhu voi ban bao".split())


def terms(text: str) -> list[str]:
    result = [t for t in normalize(text).split() if t not in STOP and len(t) <= 64]
    return list(dict.fromkeys(result))[:48]


def codes(text: str) -> set[str]:
    return set(re.findall(r"\b[a-z]{1,12}-?\d{1,12}\b", normalize(text)))


def graph_phrases(question: str) -> list[str]:
    tokens = normalize(question).split()[:48]
    return sorted({" ".join(tokens[i:i + n]) for i in range(len(tokens))
                   for n in range(1, min(6, len(tokens) - i) + 1)})
