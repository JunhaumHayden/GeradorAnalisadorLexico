"""Tabela de símbolos (TS).

Segue o enunciado do trabalho 2:

* as palavras reservadas são carregadas na TS *a priori*, na categoria `PR`;
* ao identificar um lexema, consulta-se a TS: se ele já estiver lá, vale o que
  está registrado (por exemplo `<for, PR>` ou o mesmo `<id, 31>` de antes);
  caso contrário o lexema é incluído e recebe o próximo endereço.

Os endereços (`end_TS`) começam em 0, na ordem de inclusão.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

RESERVED_CATEGORY = "PR"
"""Categoria léxica "Palavra-Reservada"."""


@dataclass(frozen=True)
class SymbolEntry:
    address: int
    lexeme: str
    category: str


class SymbolTable:
    def __init__(self, reserved_words: Iterable[str] = ()) -> None:
        self._entries: list[SymbolEntry] = []
        self._by_lexeme: dict[str, SymbolEntry] = {}
        for word in reserved_words:
            if word not in self._by_lexeme:
                self._insert(word, RESERVED_CATEGORY)

    @property
    def entries(self) -> tuple[SymbolEntry, ...]:
        return tuple(self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    def lookup(self, lexeme: str) -> SymbolEntry | None:
        return self._by_lexeme.get(lexeme)

    def register(self, lexeme: str, category: str) -> SymbolEntry:
        """Devolve a entrada de `lexeme`, incluindo-a (em `category`) se ainda não existir."""
        found = self._by_lexeme.get(lexeme)
        return found if found is not None else self._insert(lexeme, category)

    def _insert(self, lexeme: str, category: str) -> SymbolEntry:
        entry = SymbolEntry(len(self._entries), lexeme, category)
        self._entries.append(entry)
        self._by_lexeme[lexeme] = entry
        return entry
