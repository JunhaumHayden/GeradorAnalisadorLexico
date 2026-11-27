"""Testes de aceitação do GAS pela linha de comando."""

from pathlib import Path

import pytest

from gas.presentation.cli import main

GRAMMARS = Path(__file__).resolve().parents[3] / "examples" / "gas" / "grammars"
INPUTS = Path(__file__).resolve().parents[3] / "examples" / "gas" / "inputs"


@pytest.fixture
def expr_table(tmp_path, capsys):
    table = tmp_path / "tabela.json"
    assert main(["gerar", str(GRAMMARS / "expressoes.txt"), "-o", str(table)]) == 0
    capsys.readouterr()
    return table


def test_generate_prints_a_summary(tmp_path, capsys):
    code = main(["gerar", str(GRAMMARS / "expressoes.txt"), "-o", str(tmp_path / "t.json")])
    out = capsys.readouterr().out
    assert code == 0
    assert "6 produção(ões), 3 não terminal(is), 5 terminal(is)" in out
    assert "12 estado(s)" in out


def test_generate_warns_about_resolved_conflicts_on_stderr(tmp_path, capsys):
    code = main(["gerar", str(GRAMMARS / "ex01.txt"), "-o", str(tmp_path / "t.json")])
    captured = capsys.readouterr()
    assert code == 0
    assert "1 conflito(s) shift/reduce" in captured.err
    assert "senao" in captured.err


def test_strict_mode_fails_on_conflicts(tmp_path, capsys):
    code = main(["gerar", str(GRAMMARS / "ex01.txt"), "-o", str(tmp_path / "t.json"), "--estrito"])
    assert code == 1
    assert "não é SLR(1)" in capsys.readouterr().err


def test_generate_exports_the_artifacts(tmp_path, capsys):
    export = tmp_path / "saida"
    main(
        [
            "gerar",
            str(GRAMMARS / "expressoes.txt"),
            "-o",
            str(tmp_path / "t.json"),
            "--exportar",
            str(export),
        ]
    )
    assert sorted(p.name for p in export.iterdir()) == [
        "colecao_canonica.txt",
        "first_follow.txt",
        "gramatica.txt",
        "tabela_slr.txt",
    ]


def test_analyze_accepted_input(expr_table, capsys):
    assert main(["analisar", str(expr_table), str(INPUTS / "expr_ok.txt")]) == 0
    out = capsys.readouterr().out
    assert "aceitar" in out
    assert "Entrada ACEITA" in out


def test_analyze_rejected_input_returns_2(expr_table, capsys):
    assert main(["analisar", str(expr_table), str(INPUTS / "expr_erro.txt")]) == 2
    assert "Entrada REJEITADA: linha 1, coluna 8" in capsys.readouterr().out


def test_analyze_without_stack(expr_table, capsys):
    main(["analisar", str(expr_table), str(INPUTS / "expr_ok.txt"), "--sem-pilha"])
    assert capsys.readouterr().out.strip() == "Entrada ACEITA: sintaticamente correta."


@pytest.mark.parametrize(
    ("view", "fragment"),
    [
        (["gramatica"], "1: <E> ::= <E> + <T>"),
        (["first-follow"], "FIRST(<E>)  = { (, id }"),
        (["colecao", "--nucleo"], "I0 (núcleo)"),
    ],
)
def test_show_grammar_views(view, fragment, capsys):
    assert main(["mostrar", view[0], str(GRAMMARS / "expressoes.txt"), *view[1:]]) == 0
    assert fragment in capsys.readouterr().out


def test_show_table_in_both_layouts(expr_table, capsys):
    assert main(["mostrar", "tabela", str(expr_table)]) == 0
    assert "ACTION" in capsys.readouterr().out
    assert main(["mostrar", "tabela", str(expr_table), "--lista"]) == 0
    assert "estado 0" in capsys.readouterr().out


def test_invalid_grammar_returns_error_code(tmp_path, capsys):
    bad = tmp_path / "ruim.txt"
    bad.write_text("<S> ::= <A>\n", encoding="utf-8")
    assert main(["gerar", str(bad), "-o", str(tmp_path / "t.json")]) == 1
    err = capsys.readouterr().err
    assert "linha 1" in err
    assert "nunca definido" in err


def test_missing_file_returns_error_code(tmp_path, capsys):
    assert main(["gerar", str(tmp_path / "nao_existe.txt"), "-o", str(tmp_path / "t.json")]) == 1
    assert "gas: erro:" in capsys.readouterr().err


def test_corrupt_table_returns_error_code(tmp_path, capsys):
    table = tmp_path / "t.json"
    table.write_text("lixo", encoding="utf-8")
    source = tmp_path / "f.txt"
    source.write_text("id", encoding="utf-8")
    assert main(["analisar", str(table), str(source)]) == 1
    assert "gas: erro:" in capsys.readouterr().err


def test_missing_subcommand_is_a_usage_error():
    with pytest.raises(SystemExit) as info:
        main([])
    assert info.value.code == 2
