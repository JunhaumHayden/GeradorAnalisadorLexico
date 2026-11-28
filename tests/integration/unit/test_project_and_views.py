import io
import json

import pytest

from integration.adapters import ResolvedToken
from integration.banner import SUBTITLE, TITLE, print_banner, render_banner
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


def test_banner_has_five_rows_that_fit_a_terminal():
    rows = render_banner(TITLE).splitlines()
    assert len(rows) == 5
    assert max(len(r) for r in rows) <= 60


def test_banner_fill_character_is_configurable():
    assert set(render_banner("I", fill="*")) <= {"*", " ", "\n"}


def test_banner_letters_are_distinct():
    glyphs = {render_banner(c) for c in "INE5421"}
    assert len(glyphs) == 7


def test_print_banner_uses_blocks_on_utf8_and_hashes_on_ascii():
    utf8 = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    print_banner(utf8)
    utf8.seek(0)
    assert "█" in utf8.buffer.getvalue().decode("utf-8")
    assert SUBTITLE in utf8.buffer.getvalue().decode("utf-8")

    ascii_stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
    print_banner(ascii_stream)
    ascii_stream.flush()
    text = ascii_stream.buffer.getvalue().decode("ascii")
    assert "#" in text
    assert "█" not in text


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
