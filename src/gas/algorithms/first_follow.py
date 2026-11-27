"""Algoritmos FIRST e FOLLOW (Aho, seção 4.4.2).

Convenção: `nullable` é o conjunto de não terminais que derivam ε. Em vez de
colocar ε dentro de FIRST, ele é representado por pertencer a `nullable`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from gas.domain import END, Grammar, NonTerminal, Symbol, Terminal

FirstSets = dict[Symbol, frozenset[Terminal]]
FollowSets = dict[NonTerminal, frozenset[Terminal]]


def compute_first(grammar: Grammar) -> tuple[FirstSets, frozenset[NonTerminal]]:
    """FIRST de todo símbolo da gramática e o conjunto de não terminais anuláveis."""
    first: dict[Symbol, set[Terminal]] = {t: {t} for t in grammar.terminals}
    first.update({nt: set() for nt in grammar.nonterminals})
    nullable: set[NonTerminal] = set()

    changed = True
    while changed:
        changed = False
        for production in grammar.productions:
            head = production.head
            if head not in nullable and all(s in nullable for s in production.body):
                nullable.add(head)
                changed = True
            for symbol in production.body:
                before = len(first[head])
                first[head] |= first[symbol]
                changed |= len(first[head]) != before
                if symbol not in nullable:
                    break

    return {s: frozenset(v) for s, v in first.items()}, frozenset(nullable)


def first_of_sequence(
    symbols: Sequence[Symbol],
    first: Mapping[Symbol, frozenset[Terminal]],
    nullable: frozenset[NonTerminal],
) -> tuple[frozenset[Terminal], bool]:
    """FIRST de uma cadeia de símbolos e se ela deriva ε."""
    result: set[Terminal] = set()
    for symbol in symbols:
        result |= first[symbol]
        if symbol not in nullable:
            return frozenset(result), False
    return frozenset(result), True


def compute_follow(
    grammar: Grammar,
    first: Mapping[Symbol, frozenset[Terminal]],
    nullable: frozenset[NonTerminal],
) -> FollowSets:
    """FOLLOW de todo não terminal (`$` pertence ao FOLLOW do símbolo inicial)."""
    follow: dict[NonTerminal, set[Terminal]] = {nt: set() for nt in grammar.nonterminals}
    follow[grammar.start].add(END)

    changed = True
    while changed:
        changed = False
        for production in grammar.productions:
            # Percorre o corpo de trás para frente mantendo o que pode vir depois.
            trailer: set[Terminal] = set(follow[production.head])
            for symbol in reversed(production.body):
                if isinstance(symbol, Terminal):
                    trailer = {symbol}
                    continue
                if not trailer <= follow[symbol]:
                    follow[symbol] |= trailer
                    changed = True
                trailer = trailer | first[symbol] if symbol in nullable else set(first[symbol])

    return {nt: frozenset(v) for nt, v in follow.items()}
