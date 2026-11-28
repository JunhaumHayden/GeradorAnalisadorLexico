"""Interface de linha de comando do GAS.

    gas gerar GRAMATICA -o TABELA [--estrito] [--exportar DIR] [--mostrar]
    gas analisar TABELA ENTRADA [--sem-pilha]
    gas mostrar gramatica|first-follow|colecao GRAMATICA [--nucleo]
    gas mostrar tabela TABELA [--lista]

ENTRADA é um arquivo texto com os terminais separados por espaço ou quebra de
linha (ex.: `id + id * id`). Para analisar a saída do GAL, use o comando
`analyzer` (pacote integration), que une os dois analisadores.

Códigos de saída: 0 sucesso; 1 erro de uso, arquivo ou gramática; 2 entrada rejeitada.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from gas.application import GenerationResult, generate_parser, run_parser
from gas.domain import GasError
from gas.infrastructure import load_table, read_text, save_table, write_text
from gas.presentation.table_view import (
    format_collection,
    format_conflicts,
    format_first_follow,
    format_grammar,
    format_parse_table,
    format_trace,
)


@dataclass(frozen=True)
class WordToken:
    """Token de teste: a palavra é, ao mesmo tempo, o terminal e o lexema."""

    pattern: str
    lexeme: str
    line: int
    column: int


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gas", description="GAS — Gerador de Analisadores Sintáticos (SLR)"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    generate = commands.add_parser("gerar", help="projeta o analisador a partir da gramática")
    generate.add_argument("gramatica", type=Path, help="arquivo da gramática (BNF)")
    generate.add_argument("-o", "--saida", type=Path, required=True, help="tabela SLR (JSON)")
    generate.add_argument(
        "--estrito", action="store_true", help="qualquer conflito (inclusive shift/reduce) é erro"
    )
    generate.add_argument("--exportar", type=Path, metavar="DIR", help="grava os artefatos em DIR")
    generate.add_argument("--mostrar", action="store_true", help="imprime a tabela SLR")
    generate.set_defaults(handler=_cmd_generate)

    analyze = commands.add_parser(
        "analisar", help="executa o analisador sobre uma lista de terminais"
    )
    analyze.add_argument("tabela", type=Path, help="tabela SLR gerada por 'gerar'")
    analyze.add_argument("entrada", type=Path, help="terminais separados por espaço")
    analyze.add_argument("--sem-pilha", action="store_true", help="só o veredito, sem a pilha")
    analyze.set_defaults(handler=_cmd_analyze)

    show = commands.add_parser("mostrar", help="visualiza gramática, conjuntos e tabelas")
    targets = show.add_subparsers(dest="alvo", required=True)
    for name, helptext in [
        ("gramatica", "produções numeradas"),
        ("first-follow", "conjuntos FIRST e FOLLOW"),
        ("colecao", "coleção canônica de itens LR(0)"),
    ]:
        sub = targets.add_parser(name, help=helptext)
        sub.add_argument("gramatica", type=Path)
        if name == "colecao":
            sub.add_argument("--nucleo", action="store_true", help="só os itens do núcleo")
        sub.set_defaults(handler=_cmd_show_grammar_view, alvo=name)

    show_table = targets.add_parser("tabela", help="tabela SLR (ACTION/GOTO)")
    show_table.add_argument("tabela", type=Path)
    show_table.add_argument("--lista", action="store_true", help="uma linha por estado")
    show_table.set_defaults(handler=_cmd_show_table)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except (GasError, OSError) as error:
        print(f"gas: erro: {error}", file=sys.stderr)
        return 1


# --- comandos ----------------------------------------------------------------


def _generate(path: Path, *, strict: bool = False) -> GenerationResult:
    return generate_parser(read_text(path), strict=strict)


def _cmd_generate(args: argparse.Namespace) -> int:
    result = _generate(args.gramatica, strict=args.estrito)
    save_table(result.table, args.saida)

    grammar = result.grammar
    print(
        f"{len(grammar.productions)} produção(ões), {len(grammar.nonterminals)} não terminal(is), "
        f"{len(grammar.terminals)} terminal(is)"
    )
    print(f"Coleção canônica: {len(result.automaton.states)} estado(s)")
    print(f"Tabela SLR -> {args.saida}")
    if result.conflicts:
        print(
            f"gas: aviso: {len(result.conflicts)} conflito(s) shift/reduce "
            "resolvido(s) a favor do shift:",
            file=sys.stderr,
        )
        print(format_conflicts(result.conflicts, result.table.productions), end="", file=sys.stderr)

    if args.exportar:
        _export(result, args.exportar)
        print(f"Artefatos exportados em {args.exportar}/")
    if args.mostrar:
        print()
        print(format_parse_table(result.table), end="")
    return 0


def _export(result: GenerationResult, directory: Path) -> None:
    write_text(directory / "gramatica.txt", format_grammar(result.grammar))
    write_text(
        directory / "first_follow.txt",
        format_first_follow(result.grammar, result.first, result.nullable, result.follow),
    )
    write_text(
        directory / "colecao_canonica.txt", format_collection(result.augmented, result.automaton)
    )
    write_text(directory / "tabela_slr.txt", format_parse_table(result.table))


def _tokens_from_text(text: str) -> list[WordToken]:
    tokens = []
    for number, line in enumerate(text.splitlines(), start=1):
        for found in re.finditer(r"\S+", line):
            tokens.append(WordToken(found.group(), found.group(), number, found.start() + 1))
    return tokens


def _cmd_analyze(args: argparse.Namespace) -> int:
    table = load_table(args.tabela)
    result = run_parser(table, _tokens_from_text(read_text(args.entrada)))

    if not args.sem_pilha:
        print(format_trace(result.steps))
    if result.accepted:
        print("Entrada ACEITA: sintaticamente correta.")
        return 0
    print(f"Entrada REJEITADA: {result.error}")
    return 2


def _cmd_show_grammar_view(args: argparse.Namespace) -> int:
    result = _generate(args.gramatica)
    match args.alvo:
        case "gramatica":
            print(format_grammar(result.grammar), end="")
        case "first-follow":
            text = format_first_follow(result.grammar, result.first, result.nullable, result.follow)
            print(text, end="")
        case "colecao":
            print(
                format_collection(result.augmented, result.automaton, kernel_only=args.nucleo),
                end="",
            )
    return 0


def _cmd_show_table(args: argparse.Namespace) -> int:
    print(format_parse_table(load_table(args.tabela), as_list=args.lista), end="")
    return 0
