"""Entrada e saída da execução do analisador sintático."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class TokenLike(Protocol):
    """O que o GAS espera de cada token da entrada.

    `pattern` é o nome do terminal da gramática correspondente ao token. Qualquer
    objeto com estes quatro atributos serve (o GAS não conhece o GAL).
    """

    @property
    def pattern(self) -> str: ...

    @property
    def lexeme(self) -> str: ...

    @property
    def line(self) -> int: ...

    @property
    def column(self) -> int: ...


@dataclass(frozen=True)
class ParseStep:
    """Uma linha da pilha de execução (algoritmo 4.44 do Aho)."""

    stack: tuple[str, ...]  # estados e símbolos intercalados: "0", "id", "5", ...
    lookahead: str  # terminal na entrada (ou `$`)
    action: str


@dataclass(frozen=True)
class SyntaxErrorInfo:
    lexeme: str | None  # None = fim inesperado da entrada
    pattern: str
    line: int | None
    column: int | None
    expected: tuple[str, ...]

    @property
    def at_end(self) -> bool:
        return self.lexeme is None

    def __str__(self) -> str:
        expected = ", ".join(self.expected) or "nada"
        if self.at_end:
            return f"fim inesperado da entrada (esperado: {expected})"
        return (
            f"linha {self.line}, coluna {self.column}: token inesperado "
            f"'{self.lexeme}' (esperado: {expected})"
        )


@dataclass(frozen=True)
class ParseResult:
    accepted: bool
    steps: tuple[ParseStep, ...]
    error: SyntaxErrorInfo | None = None
