import pytest

from gas.application import generate_parser
from gas.domain import END, Accept, ConflictError, Reduce, Shift, Terminal

EXPRESSIONS = """
<E> ::= <E> "+" <T> | <T>
<T> ::= <T> "*" <F> | <F>
<F> ::= "(" <E> ")" | id
"""

# Gramática 4.49 do Aho: não é SLR(1) (conflito shift/reduce em '=').
NOT_SLR = """
<S> ::= <L> "=" <R> | <R>
<L> ::= "*" <R> | id
<R> ::= <L>
"""

DANGLING_ELSE = "<S> ::= if <S> | if <S> else <S> | x\n"


def test_expression_grammar_has_the_twelve_states_of_the_textbook():
    result = generate_parser(EXPRESSIONS)
    assert len(result.automaton.states) == 12
    assert result.conflicts == ()


def test_augmented_grammar_adds_the_start_production_first():
    result = generate_parser(EXPRESSIONS)
    first = result.augmented.productions[0]
    assert first.head.name == "E'"
    assert [str(s) for s in first.body] == ["<E>"]
    assert len(result.augmented.productions) == len(result.grammar.productions) + 1


def test_expression_table_matches_the_textbook_cells():
    table = generate_parser(EXPRESSIONS).table
    assert table.action[0][Terminal("(")] == Shift(4)
    assert table.action[0][Terminal("id")] == Shift(5)
    assert table.action[1][Terminal("+")] == Shift(6)
    assert table.action[1][END] == Accept()
    # estado 2 (E -> T .  e  T -> T . * F): reduzir em ), + e $; empilhar em *.
    assert table.action[2][Terminal("*")] == Shift(7)
    for lookahead in (Terminal(")"), Terminal("+"), END):
        assert isinstance(table.action[2][lookahead], Reduce)


def test_there_is_exactly_one_accept_cell():
    table = generate_parser(EXPRESSIONS).table
    accepts = [a for row in table.action.values() for a in row.values() if isinstance(a, Accept)]
    assert len(accepts) == 1


def test_goto_entries_exist_for_nonterminals_only():
    table = generate_parser(EXPRESSIONS).table
    assert all(isinstance(target, int) for row in table.goto.values() for target in row.values())
    assert {nt.name for row in table.goto.values() for nt in row} == {"E", "T", "F"}


def test_epsilon_production_reduces_on_follow():
    result = generate_parser("<S> ::= <A> b\n<A> ::= &\n")
    reduces = [
        (state, terminal.name)
        for state, row in result.table.action.items()
        for terminal, action in row.items()
        if isinstance(action, Reduce) and not result.table.productions[action.production].body
    ]
    assert [name for _, name in reduces] == ["b"]


def test_non_slr_grammar_reports_the_shift_reduce_conflict():
    result = generate_parser(NOT_SLR)
    assert [(c.kind, c.terminal.name) for c in result.conflicts] == [("shift/reduce", "=")]
    assert isinstance(result.conflicts[0].resolved, Shift)


def test_strict_mode_turns_shift_reduce_into_an_error():
    with pytest.raises(ConflictError, match=r"não é SLR\(1\)"):
        generate_parser(NOT_SLR, strict=True)


def test_dangling_else_is_a_shift_reduce_conflict_resolved_to_shift():
    result = generate_parser(DANGLING_ELSE)
    assert [(c.kind, c.terminal.name) for c in result.conflicts] == [("shift/reduce", "else")]


def test_reduce_reduce_is_always_an_error():
    with pytest.raises(ConflictError, match="reduce/reduce"):
        generate_parser("<S> ::= <A> | <B>\n<A> ::= x\n<B> ::= x\n")


def test_conflict_description_names_state_lookahead_and_actions():
    result = generate_parser(NOT_SLR)
    text = result.conflicts[0].describe(result.table.productions)
    assert "'='" in text
    assert "empilhar" in text
    assert "reduzir" in text


def test_progress_callback_reports_each_stage_in_order():
    messages: list[str] = []
    generate_parser(EXPRESSIONS, progress=messages.append)
    assert messages == [
        "Lendo a gramática",
        "Calculando FIRST",
        "Calculando FOLLOW",
        "Construindo a coleção canônica de itens LR(0)",
        "Construindo a tabela SLR",
    ]
