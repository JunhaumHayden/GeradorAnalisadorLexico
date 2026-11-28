"""Apresentação em texto: tabela de símbolos, lista de tokens e veredito."""

from __future__ import annotations

from collections.abc import Sequence

from integration.adapters import ResolvedToken
from integration.symbol_table import SymbolEntry
from integration.use_cases import Execution


def format_symbol_table(entries: Sequence[SymbolEntry]) -> str:
    """Tabela de símbolos: endereço (end_TS), lexema e categoria."""
    header = ["end", "lexema", "categoria"]
    rows = [[str(e.address), e.lexeme, e.category] for e in entries]
    widths = [max(len(r[i]) for r in [header, *rows]) for i in range(3)]

    def line(values: list[str]) -> str:
        return " | ".join(v.ljust(w) for v, w in zip(values, widths, strict=True)).rstrip()

    separator = "-+-".join("-" * w for w in widths)
    return (
        "\n".join(["Tabela de símbolos", line(header), separator, *(line(r) for r in rows)]) + "\n"
    )


def format_tokens(tokens: Sequence[ResolvedToken]) -> str:
    """Um token por linha, com a posição no fonte: `linha:coluna  <lexema, categoria>`."""
    width = max((len(f"{t.line}:{t.column}") for t in tokens), default=0)
    lines = [f"{f'{t.line}:{t.column}'.ljust(width)}  {t}" for t in tokens]
    return "\n".join(["Tokens", *lines]) + "\n"


def format_verdict(execution: Execution) -> str:
    """Indica se a entrada é aceita e, se não for, por quê."""
    if execution.accepted:
        return "Entrada ACEITA: léxica e sintaticamente correta."

    errors = execution.lexical_errors
    if errors:
        details = "\n".join(
            f"  linha {t.line}, coluna {t.column}: lexema inválido '{t.lexeme}'" for t in errors
        )
        return f"Entrada REJEITADA: {len(errors)} erro(s) léxico(s):\n{details}"

    assert execution.parse is not None and execution.parse.error is not None
    return f"Entrada REJEITADA: {execution.parse.error}"
