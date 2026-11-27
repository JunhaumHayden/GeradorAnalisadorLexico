"""Exceções do GAS."""

from __future__ import annotations


class GasError(Exception):
    """Erro base de todas as falhas previstas do GAS."""


class GrammarSyntaxError(GasError):
    """Arquivo de gramática inválido."""

    def __init__(self, message: str, line: int | None = None) -> None:
        prefix = f"linha {line}: " if line is not None else ""
        super().__init__(prefix + message)
        self.line = line


class ConflictError(GasError):
    """A gramática não é SLR(1) (ou há conflitos que a política não aceita)."""


class TableFormatError(GasError):
    """Arquivo de tabela sintática salvo em formato inválido."""
