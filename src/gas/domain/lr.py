"""Itens LR(0), coleção canônica, ações da tabela SLR e conflitos."""

from __future__ import annotations

from dataclasses import dataclass, field

from gas.domain.grammar import NonTerminal, Production, Symbol, Terminal


@dataclass(frozen=True, order=True)
class Item:
    """Item LR(0) `[A -> alfa . beta]`: produção `production` com o ponto na posição `dot`."""

    production: int
    dot: int


@dataclass
class Lr0Automaton:
    """Coleção canônica de conjuntos de itens LR(0) e a função GOTO entre eles."""

    states: list[frozenset[Item]]
    transitions: dict[int, dict[Symbol, int]]


@dataclass(frozen=True)
class Shift:
    state: int


@dataclass(frozen=True)
class Reduce:
    production: int


@dataclass(frozen=True)
class Accept:
    pass


Action = Shift | Reduce | Accept


def describe_action(action: Action, productions: tuple[Production, ...]) -> str:
    match action:
        case Shift(state):
            return f"empilhar {state}"
        case Reduce(production):
            return f"reduzir {productions[production]}"
        case Accept():
            return "aceitar"
    raise TypeError(f"ação desconhecida: {action!r}")


@dataclass(frozen=True)
class Conflict:
    """Dois algoritmos disputam a mesma célula da tabela ACTION."""

    state: int
    terminal: Terminal
    kind: str  # "shift/reduce" ou "reduce/reduce"
    actions: tuple[Action, ...]
    resolved: Action  # ação que ficou na tabela

    def describe(self, productions: tuple[Production, ...]) -> str:
        options = " ou ".join(describe_action(a, productions) for a in self.actions)
        kept = describe_action(self.resolved, productions)
        return (
            f"estado {self.state}, lookahead '{self.terminal}': conflito {self.kind} "
            f"({options}); mantido: {kept}"
        )


@dataclass
class ParseTable:
    """Tabela de análise SLR: ACTION[estado, terminal] e GOTO[estado, não terminal].

    `productions[0]` é a produção de aumento `S' ::= S`; os índices usados em
    `Reduce` referem-se a esta tupla.
    """

    productions: tuple[Production, ...]
    action: dict[int, dict[Terminal, Action]]
    goto: dict[int, dict[NonTerminal, int]]
    start: int = 0
    conflicts: tuple[Conflict, ...] = field(default=(), compare=False)

    @property
    def states(self) -> list[int]:
        return sorted({self.start, *self.action, *self.goto})

    @property
    def terminals(self) -> frozenset[Terminal]:
        """Terminais da gramática (sem o `$`)."""
        return frozenset(s for p in self.productions for s in p.body if isinstance(s, Terminal))
