"""Pipeline completo (léxico + tabela de símbolos + sintático) sobre a linguagem de exemplo."""

from collections import Counter

from gal.infrastructure import read_text
from integration.use_cases import analyze_source
from support import EX01_DIR


def run(project, name):
    return analyze_source(project, read_text(EX01_DIR / name))


def test_example_language_only_warns_about_the_dangling_else(ex01_generation):
    assert len(ex01_generation.warnings) == 1
    assert "senao" in ex01_generation.warnings[0]


def test_every_grammar_terminal_can_be_produced_by_the_lexer(ex01_generation):
    assert not any("não é produzido" in w for w in ex01_generation.warnings)
    assert len(ex01_generation.project.terminals) == 54
    assert len(ex01_generation.project.reserved_words) == 30


def test_correct_program_is_accepted(ex01_project):
    execution = run(ex01_project, "fonte_ok.txt")
    assert execution.accepted
    assert execution.lexical_errors == ()
    assert execution.parse.steps[-1].action == "aceitar"


def test_symbol_table_starts_with_the_reserved_words(ex01_project):
    entries = run(ex01_project, "fonte_ok.txt").symbols
    reserved = [e for e in entries if e.category == "PR"]
    assert len(reserved) == 30
    assert [e.address for e in reserved] == list(range(30))
    assert [e.address for e in entries] == list(range(len(entries)))


def test_each_lexeme_appears_once_in_the_symbol_table(ex01_project):
    entries = run(ex01_project, "fonte_ok.txt").symbols
    assert max(Counter(e.lexeme for e in entries).values()) == 1
    by_category = Counter(e.category for e in entries)
    assert by_category == {"PR": 30, "id": 9, "num_int": 6, "literal": 2}


def test_repeated_identifiers_share_the_same_address(ex01_project):
    execution = run(ex01_project, "fonte_ok.txt")
    soma = [t for t in execution.tokens if t.lexeme == "soma"]
    assert len(soma) > 2
    assert len({t.address for t in soma}) == 1
    assert all(str(t) == f"<id, {soma[0].address}>" for t in soma)


def test_reserved_words_are_tokens_pr_not_ids(ex01_project):
    execution = run(ex01_project, "fonte_ok.txt")
    inicio = [t for t in execution.tokens if t.lexeme == "inicio"]
    assert inicio
    assert all(str(t) == "<inicio, PR>" for t in inicio)


def test_symbols_and_literals_are_tokens_without_symbol_table_entry(ex01_project):
    execution = run(ex01_project, "fonte_ok.txt")
    atrib = next(t for t in execution.tokens if t.lexeme == ":=")
    assert (atrib.terminal, atrib.address, str(atrib)) == (":=", None, "<:=, atrib>")


def test_syntax_error_is_reported_with_its_position(ex01_project):
    execution = run(ex01_project, "fonte_erro_sintatico.txt")
    assert not execution.accepted
    assert execution.lexical_errors == ()
    error = execution.parse.error
    assert (error.lexeme, error.line, error.column) == ("escreva", 5, 16)
    assert "entao" in error.expected


def test_lexical_error_rejects_the_input_without_running_the_parser(ex01_project):
    execution = run(ex01_project, "fonte_erro_lexico.txt")
    assert not execution.accepted
    assert execution.parse is None
    [error] = execution.lexical_errors
    assert (error.lexeme, error.line, error.column) == ("@", 4, 10)


def test_maximal_munch_in_the_language(ex01_project):
    execution = analyze_source(ex01_project, "inicio v[1..10] := 3.14; x := a <= b <> c fim.")
    lexemes = [t.lexeme for t in execution.tokens]
    # "1..10" não vira o real "1." nem dois pontos soltos; ":=", "<=" e "<>" são um token só.
    assert lexemes == [
        *("inicio", "v", "[", "1", "..", "10", "]", ":=", "3.14", ";"),
        *("x", ":=", "a", "<=", "b", "<>", "c", "fim", "."),
    ]
    assert next(t for t in execution.tokens if t.lexeme == "3.14").category == "num_real"
