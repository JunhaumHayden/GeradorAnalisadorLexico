"""Construção da tabela do analisador SLR (Aho, algoritmo 4.46).

Para cada estado `I_i` da coleção canônica:
  * `[A -> alfa . a beta]` com GOTO(I_i, a) = I_j  =>  ACTION[i, a] = shift j;
  * `[A -> alfa .]`, A != S'                    =>  ACTION[i, a] = reduce A -> alfa,
                                                  para todo a em FOLLOW(A);
  * `[S' -> S .]`                            =>  ACTION[i, $] = accept;
  * GOTO(I_i, A) = I_j                       =>  GOTO[i, A] = j.

Quando duas ações disputam a mesma célula, registra-se um `Conflict`. A célula
fica com o shift (shift/reduce) ou com a produção de menor índice
(reduce/reduce); quem chama decide se isso é aceitável.
"""

from __future__ import annotations

from collections.abc import Mapping

from gas.domain import (
    END,
    Accept,
    Action,
    Conflict,
    Grammar,
    Lr0Automaton,
    NonTerminal,
    ParseTable,
    Reduce,
    Shift,
    Terminal,
)


def build_slr_table(
    grammar: Grammar,
    automaton: Lr0Automaton,
    follow: Mapping[NonTerminal, frozenset[Terminal]],
) -> ParseTable:
    """Monta ACTION/GOTO. `grammar` é a gramática aumentada; `follow` é o da original."""
    count = len(automaton.states)
    action: dict[int, dict[Terminal, Action]] = {state: {} for state in range(count)}
    goto_table: dict[int, dict[NonTerminal, int]] = {state: {} for state in range(count)}
    conflicts: list[Conflict] = []

    def place(state: int, terminal: Terminal, new: Action) -> None:
        existing = action[state].get(terminal)
        if existing is None:
            action[state][terminal] = new
        elif existing != new:
            kind = (
                "shift/reduce"
                if isinstance(existing, Shift) or isinstance(new, Shift)
                else "reduce/reduce"
            )
            kept = existing if _rank(existing) <= _rank(new) else new
            action[state][terminal] = kept
            conflicts.append(Conflict(state, terminal, kind, (existing, new), kept))

    # Shifts primeiro: assim, num conflito shift/reduce, `existing` é sempre o shift.
    for state, row in automaton.transitions.items():
        for symbol, target in row.items():
            if isinstance(symbol, Terminal):
                place(state, symbol, Shift(target))
            else:
                goto_table[state][symbol] = target

    for state, items in enumerate(automaton.states):
        for item in sorted(items):
            production = grammar.productions[item.production]
            if item.dot < len(production.body):
                continue
            if item.production == 0:
                place(state, END, Accept())
                continue
            for terminal in sorted(follow[production.head]):
                place(state, terminal, Reduce(item.production))

    return ParseTable(
        productions=grammar.productions,
        action=action,
        goto=goto_table,
        conflicts=tuple(conflicts),
    )


def _rank(action: Action) -> tuple[int, int]:
    """Prioridade na resolução: shift e accept vencem; entre reduces, o menor índice."""
    match action:
        case Shift():
            return (0, 0)
        case Accept():
            return (0, 1)
        case Reduce(production):
            return (1, production)
    raise TypeError(f"ação desconhecida: {action!r}")
