import pytest

from gas.algorithms import compute_first, compute_follow, first_of_sequence
from gas.application import parse_grammar
from gas.domain import END, NonTerminal, Terminal

# Gramática 4.28 do Aho (expressões sem recursão à esquerda); Ep = E', Tp = T'.
GRAMMAR = """
<E> ::= <T> <Ep>
<Ep> ::= "+" <T> <Ep> | &
<T> ::= <F> <Tp>
<Tp> ::= "*" <F> <Tp> | &
<F> ::= "(" <E> ")" | id
"""


def nt(name):
    return NonTerminal(name)


def ts(*names):
    return frozenset(Terminal(n) for n in names)


@pytest.fixture(scope="module")
def sets():
    grammar = parse_grammar(GRAMMAR)
    first, nullable = compute_first(grammar)
    return grammar, first, nullable, compute_follow(grammar, first, nullable)


def test_first_sets(sets):
    _, first, _, _ = sets
    assert first[nt("E")] == first[nt("T")] == first[nt("F")] == ts("(", "id")
    assert first[nt("Ep")] == ts("+")
    assert first[nt("Tp")] == ts("*")


def test_first_of_a_terminal_is_itself(sets):
    _, first, _, _ = sets
    assert first[Terminal("id")] == ts("id")


def test_nullable_nonterminals(sets):
    _, _, nullable, _ = sets
    assert nullable == frozenset({nt("Ep"), nt("Tp")})


def test_follow_sets(sets):
    _, _, _, follow = sets
    end = frozenset({END})
    assert follow[nt("E")] == follow[nt("Ep")] == ts(")") | end
    assert follow[nt("T")] == follow[nt("Tp")] == ts("+", ")") | end
    assert follow[nt("F")] == ts("+", "*", ")") | end


def test_first_of_sequence(sets):
    _, first, nullable, _ = sets
    ep, tp = nt("Ep"), nt("Tp")
    assert first_of_sequence([ep, tp], first, nullable) == (ts("+", "*"), True)
    assert first_of_sequence([ep, Terminal("id")], first, nullable) == (ts("+", "id"), False)
    assert first_of_sequence([], first, nullable) == (frozenset(), True)


def test_nullable_chain_propagates_first_and_follow():
    grammar = parse_grammar("<S> ::= <A> <B> c\n<A> ::= a | &\n<B> ::= b | &\n")
    first, nullable = compute_first(grammar)
    follow = compute_follow(grammar, first, nullable)
    assert first[nt("S")] == ts("a", "b", "c")
    assert follow[nt("A")] == ts("b", "c")
    assert follow[nt("B")] == ts("c")
    assert nt("S") not in nullable


def test_start_symbol_follow_contains_end_marker_even_if_unused():
    grammar = parse_grammar("<S> ::= a\n")
    first, nullable = compute_first(grammar)
    assert compute_follow(grammar, first, nullable)[nt("S")] == frozenset({END})


def test_follow_through_a_trailing_nullable():
    grammar = parse_grammar("<S> ::= <A> <B>\n<A> ::= a\n<B> ::= b | &\n")
    first, nullable = compute_first(grammar)
    follow = compute_follow(grammar, first, nullable)
    assert END in follow[nt("A")]  # B é anulável, então o FOLLOW de S chega até A
    assert Terminal("b") in follow[nt("A")]
