import io
import json

import pytest

from integration.adapters import ResolvedToken
from integration.banner import BANNER, SUBTITLE, print_banner
from integration.errors import ProjectFormatError
from integration.logger import PREFIX, StepLogger
from integration.project import MANIFEST_FILE, load_project, save_project
from integration.symbol_table import SymbolEntry
from integration.use_cases import analyze_source, generate_project
from integration.views import format_symbol_table, format_tokens, format_verdict

LEXICAL = "id: [a-z]+\nnum_int: [0-9]+\nsoma: \\+\n"
GRAMMAR = '<E> ::= <E> "+" <T> | <T>\n<T> ::= id | num_int\n'


@pytest.fixture(scope="module")
def project():
    return generate_project(LEXICAL, GRAMMAR, ["se"]).project


# --- projeto ---------------------------------------------------------------


def test_project_roundtrip(tmp_path, project):
    save_project(tmp_path / "p", project)
    assert load_project(tmp_path / "p") == project


def test_saved_project_has_the_three_files(tmp_path, project):
    save_project(tmp_path, project)
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "lexica.json",
        "projeto.json",
        "sintatica.json",
    ]


def test_loading_a_directory_that_is_not_a_project(tmp_path):
    with pytest.raises(ProjectFormatError, match="não é um diretório de projeto"):
        load_project(tmp_path)


@pytest.mark.parametrize(
    "content",
    ["lixo", "[]", "{}", '{"versao": 9}', '{"versao": 1, "reservadas": 3, "terminais": []}'],
)
def test_loading_a_corrupt_manifest(tmp_path, project, content):
    save_project(tmp_path, project)
    (tmp_path / MANIFEST_FILE).write_text(content, encoding="utf-8")
    with pytest.raises(ProjectFormatError):
        load_project(tmp_path)


# --- letreiro e logger -----------------------------------------------------
def test_print_banner_writes_the_banner_and_then_the_subtitle():
    stream = io.StringIO()
    print_banner(stream)
    text = stream.getvalue()
    art = BANNER.strip("\n")
    assert art in text
    assert SUBTITLE in text
    assert text.index(art) < text.index(SUBTITLE)


def test_banner_is_not_empty_and_fits_a_terminal():
    rows = BANNER.strip("\n").splitlines()
    assert rows
    assert max(len(row) for row in rows) <= 80


def test_print_banner_works_on_an_ascii_only_terminal():
    # O letreiro é ASCII puro: não pode falhar em terminais sem UTF-8.
    stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
    print_banner(stream)
    stream.flush()
    assert SUBTITLE in stream.buffer.getvalue().decode("ascii")

def test_logger_prefixes_every_message(capsys):
    log = StepLogger()
    log("Gerando AFND")
    assert capsys.readouterr().out == "[LOGGER] - Gerando AFND\n"
    assert PREFIX == "[LOGGER] - "


def test_logger_can_write_to_another_stream():
    stream = io.StringIO()
    StepLogger(stream)("x")
    assert stream.getvalue() == "[LOGGER] - x\n"


# --- views -------------------------------------------------------------------


def test_symbol_table_view_aligns_columns():
    text = format_symbol_table([SymbolEntry(0, "se", "PR"), SymbolEntry(10, "contador", "id")])
    assert text.splitlines() == [
        "Tabela de símbolos",
        "end | lexema   | categoria",
        "----+----------+----------",
        "0   | se       | PR",
        "10  | contador | id",
    ]


def test_symbol_table_view_of_an_empty_table_still_has_a_header():
    assert format_symbol_table([]).splitlines()[1].startswith("end")


def test_tokens_view_shows_position_and_token():
    tokens = [
        ResolvedToken("se", "PR", "se", 0, 1, 1),
        ResolvedToken("x", "id", "id", 1, 12, 20),
    ]
    assert format_tokens(tokens).splitlines() == [
        "Tokens",
        "1:1    <se, PR>",
        "12:20  <id, 1>",
    ]


def test_verdict_accepted(project):
    assert format_verdict(analyze_source(project, "a + b")).startswith("Entrada ACEITA")


def test_verdict_syntax_error(project):
    text = format_verdict(analyze_source(project, "a + + b"))
    assert text.startswith("Entrada REJEITADA: linha 1, coluna 5")
    assert "token inesperado '+'" in text


def test_verdict_lexical_errors_lists_each_one(project):
    text = format_verdict(analyze_source(project, "a @\n#"))
    assert "2 erro(s) léxico(s)" in text
    assert "linha 1, coluna 3: lexema inválido '@'" in text
    assert "linha 2, coluna 1: lexema inválido '#'" in text


def test_manifest_is_readable_json(tmp_path, project):
    save_project(tmp_path, project)
    data = json.loads((tmp_path / MANIFEST_FILE).read_text(encoding="utf-8"))
    assert data["reservadas"] == ["se"]
    assert data["terminais"] == ["+", "id", "num_int"]
