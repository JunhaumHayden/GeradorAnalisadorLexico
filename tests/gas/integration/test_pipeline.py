"""GAS sobre as gramáticas de exemplo, com sequências de terminais escritas à mão."""

from pathlib import Path

import pytest

from gas.application import generate_parser, run_parser
from gas.infrastructure import read_text
from support import words

EXAMPLES = Path(__file__).resolve().parents[3] / "examples" / "gas"


@pytest.fixture(scope="module")
def ex01():
    return generate_parser(read_text(EXAMPLES / "grammars" / "ex01.txt"))


def test_ex01_is_slr_except_for_the_dangling_else(ex01):
    assert [(c.kind, c.terminal.name) for c in ex01.conflicts] == [("shift/reduce", "senao")]
    assert len(ex01.grammar.productions) == 83
    assert len(ex01.automaton.states) == 179


@pytest.mark.parametrize(
    "text",
    [
        "inicio fim .",
        "inicio id := num_int fim .",
        "var id : inteiro ; inicio id := id + num_int * id fim .",
        "const inteiro id = num_int ; inicio fim .",
        "var id , id : vetor [ num_int ] de real ; inicio fim .",
        "var id : intervalo num_int .. id ; inicio fim .",
        "proc id ( val id : inteiro ; ref id , id : real ) ; inicio fim ; inicio fim .",
        "funcao id : booleano ; inicio fim ; inicio fim .",
        "inicio se id = num_int entao id := num_int senao id := num_int fim .",
        "inicio se id entao se id entao id := id senao id := id fim .",
        "inicio enquanto id < num_int faca id := id + num_int fim .",
        "inicio repita id := id - num_int ate id <= num_int fim .",
        "inicio leia ( id , id ) ; escreva ( literal , id ) fim .",
        "inicio id [ num_int ] := nao id ; id ( num_int , id ) fim .",
        "inicio id := - ( id ou verdadeiro ) e falso fim .",
    ],
)
def test_ex01_accepts_valid_programs(ex01, text):
    result = run_parser(ex01.table, words(text))
    assert result.accepted, result.error


@pytest.mark.parametrize(
    "text",
    [
        "",
        "inicio fim",
        "fim inicio .",
        "inicio se id fim .",
        "inicio id := fim .",
        "var id inteiro ; inicio fim .",
        "inicio id := id + fim .",
        "inicio enquanto id fim .",
        "inicio fim . .",
    ],
)
def test_ex01_rejects_invalid_programs(ex01, text):
    assert not run_parser(ex01.table, words(text)).accepted


def test_ex01_allows_the_empty_command():
    # <comando> ::= & : "enquanto ... faca" sem corpo é sintaticamente válido.
    table = generate_parser(read_text(EXAMPLES / "grammars" / "ex01.txt")).table
    assert run_parser(table, words("inicio enquanto id faca fim .")).accepted


def test_expression_example_files():
    table = generate_parser(read_text(EXAMPLES / "grammars" / "expressoes.txt")).table
    ok = run_parser(table, words(read_text(EXAMPLES / "inputs" / "expr_ok.txt")))
    bad = run_parser(table, words(read_text(EXAMPLES / "inputs" / "expr_erro.txt")))
    assert ok.accepted
    assert not bad.accepted
    assert bad.error.lexeme == ")"
