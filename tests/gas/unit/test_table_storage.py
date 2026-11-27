import json
from pathlib import Path

import pytest

from gas.application import generate_parser
from gas.domain import TableFormatError
from gas.infrastructure import load_table, save_table

GRAMMARS = Path(__file__).resolve().parents[3] / "examples" / "gas" / "grammars"


@pytest.mark.parametrize("name", ["expressoes.txt", "ex01.txt"])
def test_table_roundtrip(tmp_path, name):
    table = generate_parser((GRAMMARS / name).read_text(encoding="utf-8")).table
    path = tmp_path / "sub" / "tabela.json"
    save_table(table, path)
    assert load_table(path) == table


def test_saved_table_is_plain_json(tmp_path):
    table = generate_parser("<S> ::= a\n").table
    path = tmp_path / "t.json"
    save_table(table, path)
    assert isinstance(json.loads(path.read_text(encoding="utf-8")), dict)


@pytest.mark.parametrize(
    "content",
    ["não é json", "[]", "{}", '{"versao": 99}', '{"versao": 1, "inicial": "x"}'],
)
def test_load_rejects_invalid_files(tmp_path, content):
    path = tmp_path / "t.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(TableFormatError):
        load_table(path)
