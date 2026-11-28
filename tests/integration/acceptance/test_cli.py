"""Aceitação da CLI `analyzer`: letreiro, logs só em `gerar` e saída com TS + veredito."""

import pytest

from integration.banner import BANNER, SUBTITLE
from integration.cli import main
from integration.logger import PREFIX
from support import EX01_DIR, EX01_GRAMMAR


def generate(project_dir, *extra, banner=False):
    argv = [] if banner else ["--sem-letreiro"]
    argv += [
        "gerar",
        "--lexico",
        str(EX01_DIR / "lexico.txt"),
        "--gramatica",
        str(EX01_GRAMMAR),
        "--reservadas",
        str(EX01_DIR / "reservadas.txt"),
        "-o",
        str(project_dir),
        *extra,
    ]
    return main(argv)


@pytest.fixture(scope="module")
def project_dir(tmp_path_factory):
    path = tmp_path_factory.mktemp("projeto")
    assert generate(path) == 0
    return path


def lines(text):
    return [line for line in text.splitlines() if line.strip()]


# --- letreiro ----------------------------------------------------------------


def test_banner_comes_first_then_the_logs(tmp_path, capsys):
    assert generate(tmp_path / "p", banner=True) == 0
    out = capsys.readouterr().out
    art = BANNER.strip("\n")
    assert art in out
    assert SUBTITLE in out
    assert out.index(art) < out.index(SUBTITLE) < out.index(PREFIX)


@pytest.mark.parametrize(
    "command",
    [
        ["mostrar", "simbolos", "{p}"],
        ["mostrar", "lexica", "{p}"],
        ["analisar", "{p}", "{ok}"],
    ],
)
def test_banner_is_printed_by_every_command(project_dir, capsys, command):
    argv = [a.format(p=project_dir, ok=EX01_DIR / "fonte_ok.txt") for a in command]
    main(argv)
    assert SUBTITLE in capsys.readouterr().out


def test_banner_can_be_suppressed(project_dir, capsys):
    main(["--sem-letreiro", "mostrar", "simbolos", str(project_dir)])
    assert SUBTITLE not in capsys.readouterr().out


# --- gerar: logs -------------------------------------------------------------


def test_generate_logs_each_step_in_order(tmp_path, capsys):
    assert generate(tmp_path / "p") == 0
    out = capsys.readouterr().out
    steps = [
        "Lendo os arquivos de entrada",
        "Iniciando gerador léxico",
        "Lendo as definições regulares",
        "Minimizando os AFDs",
        "Gerando o AFND",
        "Determinizando o AFND",
        "Tokens gerados: id, num_real, num_int, literal",
        "Carregando 30 palavra(s) reservada(s)",
        "Iniciando gerador sintático",
        "Calculando FIRST",
        "Calculando FOLLOW",
        "Construindo a tabela SLR",
        "Verificando a compatibilidade",
        "Gravando o projeto em",
        "Projeto gerado com sucesso",
    ]
    positions = [out.index(step) for step in steps]
    assert positions == sorted(positions)


def test_every_line_printed_by_generate_is_a_log_line(tmp_path, capsys):
    generate(tmp_path / "p")
    assert all(line.startswith(PREFIX) for line in lines(capsys.readouterr().out))


def test_generate_warns_about_the_dangling_else(tmp_path, capsys):
    generate(tmp_path / "p")
    out = capsys.readouterr().out
    assert f"{PREFIX}AVISO: estado" in out
    assert "senao" in out


def test_generate_warns_when_reserved_words_are_not_declared(tmp_path, capsys):
    code = main(
        [
            "--sem-letreiro",
            "gerar",
            "--lexico",
            str(EX01_DIR / "lexico.txt"),
            "--gramatica",
            str(EX01_GRAMMAR),
            "-o",
            str(tmp_path / "p"),
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "AVISO: o terminal 'inicio' da gramática não é produzido" in out


def test_generate_writes_the_project(tmp_path):
    generate(tmp_path / "p")
    assert sorted(p.name for p in (tmp_path / "p").iterdir()) == [
        "lexica.json",
        "projeto.json",
        "sintatica.json",
    ]


def test_strict_generation_fails_on_the_conflict(tmp_path, capsys):
    assert generate(tmp_path / "p", "--estrito") == 1
    assert "não é SLR(1)" in capsys.readouterr().err


# --- analisar: saída ---------------------------------------------------------


def test_analyze_prints_symbol_table_and_acceptance(project_dir, capsys):
    code = main(["--sem-letreiro", "analisar", str(project_dir), str(EX01_DIR / "fonte_ok.txt")])
    out = capsys.readouterr().out
    assert code == 0
    assert out.startswith("Tabela de símbolos")
    assert "0   | const      | PR" in out
    assert "| soma       | id" in out
    assert lines(out)[-1] == "Entrada ACEITA: léxica e sintaticamente correta."


def test_analyze_never_prints_log_lines(project_dir, capsys):
    main(["--sem-letreiro", "analisar", str(project_dir), str(EX01_DIR / "fonte_ok.txt")])
    assert PREFIX not in capsys.readouterr().out


def test_analyze_syntax_error(project_dir, capsys):
    code = main(
        ["--sem-letreiro", "analisar", str(project_dir), str(EX01_DIR / "fonte_erro_sintatico.txt")]
    )
    out = capsys.readouterr().out
    assert code == 2
    assert "Tabela de símbolos" in out
    assert "Entrada REJEITADA: linha 5, coluna 16: token inesperado 'escreva'" in out


def test_analyze_lexical_error(project_dir, capsys):
    code = main(
        ["--sem-letreiro", "analisar", str(project_dir), str(EX01_DIR / "fonte_erro_lexico.txt")]
    )
    out = capsys.readouterr().out
    assert code == 2
    assert "Entrada REJEITADA: 1 erro(s) léxico(s):" in out
    assert "linha 4, coluna 10: lexema inválido '@'" in out


def test_analyze_with_tokens_and_stack(project_dir, capsys):
    main(
        [
            "--sem-letreiro",
            "analisar",
            str(project_dir),
            str(EX01_DIR / "fonte_ok.txt"),
            "--tokens",
            "--pilha",
        ]
    )
    out = capsys.readouterr().out
    assert out.index("Tokens") < out.index("empilhar") < out.index("Tabela de símbolos")
    assert "<const, PR>" in out
    assert "aceitar" in out


def test_stack_flag_explains_why_there_is_no_stack_on_lexical_errors(project_dir, capsys):
    main(
        [
            "--sem-letreiro",
            "analisar",
            str(project_dir),
            str(EX01_DIR / "fonte_erro_lexico.txt"),
            "--pilha",
        ]
    )
    assert "pilha indisponível" in capsys.readouterr().out


# --- mostrar: terminal limpo ---------------------------------------------------


@pytest.mark.parametrize(
    ("command", "fragment"),
    [
        (["simbolos", "{p}"], "14  | inicio"),
        (["lexica", "{p}"], "Tabela de análise léxica"),
        (["sintatica", "{p}"], "ACTION"),
        (["tokens", "{p}", "{err}"], "<@, erro!>"),
    ],
)
def test_show_commands_print_no_logs(project_dir, capsys, command, fragment):
    argv = [a.format(p=project_dir, err=EX01_DIR / "fonte_erro_lexico.txt") for a in command]
    assert main(["--sem-letreiro", "mostrar", *argv]) == 0
    out = capsys.readouterr().out
    assert PREFIX not in out
    assert fragment in out


def test_show_symbols_lists_only_the_reserved_words(project_dir, capsys):
    main(["--sem-letreiro", "mostrar", "simbolos", str(project_dir)])
    rows = lines(capsys.readouterr().out)[3:]
    assert len(rows) == 30
    assert all(row.rstrip().endswith("PR") for row in rows)


# --- erros ---------------------------------------------------------------------


def test_missing_input_file(tmp_path, capsys):
    code = main(
        [
            "--sem-letreiro",
            "gerar",
            "--lexico",
            str(tmp_path / "nao_existe.txt"),
            "--gramatica",
            str(EX01_GRAMMAR),
            "-o",
            str(tmp_path / "p"),
        ]
    )
    assert code == 1
    assert "analyzer: erro:" in capsys.readouterr().err


def test_invalid_lexical_definition(tmp_path, capsys):
    bad = tmp_path / "ruim.txt"
    bad.write_text("id: [a-z\n", encoding="utf-8")
    code = main(
        [
            "--sem-letreiro",
            "gerar",
            "--lexico",
            str(bad),
            "--gramatica",
            str(EX01_GRAMMAR),
            "-o",
            str(tmp_path / "p"),
        ]
    )
    assert code == 1
    assert "linha 1" in capsys.readouterr().err


def test_analyze_with_a_directory_that_is_not_a_project(tmp_path, capsys):
    source = tmp_path / "f.txt"
    source.write_text("inicio fim.", encoding="utf-8")
    assert main(["--sem-letreiro", "analisar", str(tmp_path), str(source)]) == 1
    assert "não é um diretório de projeto" in capsys.readouterr().err


def test_missing_subcommand_is_a_usage_error():
    with pytest.raises(SystemExit) as info:
        main([])
    assert info.value.code == 2
