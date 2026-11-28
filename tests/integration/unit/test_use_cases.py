import pytest

from gal.domain import DefinitionError
from gas.domain import ConflictError, GrammarSyntaxError
from integration.use_cases import analyze_source, generate_project, read_reserved_words
from support import EX01_GRAMMAR

LEXICAL = "id: [a-z]+\nnum_int: [0-9]+\nsoma: \\+\n"
GRAMMAR = '<E> ::= <E> "+" <T> | <T>\n<T> ::= id | num_int\n'


def test_read_reserved_words_accepts_many_per_line_comments_and_blanks():
    text = "# cabeçalho\nse entao senao   # fim da linha\n\nenquanto\nse\n"
    assert read_reserved_words(text) == ("se", "entao", "senao", "enquanto")


def test_read_reserved_words_empty():
    assert read_reserved_words("") == ()
    assert read_reserved_words("# nada\n") == ()


def test_generation_reports_every_step_in_order():
    messages: list[str] = []
    generate_project(LEXICAL, GRAMMAR, ["se"], log=messages.append)
    assert messages == [
        "Iniciando gerador léxico",
        "Lendo as definições regulares",
        "Gerando um AFD para cada ER (algoritmo de Aho)",
        "Minimizando os AFDs",
        "Gerando o AFND (união por ε-transições)",
        "Determinizando o AFND (tabela léxica)",
        "Tokens gerados: id, num_int, soma",
        "Carregando 1 palavra(s) reservada(s) na tabela de símbolos",
        "Iniciando gerador sintático",
        "Lendo a gramática",
        "Calculando FIRST",
        "Calculando FOLLOW",
        "Construindo a coleção canônica de itens LR(0)",
        "Construindo a tabela SLR",
        "Verificando a compatibilidade entre o léxico e a gramática",
        "Geração concluída",
    ]


def test_generation_without_log_callback_is_silent():
    generation = generate_project(LEXICAL, GRAMMAR)
    assert generation.warnings == ()


def test_project_carries_tables_reserved_words_and_terminals():
    project = generate_project(LEXICAL, GRAMMAR, ["se", "se", "entao"]).project
    assert project.reserved_words == ("se", "entao")
    assert project.terminals == ("+", "id", "num_int")
    assert project.lexical_table is not None
    assert project.parse_table is not None


def test_unproducible_terminals_become_warnings_and_are_logged():
    messages: list[str] = []
    generation = generate_project(LEXICAL, GRAMMAR + '<T> ::= "(" <E> ")"\n', log=messages.append)
    assert [w for w in generation.warnings if "'('" in w or "')'" in w]
    assert any(m.startswith("AVISO: o terminal '(' ") for m in messages)


def test_shift_reduce_conflict_is_a_warning_but_strict_makes_it_an_error():
    grammar = EX01_GRAMMAR.read_text(encoding="utf-8")
    lexical = "id: [a-z]+\n"
    generation = generate_project(lexical, grammar)
    assert any("senao" in w and "shift/reduce" in w for w in generation.warnings)
    with pytest.raises(ConflictError):
        generate_project(lexical, grammar, strict=True)


def test_invalid_inputs_propagate_the_original_errors():
    with pytest.raises(DefinitionError):
        generate_project("id: [a-z\n", GRAMMAR)
    with pytest.raises(GrammarSyntaxError):
        generate_project(LEXICAL, "<E> ::= <X>\n")


def test_analysis_stops_before_parsing_when_there_is_a_lexical_error():
    project = generate_project(LEXICAL, GRAMMAR).project
    execution = analyze_source(project, "a + @ + b")
    assert execution.parse is None
    assert not execution.accepted
    assert [t.lexeme for t in execution.lexical_errors] == ["@"]


def test_analysis_accepts_and_rejects():
    project = generate_project(LEXICAL, GRAMMAR).project
    assert analyze_source(project, "a + 1 + b").accepted
    rejected = analyze_source(project, "a + + b")
    assert not rejected.accepted
    assert rejected.parse is not None
    assert rejected.parse.error.lexeme == "+"


def test_each_analysis_starts_from_a_fresh_symbol_table():
    project = generate_project(LEXICAL, GRAMMAR, ["se"]).project
    first = analyze_source(project, "a + b")
    second = analyze_source(project, "c")
    assert [e.lexeme for e in first.symbols] == ["se", "a", "b"]
    assert [e.lexeme for e in second.symbols] == ["se", "c"]
