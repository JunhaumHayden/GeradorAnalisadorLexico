"""Persistência da tabela de análise SLR em JSON.

Formato (versão 1): produções (com a de aumento em 0), ACTION e GOTO.
Ações: "s<n>" (shift), "r<n>" (reduce produção n) e "acc".
"""

from __future__ import annotations

import json
from pathlib import Path

from gas.domain import (
    Accept,
    Action,
    NonTerminal,
    ParseTable,
    Production,
    Reduce,
    Shift,
    Symbol,
    TableFormatError,
    Terminal,
)

_VERSION = 1


def save_table(table: ParseTable, path: str | Path) -> None:
    data = {
        "versao": _VERSION,
        "inicial": table.start,
        "producoes": [
            {"cabeca": p.head.name, "corpo": [_encode_symbol(s) for s in p.body]}
            for p in table.productions
        ],
        "acao": {
            str(state): {t.name: _encode_action(a) for t, a in sorted(row.items())}
            for state, row in sorted(table.action.items())
        },
        "desvio": {
            str(state): {nt.name: target for nt, target in sorted(row.items())}
            for state, row in sorted(table.goto.items())
        },
    }
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load_table(path: str | Path) -> ParseTable:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("versao") != _VERSION:
            raise TableFormatError(f"versão de tabela não suportada: {data.get('versao')!r}")
        return ParseTable(
            productions=tuple(
                Production(NonTerminal(p["cabeca"]), tuple(_decode_symbol(s) for s in p["corpo"]))
                for p in data["producoes"]
            ),
            action={
                int(state): {Terminal(name): _decode_action(code) for name, code in row.items()}
                for state, row in data["acao"].items()
            },
            goto={
                int(state): {NonTerminal(name): int(target) for name, target in row.items()}
                for state, row in data["desvio"].items()
            },
            start=int(data["inicial"]),
        )
    except (json.JSONDecodeError, KeyError, TypeError, ValueError, AttributeError) as error:
        raise TableFormatError(f"arquivo de tabela inválido: {path} ({error})") from error


def _encode_symbol(symbol: Symbol) -> list[str]:
    return ["N" if isinstance(symbol, NonTerminal) else "T", symbol.name]


def _decode_symbol(pair: list[str]) -> Symbol:
    kind, name = pair
    if kind == "N":
        return NonTerminal(name)
    if kind == "T":
        return Terminal(name)
    raise ValueError(f"tipo de símbolo desconhecido: {kind!r}")


def _encode_action(action: Action) -> str:
    match action:
        case Shift(state):
            return f"s{state}"
        case Reduce(production):
            return f"r{production}"
        case Accept():
            return "acc"
    raise TypeError(f"ação desconhecida: {action!r}")


def _decode_action(code: str) -> Action:
    if code == "acc":
        return Accept()
    if code[:1] == "s":
        return Shift(int(code[1:]))
    if code[:1] == "r":
        return Reduce(int(code[1:]))
    raise ValueError(f"ação desconhecida: {code!r}")
