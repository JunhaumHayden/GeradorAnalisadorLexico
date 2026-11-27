"""Utilitários compartilhados pelos testes."""

from __future__ import annotations

import itertools
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path


def all_strings(alphabet: str, max_length: int) -> Iterator[str]:
    """Todas as cadeias sobre `alphabet` com até `max_length` símbolos (inclui a vazia)."""
    for length in range(max_length + 1):
        for combo in itertools.product(alphabet, repeat=length):
            yield "".join(combo)


@dataclass(frozen=True)
class Word:
    """Token de teste para o GAS: o `pattern` é o terminal da gramática."""

    pattern: str
    lexeme: str = ""
    line: int = 1
    column: int = 1


def words(text: str) -> list[Word]:
    """Terminais separados por espaço -> tokens (lexema = terminal, coluna = posição)."""
    return [
        Word(found.group(), found.group(), 1, found.start() + 1)
        for found in re.finditer(r"\S+", text)
    ]


REPO_ROOT = Path(__file__).resolve().parents[1]
EX01_DIR = REPO_ROOT / "examples" / "integration" / "ex01"
EX01_GRAMMAR = REPO_ROOT / "examples" / "gas" / "grammars" / "ex01.txt"