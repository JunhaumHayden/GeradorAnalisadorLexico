"""Visualização textual de gramática, conjuntos, coleção canônica e tabelas do GAS.

Convenções: `<nome>` é não terminal, `&` é ε, `$` é o fim da entrada, `.` nos
itens é o ponto LR(0), `sN` é shift para o estado N, `rN` é reduzir pela
produção N (numeração da gramática, a partir de 1; a 0 é a de aumento), `acc`
é aceitar e `-` é célula vazia (erro).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from gas.domain import (
    END,
    EPSILON,
    Accept,
    Action,
    Conflict,
    Grammar,
    Item,
    Lr0Automaton,
    NonTerminal,
    ParseStep,
    ParseTable,
    Production,
    Reduce,
    Shift,
    Terminal,
)


def format_grammar(grammar: Grammar) -> str:
    """Produções numeradas a partir de 1 (os números usados nas ações `rN`)."""
    width = len(str(len(grammar.productions)))
    lines = [f"{n:>{width}}: {p}" for n, p in enumerate(grammar.productions, start=1)]
    return "Gramática\n" + "\n".join(lines) + "\n"


def format_first_follow(
    grammar: Grammar,
    first: Mapping[object, frozenset[Terminal]],
    nullable: frozenset[NonTerminal],
    follow: Mapping[NonTerminal, frozenset[Terminal]],
) -> str:
    """FIRST (com `&` quando o não terminal deriva ε) e FOLLOW de cada não terminal."""
    names = [str(nt) for nt in grammar.nonterminals]
    width = max(len(n) for n in names)

    def render(items: list[str]) -> str:
        return "{ " + ", ".join(items) + " }" if items else "{ }"

    first_lines, follow_lines = [], []
    for nt in grammar.nonterminals:
        members = sorted(str(t) for t in first[nt])
        if nt in nullable:
            members.append(EPSILON)
        first_lines.append(f"FIRST({nt})".ljust(width + 8) + " = " + render(members))
        ordered = sorted(str(t) for t in follow[nt] if t != END)
        if END in follow[nt]:
            ordered.append(END.name)
        follow_lines.append(f"FOLLOW({nt})".ljust(width + 9) + " = " + render(ordered))
    return "\n".join(first_lines) + "\n\n" + "\n".join(follow_lines) + "\n"


def format_item(item: Item, productions: tuple[Production, ...]) -> str:
    production = productions[item.production]
    body = [str(s) for s in production.body]
    body.insert(item.dot, ".")
    return f"{production.head} ::= {' '.join(body)}"


def format_collection(
    grammar: Grammar, automaton: Lr0Automaton, *, kernel_only: bool = False
) -> str:
    """Coleção canônica LR(0): itens de cada estado e suas transições GOTO."""
    blocks = []
    for state, items in enumerate(automaton.states):
        shown = [i for i in sorted(items) if not kernel_only or i.dot > 0 or i.production == 0]
        lines = [f"I{state}" + (" (núcleo)" if kernel_only else "")]
        lines += [f"    {format_item(i, grammar.productions)}" for i in shown]
        row = automaton.transitions.get(state, {})
        if row:
            moves = ", ".join(f"{symbol} -> I{target}" for symbol, target in row.items())
            lines.append(f"    goto: {moves}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def format_parse_table(table: ParseTable, *, as_list: bool = False) -> str:
    """Tabela SLR: matriz ACTION/GOTO (padrão) ou uma linha por estado (`as_list`)."""
    return _format_list(table) if as_list else _format_matrix(table)


def format_conflicts(conflicts: Sequence[Conflict], productions: tuple[Production, ...]) -> str:
    return "".join(f"{c.describe(productions)}\n" for c in conflicts)


def format_trace(steps: Sequence[ParseStep]) -> str:
    """Pilha de execução: passo, pilha (estados e símbolos), próxima entrada e ação."""
    rows = [
        [str(n), " ".join(step.stack), step.lookahead, step.action]
        for n, step in enumerate(steps, start=1)
    ]
    return _grid(["passo", "pilha", "entrada", "ação"], rows)


# --- internos ---------------------------------------------------------------


def _cell(action: Action | None) -> str:
    match action:
        case None:
            return "-"
        case Shift(state):
            return f"s{state}"
        case Reduce(production):
            return f"r{production}"
        case Accept():
            return "acc"
    raise TypeError(f"ação desconhecida: {action!r}")


def _format_matrix(table: ParseTable) -> str:
    states = table.states
    terminals = [*sorted(table.terminals), END]
    nonterminals = sorted(
        {nt for row in table.goto.values() for nt in row},
        key=lambda nt: [p.head for p in table.productions].index(nt),
    )

    action_rows = [
        [str(s), *(_cell(table.action.get(s, {}).get(t)) for t in terminals)] for s in states
    ]
    goto_rows = [
        [str(s), *(str(table.goto.get(s, {}).get(nt, "-")) for nt in nonterminals)] for s in states
    ]
    return (
        "ACTION\n"
        + _grid(["estado", *map(str, terminals)], action_rows)
        + "\nGOTO\n"
        + _grid(["estado", *map(str, nonterminals)], goto_rows)
    )


def _format_list(table: ParseTable) -> str:
    lines = []
    for state in table.states:
        actions = ", ".join(
            f"{t} {_cell(a)}" for t, a in sorted(table.action.get(state, {}).items())
        )
        gotos = ", ".join(f"{nt} {s}" for nt, s in sorted(table.goto.get(state, {}).items()))
        lines.append(f"estado {state}")
        if actions:
            lines.append(f"    ACTION: {actions}")
        if gotos:
            lines.append(f"    GOTO:   {gotos}")
    return "\n".join(lines) + "\n"


def _grid(headers: list[str], rows: list[list[str]]) -> str:
    widths = [max(len(r[i]) for r in [headers, *rows]) for i in range(len(headers))]

    def line(values: list[str]) -> str:
        return " | ".join(v.ljust(w) for v, w in zip(values, widths, strict=True)).rstrip()

    separator = "-+-".join("-" * w for w in widths)
    return "\n".join([line(headers), separator, *(line(r) for r in rows)]) + "\n"
