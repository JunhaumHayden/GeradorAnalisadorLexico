"""Interface de linha de comando da integração GAL + GAS.

    analyzer gerar --lexico DEFINICOES --gramatica GRAMATICA -o PROJETO
                  [--reservadas ARQUIVO] [--estrito]
    analyzer analisar PROJETO FONTE [--tokens] [--pilha]
    analyzer mostrar simbolos|lexica|sintatica PROJETO
    analyzer mostrar tokens PROJETO FONTE

Todo comando começa com o letreiro (`--sem-letreiro` o suprime). Só `gerar`
imprime o registro dos passos (`[LOGGER] - ...`); `analisar` e `mostrar`
imprimem apenas o resultado.

Códigos de saída: 0 sucesso (ou entrada aceita); 1 erro de uso, arquivo ou
definição; 2 entrada rejeitada.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from gal.application import run_analyzer
from gal.domain import GalError
from gal.infrastructure import read_text
from gal.presentation.table_view import format_dfa
from gas.domain import GasError
from gas.presentation.table_view import format_parse_table, format_trace
from integration.adapters import TokenResolver
from integration.banner import print_banner
from integration.errors import IntegrationError
from integration.logger import StepLogger
from integration.project import load_project, save_project
from integration.symbol_table import SymbolTable
from integration.use_cases import analyze_source, generate_project, read_reserved_words
from integration.views import format_symbol_table, format_tokens, format_verdict


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="analyzer", description="analyzer — GAL (léxico) + GAS (sintático SLR)"
    )
    parser.add_argument("--sem-letreiro", action="store_true", help="não imprime o letreiro")
    commands = parser.add_subparsers(dest="command", required=True)

    generate = commands.add_parser("gerar", help="gera os analisadores léxico e sintático")
    generate.add_argument("--lexico", type=Path, required=True, help="definições regulares (GAL)")
    generate.add_argument("--gramatica", type=Path, required=True, help="gramática (GAS)")
    generate.add_argument(
        "--reservadas", type=Path, help="palavras reservadas (tabela de símbolos)"
    )
    generate.add_argument("-o", "--saida", type=Path, required=True, help="diretório do projeto")
    generate.add_argument(
        "--estrito", action="store_true", help="qualquer conflito (inclusive shift/reduce) é erro"
    )
    generate.set_defaults(handler=_cmd_generate)

    analyze = commands.add_parser("analisar", help="analisa um texto fonte com um projeto")
    analyze.add_argument("projeto", type=Path, help="diretório gerado por 'gerar'")
    analyze.add_argument("fonte", type=Path, help="arquivo com o texto fonte")
    analyze.add_argument("--tokens", action="store_true", help="mostra também a lista de tokens")
    analyze.add_argument("--pilha", action="store_true", help="mostra também a pilha de execução")
    analyze.set_defaults(handler=_cmd_analyze)

    show = commands.add_parser("mostrar", help="visualiza o projeto (sem registro de passos)")
    targets = show.add_subparsers(dest="alvo", required=True)
    for name, helptext in [
        ("simbolos", "tabela de símbolos inicial (palavras reservadas)"),
        ("lexica", "tabela de análise léxica"),
        ("sintatica", "tabela SLR (ACTION/GOTO)"),
    ]:
        sub = targets.add_parser(name, help=helptext)
        sub.add_argument("projeto", type=Path)
        sub.set_defaults(handler=_cmd_show_project, alvo=name)
    show_tokens = targets.add_parser("tokens", help="tokens de um texto fonte, com a TS")
    show_tokens.add_argument("projeto", type=Path)
    show_tokens.add_argument("fonte", type=Path)
    show_tokens.set_defaults(handler=_cmd_show_tokens)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.sem_letreiro:
        print_banner()
    try:
        return args.handler(args)
    except (IntegrationError, GalError, GasError, OSError) as error:
        print(f"analyzer: erro: {error}", file=sys.stderr)
        return 1


# --- comandos ----------------------------------------------------------------


def _cmd_generate(args: argparse.Namespace) -> int:
    log = StepLogger()

    log("Lendo os arquivos de entrada")
    lexical_text = read_text(args.lexico)
    grammar_text = read_text(args.gramatica)
    reserved = read_reserved_words(read_text(args.reservadas)) if args.reservadas else ()

    generation = generate_project(
        lexical_text, grammar_text, reserved, strict=args.estrito, log=log
    )

    log(f"Gravando o projeto em {args.saida}")
    save_project(args.saida, generation.project)
    log("Projeto gerado com sucesso")
    return 0


def _cmd_analyze(args: argparse.Namespace) -> int:
    project = load_project(args.projeto)
    execution = analyze_source(project, read_text(args.fonte))

    if args.tokens:
        print(format_tokens(execution.tokens))
    if args.pilha:
        if execution.parse is None:
            print("(pilha indisponível: a análise sintática não rodou por erro léxico)\n")
        else:
            print(format_trace(execution.parse.steps))
            print()
    print(format_symbol_table(execution.symbols))
    print(format_verdict(execution))
    return 0 if execution.accepted else 2


def _cmd_show_project(args: argparse.Namespace) -> int:
    project = load_project(args.projeto)
    match args.alvo:
        case "simbolos":
            print(format_symbol_table(SymbolTable(project.reserved_words).entries), end="")
        case "lexica":
            print(format_dfa(project.lexical_table, "Tabela de análise léxica"), end="")
        case "sintatica":
            print(format_parse_table(project.parse_table), end="")
    return 0


def _cmd_show_tokens(args: argparse.Namespace) -> int:
    project = load_project(args.projeto)
    symbols = SymbolTable(project.reserved_words)
    resolver = TokenResolver(project.terminals, symbols)
    source = read_text(args.fonte)
    tokens = [resolver.resolve(t) for t in run_analyzer(project.lexical_table, source)]
    print(format_tokens(tokens))
    print(format_symbol_table(symbols.entries), end="")
    return 0
