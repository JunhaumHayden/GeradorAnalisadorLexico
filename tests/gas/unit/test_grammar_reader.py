import pytest

from gas.application import parse_grammar
from gas.domain import END, GrammarSyntaxError, NonTerminal, Terminal


def test_reads_productions_one_per_line():
    grammar = parse_grammar('<E> ::= <T> "+" <E>\n<E> ::= <T>\n<T> ::= id\n')
    assert [str(p) for p in grammar.productions] == [
        "<E> ::= <T> + <E>",
        "<E> ::= <T>",
        "<T> ::= id",
    ]
    assert grammar.start == NonTerminal("E")


def test_alternatives_with_bar_become_separate_productions():
    grammar = parse_grammar("<T> ::= inteiro | real | booleano\n")
    assert [str(p) for p in grammar.productions] == [
        "<T> ::= inteiro",
        "<T> ::= real",
        "<T> ::= booleano",
    ]


def test_quoted_and_bare_terminals_are_the_same_terminal():
    grammar = parse_grammar('<S> ::= "a" a\n')
    assert grammar.productions[0].body == (Terminal("a"), Terminal("a"))


def test_quoted_terminal_may_contain_special_characters():
    grammar = parse_grammar('<S> ::= ":=" "<>" ".." "|"\n')
    assert [t.name for t in grammar.productions[0].body] == [":=", "<>", "..", "|"]


def test_ampersand_is_the_empty_string():
    grammar = parse_grammar("<S> ::= a <S>\n<S> ::= &\n")
    assert grammar.productions[1].body == ()
    assert str(grammar.productions[1]) == "<S> ::= &"


def test_quoted_ampersand_is_an_ordinary_terminal():
    grammar = parse_grammar('<S> ::= "&"\n')
    assert grammar.productions[0].body == (Terminal("&"),)


def test_comments_and_blank_lines_are_ignored_and_lines_are_recorded():
    grammar = parse_grammar("# comentário\n\n<S> ::= a\n\n<S> ::= b\n")
    assert [p.line for p in grammar.productions] == [3, 5]


def test_terminals_and_nonterminals_are_collected():
    grammar = parse_grammar("<S> ::= <A> b\n<A> ::= a | &\n")
    assert grammar.terminals == (Terminal("a"), Terminal("b"))
    assert grammar.nonterminals == (NonTerminal("S"), NonTerminal("A"))


def test_crlf_line_endings():
    grammar = parse_grammar("<S> ::= a\r\n<S> ::= b\r\n")
    assert len(grammar.productions) == 2


@pytest.mark.parametrize(
    ("text", "fragment"),
    [
        ("", "não tem produções"),
        ("# só comentário\n", "não tem produções"),
        ("<S> a\n", "esperado"),
        ("S ::= a\n", "cabeça da produção"),
        ("<> ::= a\n", "cabeça da produção"),
        ("<S> ::=\n", "alternativa vazia"),
        ("<S> ::= a |\n", "alternativa vazia"),
        ("<S> ::= | a\n", "alternativa vazia"),
        ("<S> ::= a &\n", "única coisa"),
        ("<S> ::= <A>\n", "nunca definido"),
        ("<S> ::= <A b\n", "malformado"),
        ('<S> ::= "a\n', "aspas"),
        ('<S> ::= ""\n', "terminal vazio"),
        ("<S> ::= a\n<S> ::= a\n", "repetida"),
        ("<S> ::= $\n", "reservado"),
    ],
)
def test_syntax_errors(text, fragment):
    with pytest.raises(GrammarSyntaxError) as info:
        parse_grammar(text)
    assert fragment in str(info.value)


def test_error_reports_the_line():
    with pytest.raises(GrammarSyntaxError, match="linha 3"):
        parse_grammar("<S> ::= a\n\n<S> b\n")


def test_end_marker_is_reserved():
    assert Terminal("$") == END
