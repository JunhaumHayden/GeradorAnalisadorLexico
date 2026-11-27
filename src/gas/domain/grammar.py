"""Gramática livre de contexto: símbolos, produções e a gramática em si.

Convenções de exibição: não terminais como `<nome>`, terminais como escritos
e a cadeia vazia (ε) como `&`. Um terminal escrito entre aspas na gramática
(`"("`) e o mesmo texto sem aspas são o mesmo terminal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property


@dataclass(frozen=True, order=True)
class Terminal:
    name: str

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True, order=True)
class NonTerminal:
    name: str

    def __str__(self) -> str:
        return f"<{self.name}>"


Symbol = Terminal | NonTerminal

END = Terminal("$")
"""Marcador de fim de entrada. Não pode aparecer em gramáticas de usuário."""

EPSILON = "&"
"""Notação de ε (corpo vazio) no arquivo de gramática e na exibição."""


@dataclass(frozen=True)
class Production:
    head: NonTerminal
    body: tuple[Symbol, ...]
    # Linha de origem no arquivo da gramática (0 = sintética). É só metadado para
    # mensagens: não entra na igualdade (nem é gravada junto com a tabela).
    line: int = field(default=0, compare=False)

    def __str__(self) -> str:
        return f"{self.head} ::= {' '.join(map(str, self.body)) or EPSILON}"


@dataclass(frozen=True)
class Grammar:
    """Lista ordenada de produções; o símbolo inicial é `start`."""

    productions: tuple[Production, ...]
    start: NonTerminal

    @cached_property
    def terminals(self) -> tuple[Terminal, ...]:
        found = {s for p in self.productions for s in p.body if isinstance(s, Terminal)}
        return tuple(sorted(found))

    @cached_property
    def nonterminals(self) -> tuple[NonTerminal, ...]:
        """Não terminais na ordem em que aparecem como cabeça de produção."""
        return tuple(dict.fromkeys(p.head for p in self.productions))

    @cached_property
    def by_head(self) -> dict[NonTerminal, tuple[int, ...]]:
        """Índices das produções de cada não terminal."""
        index: dict[NonTerminal, list[int]] = {}
        for number, production in enumerate(self.productions):
            index.setdefault(production.head, []).append(number)
        return {head: tuple(numbers) for head, numbers in index.items()}
