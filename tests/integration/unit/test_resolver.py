import pytest

from gal.application import generate_analyzer
from gal.domain import ERROR_PATTERN, Token
from integration.adapters import (
    TokenResolver,
    find_unproducible_terminals,
    to_parser_tokens,
)
from integration.symbol_table import SymbolTable


@pytest.fixture
def resolver():
    terminals = ["id", "num_int", "num_real", "(", "se", "num_int"]
    return TokenResolver(terminals, SymbolTable(["se"]))


def test_reserved_word_keeps_its_lexeme_as_terminal_and_shows_pr(resolver):
    token = resolver.resolve(Token("se", "id", 1, 1))
    assert (token.terminal, token.category, token.address) == ("se", "PR", 0)
    assert str(token) == "<se, PR>"


def test_identifier_goes_to_the_symbol_table(resolver):
    token = resolver.resolve(Token("x", "id", 2, 5))
    assert (token.terminal, token.category, token.address) == ("id", "id", 1)
    assert str(token) == "<id, 1>"
    assert (token.line, token.column) == (2, 5)


def test_repeated_identifier_reuses_its_address(resolver):
    first = resolver.resolve(Token("x", "id"))
    other = resolver.resolve(Token("y", "id"))
    again = resolver.resolve(Token("x", "id"))
    assert (first.address, other.address, again.address) == (1, 2, 1)


def test_constants_also_go_to_the_symbol_table(resolver):
    token = resolver.resolve(Token("10", "num_int"))
    assert str(token) == "<num_int, 1>"
    assert token.terminal == "num_int"


def test_literal_symbol_is_matched_by_lexeme_whatever_the_pattern_name():
    resolver = TokenResolver(["("], SymbolTable())
    token = resolver.resolve(Token("(", "abre_par"))
    assert (token.terminal, token.address) == ("(", None)
    assert str(token) == "<(, abre_par>"


def test_literal_symbols_do_not_enter_the_symbol_table():
    symbols = SymbolTable()
    TokenResolver(["("], symbols).resolve(Token("(", "abre_par"))
    assert len(symbols) == 0


def test_pattern_name_beats_lexeme_when_both_are_terminals(resolver):
    # Um identificador chamado "num_int" continua sendo um `id`.
    token = resolver.resolve(Token("num_int", "id"))
    assert token.terminal == "id"


def test_unknown_token_falls_back_to_the_pattern_name(resolver):
    token = resolver.resolve(Token("?", "outro"))
    assert (token.terminal, token.address) == ("outro", None)


def test_lexical_error_is_flagged(resolver):
    token = resolver.resolve(Token("@", ERROR_PATTERN, 3, 9))
    assert token.is_error
    assert token.terminal == ERROR_PATTERN
    assert str(token) == "<@, erro!>"
    assert not resolver.resolve(Token("x", "id")).is_error


def test_to_parser_tokens_exposes_terminal_as_pattern(resolver):
    resolved = [resolver.resolve(Token("se", "id", 1, 1)), resolver.resolve(Token("x", "id", 1, 4))]
    parser_tokens = to_parser_tokens(resolved)
    assert [(t.pattern, t.lexeme, t.line, t.column) for t in parser_tokens] == [
        ("se", "se", 1, 1),
        ("id", "x", 1, 4),
    ]


def test_find_unproducible_terminals():
    lexical = generate_analyzer("id: [a-z]+\nnum_int: [0-9]+\nabre: \\(\n").table
    terminals = ["id", "num_int", "(", ")", "se", "entao", "+"]
    missing = find_unproducible_terminals(terminals, lexical, ["se"], ["id", "num_int", "abre"])
    # ")" e "+" não têm padrão; "entao" seria lido como id (faltou declará-lo reservado).
    assert missing == [")", "+", "entao"]


def test_terminal_that_is_both_reserved_and_a_pattern_name_is_producible():
    lexical = generate_analyzer("id: [a-z]+\n").table
    assert find_unproducible_terminals(["id", "se"], lexical, ["se"], ["id"]) == []
