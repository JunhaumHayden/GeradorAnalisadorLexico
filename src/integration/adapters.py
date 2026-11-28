"""Adaptação dos tokens do GAL para a entrada do GAS.

O GAL entrega `<lexema, padrão>`; o GAS espera, em cada token, o nome do
*terminal da gramática*. Este módulo faz a ponte e consulta a tabela de
símbolos, na ordem abaixo (a primeira regra que se aplica vale):

1. erro léxico                      -> terminal `erro!` (o GAS o rejeitará);
2. lexema é palavra reservada (TS)  -> terminal = o próprio lexema, `<for, PR>`;
3. padrão é terminal da gramática   -> terminal = padrão (`id`, `num_int`, ...);
   o lexema vai para a TS, `<id, 31>`;
4. lexema é terminal da gramática   -> terminal = lexema (símbolos literais
   como `"("` ou `":="`, qualquer que seja o nome do padrão no léxico);
5. caso contrário                   -> terminal = padrão (o GAS dará erro sintático).
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass

from gal.application import run_analyzer
from gal.domain import ERROR_PATTERN, Dfa, Token
from integration.symbol_table import RESERVED_CATEGORY, SymbolTable


@dataclass(frozen=True)
class ResolvedToken:
    """Token depois da consulta à tabela de símbolos."""

    lexeme: str
    category: str  # "PR", nome do padrão léxico ou "erro!"
    terminal: str  # terminal da gramática que o GAS recebe
    address: int | None  # endereço na TS, se o lexema está nela
    line: int
    column: int

    @property
    def is_error(self) -> bool:
        return self.category == ERROR_PATTERN

    def __str__(self) -> str:
        if self.address is None or self.category == RESERVED_CATEGORY:
            return f"<{self.lexeme}, {self.category}>"
        return f"<{self.category}, {self.address}>"


@dataclass(frozen=True)
class ParserToken:
    """Token no formato que o GAS aceita (`TokenLike`)."""

    pattern: str  # aqui, o terminal da gramática
    lexeme: str
    line: int
    column: int


class TokenResolver:
    def __init__(self, terminals: Iterable[str], symbols: SymbolTable) -> None:
        self._terminals = frozenset(terminals)
        self._symbols = symbols

    def resolve(self, token: Token) -> ResolvedToken:
        where = (token.line, token.column)
        if token.is_error:
            return ResolvedToken(token.lexeme, ERROR_PATTERN, ERROR_PATTERN, None, *where)

        known = self._symbols.lookup(token.lexeme)
        if known is not None and known.category == RESERVED_CATEGORY:
            return ResolvedToken(
                token.lexeme, RESERVED_CATEGORY, token.lexeme, known.address, *where
            )

        if token.pattern in self._terminals:
            entry = self._symbols.register(token.lexeme, token.pattern)
            return ResolvedToken(
                token.lexeme, entry.category, entry.category, entry.address, *where
            )

        terminal = token.lexeme if token.lexeme in self._terminals else token.pattern
        return ResolvedToken(token.lexeme, token.pattern, terminal, None, *where)


def to_parser_tokens(tokens: Iterable[ResolvedToken]) -> list[ParserToken]:
    return [ParserToken(t.terminal, t.lexeme, t.line, t.column) for t in tokens]


def find_unproducible_terminals(
    terminals: Collection[str],
    lexical_table: Dfa,
    reserved_words: Collection[str],
    token_names: Collection[str],
) -> list[str]:
    """Terminais da gramática que o analisador léxico nunca conseguirá entregar.

    Um terminal é produzível se for palavra reservada, nome de padrão léxico, ou
    se o próprio texto dele for lido como um único token que as regras acima
    mapeiam de volta para ele. Os demais deixariam partes da gramática
    inalcançáveis (ou, pior, só dariam erro sintático em tempo de execução).
    """
    resolver = TokenResolver(terminals, SymbolTable(reserved_words))
    unproducible = []
    for terminal in sorted(terminals):
        if terminal in reserved_words or terminal in token_names:
            continue
        tokens = run_analyzer(lexical_table, terminal)
        if len(tokens) == 1 and resolver.resolve(tokens[0]).terminal == terminal:
            continue
        unproducible.append(terminal)
    return unproducible
