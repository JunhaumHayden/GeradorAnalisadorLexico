import pytest

from gas.algorithms import lr_parser, parse
from gas.application import generate_parser
from gas.domain import (
    END,
    ConflictError,
    GasError,
    NonTerminal,
    ParseStep,
    ParseTable,
    Production,
    Reduce,
)
from support import Word, words

EXPRESSIONS = """
<E> ::= <E> "+" <T> | <T>
<T> ::= <T> "*" <F> | <F>
<F> ::= "(" <E> ")" | id
"""


@pytest.fixture(scope="module")
def table():
    return generate_parser(EXPRESSIONS).table


@pytest.mark.parametrize(
    "text",
    ["id", "id + id", "id + id * id", "( id )", "( id + id ) * id", "( ( id ) )", "id * id * id"],
)
def test_accepts_valid_sentences(table, text):
    result = parse(table, words(text))
    assert result.accepted
    assert result.error is None
    assert result.steps[-1].action == "aceitar"


@pytest.mark.parametrize("text", ["", "id id", "+ id", "id +", "( id", "id )", "( )", "id * * id"])
def test_rejects_invalid_sentences(table, text):
    result = parse(table, words(text))
    assert not result.accepted
    assert result.error is not None
    assert result.steps[-1].action == "erro"


def test_single_identifier_trace(table):
    result = parse(table, words("id"))
    assert [step.action for step in result.steps] == [
        "empilhar 5",
        "reduzir <F> ::= id",
        "reduzir <T> ::= <F>",
        "reduzir <E> ::= <T>",
        "aceitar",
    ]


def test_trace_shows_states_and_symbols_interleaved(table):
    result = parse(table, words("id + id"))
    assert result.steps[0] == ParseStep(("0",), "id", "empilhar 5")
    assert result.steps[1].stack == ("0", "id", "5")
    assert result.steps[-1].lookahead == "$"


def test_error_in_the_middle_reports_token_position_and_expectations(table):
    result = parse(table, words("id id"))
    error = result.error
    assert (error.lexeme, error.line, error.column) == ("id", 1, 4)
    assert not error.at_end
    assert "+" in error.expected
    assert "$" in error.expected
    assert "linha 1, coluna 4" in str(error)


def test_error_at_end_of_input(table):
    error = parse(table, words("id +")).error
    assert error.at_end
    assert error.lexeme is None
    assert set(error.expected) == {"(", "id"}
    assert "fim inesperado da entrada" in str(error)


def test_terminal_unknown_to_the_grammar_is_a_syntax_error(table):
    error = parse(table, [Word("xyz", "xyz", 3, 7)]).error
    assert (error.pattern, error.lexeme, error.line, error.column) == ("xyz", "xyz", 3, 7)


def test_empty_input_is_accepted_when_the_language_contains_epsilon():
    table = generate_parser("<S> ::= a <S>\n<S> ::= &\n").table
    assert parse(table, []).accepted
    assert parse(table, words("a a a")).accepted
    assert not parse(table, words("a b")).accepted


def test_nested_epsilon_reductions():
    table = generate_parser("<S> ::= <A> <B> c\n<A> ::= &\n<B> ::= &\n").table
    assert parse(table, words("c")).accepted
    assert not parse(table, words("c c")).accepted


def test_dangling_else_attaches_to_the_nearest_if():
    table = generate_parser("<S> ::= if <S> | if <S> else <S> | x\n").table
    result = parse(table, words("if if x else x"))
    assert result.accepted
    actions = [step.action for step in result.steps]
    # O else é empilhado (shift) e a redução "if S else S" vem antes da de "if S":
    # ou seja, o else pertence ao if mais interno.
    shift_else = next(
        i
        for i, s in enumerate(result.steps)
        if s.lookahead == "else" and s.action.startswith("empilhar")
    )
    assert shift_else < actions.index("reduzir <S> ::= if <S> else <S>")
    assert actions.index("reduzir <S> ::= if <S> else <S>") < actions.index(
        "reduzir <S> ::= if <S>"
    )


def test_does_not_modify_the_token_list(table):
    tokens = words("id + id")
    parse(table, tokens)
    assert [t.pattern for t in tokens] == ["id", "+", "id"]


def test_cyclic_grammar_is_rejected_at_generation():
    with pytest.raises(ConflictError):
        generate_parser("<S> ::= <A>\n<A> ::= <S> | x\n")


def test_step_limit_stops_a_looping_table(monkeypatch):
    # Tabela (corrompida de propósito) que reduz S -> & para sempre sem consumir entrada.
    # O limite real é de ~11 mil passos (e cada passo copia a pilha); aqui o reduzimos.
    monkeypatch.setattr(lr_parser, "_BASE_STEP_LIMIT", 50)
    start, augmented = NonTerminal("S"), NonTerminal("S'")
    table = ParseTable(
        productions=(Production(augmented, (start,)), Production(start, ())),
        action={0: {END: Reduce(1)}},
        goto={0: {start: 0}},
    )
    with pytest.raises(GasError, match="não terminou"):
        parse(table, [])
