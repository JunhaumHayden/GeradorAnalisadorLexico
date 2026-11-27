"""Closure e coleção canônica de itens LR(0) (Aho, figuras 4.32 e 4.33)."""

from __future__ import annotations

from collections.abc import Iterable

from gas.domain import Grammar, Item, Lr0Automaton, NonTerminal, Production, Symbol


def augment(grammar: Grammar) -> Grammar:
    """Gramática aumentada: a produção 0 é `S' ::= S`, com S' um símbolo novo."""
    taken = {nt.name for nt in grammar.nonterminals}
    name = grammar.start.name + "'"
    while name in taken:
        name += "'"
    new_start = NonTerminal(name)
    return Grammar((Production(new_start, (grammar.start,)), *grammar.productions), new_start)


def closure(items: Iterable[Item], grammar: Grammar) -> frozenset[Item]:
    """CLOSURE(I): adiciona `[B -> . gama]` para todo `B` que segue o ponto em algum item."""
    result = set(items)
    pending = list(result)
    while pending:
        item = pending.pop()
        body = grammar.productions[item.production].body
        if item.dot >= len(body):
            continue
        symbol = body[item.dot]
        if not isinstance(symbol, NonTerminal):
            continue
        for index in grammar.by_head.get(symbol, ()):
            new_item = Item(index, 0)
            if new_item not in result:
                result.add(new_item)
                pending.append(new_item)
    return frozenset(result)


def goto(items: Iterable[Item], symbol: Symbol, grammar: Grammar) -> frozenset[Item]:
    """GOTO(I, X): fecho dos itens de I com o ponto avançado sobre X (vazio se não houver)."""
    moved = set()
    for item in items:
        body = grammar.productions[item.production].body
        if item.dot < len(body) and body[item.dot] == symbol:
            moved.add(Item(item.production, item.dot + 1))
    return closure(moved, grammar) if moved else frozenset()


def canonical_collection(grammar: Grammar) -> Lr0Automaton:
    """Coleção canônica de conjuntos de itens LR(0) da gramática aumentada.

    Os estados são numerados na ordem de descoberta (busca em largura, símbolos
    na ordem dos itens), o que torna a saída determinística. O estado 0 é o
    fecho de `[S' -> . S]`.
    """
    initial = closure([Item(0, 0)], grammar)
    states = [initial]
    ids = {initial: 0}
    transitions: dict[int, dict[Symbol, int]] = {}

    index = 0
    while index < len(states):
        items = states[index]
        row: dict[Symbol, int] = {}
        for symbol in _symbols_after_dot(items, grammar):
            target = goto(items, symbol, grammar)
            if target not in ids:
                ids[target] = len(states)
                states.append(target)
            row[symbol] = ids[target]
        transitions[index] = row
        index += 1

    return Lr0Automaton(states, transitions)


def kernel(items: Iterable[Item]) -> list[Item]:
    """Itens do núcleo: o inicial `[S' -> . S]` e os que têm o ponto após o início."""
    return sorted(i for i in items if i.dot > 0 or i.production == 0)


def _symbols_after_dot(items: Iterable[Item], grammar: Grammar) -> list[Symbol]:
    found: dict[Symbol, None] = {}
    for item in sorted(items):
        body = grammar.productions[item.production].body
        if item.dot < len(body):
            found.setdefault(body[item.dot])
    return list(found)
