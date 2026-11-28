"""Casos de uso da integração: gerar o projeto (léxico + sintático) e executá-lo."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

import gal.application
import gas.application
from gal.application import run_analyzer
from gas.application import run_parser
from gas.domain import ParseResult
from integration.adapters import (
    ResolvedToken,
    TokenResolver,
    find_unproducible_terminals,
    to_parser_tokens,
)
from integration.project import Project
from integration.symbol_table import SymbolEntry, SymbolTable


def read_reserved_words(text: str) -> tuple[str, ...]:
    """Lê a lista de palavras reservadas: uma ou mais por linha; `#` começa comentário."""
    words: list[str] = []
    for line in text.splitlines():
        words.extend(line.split("#", 1)[0].split())
    return tuple(dict.fromkeys(words))


@dataclass(frozen=True)
class ProjectGeneration:
    project: Project
    lexical: gal.application.GenerationResult
    syntactic: gas.application.GenerationResult
    warnings: tuple[str, ...]


def generate_project(
    lexical_text: str,
    grammar_text: str,
    reserved_words: Iterable[str] = (),
    *,
    strict: bool = False,
    log: Callable[[str], None] | None = None,
) -> ProjectGeneration:
    """Gera o analisador léxico, a tabela de símbolos inicial e o analisador sintático.

    `log` recebe uma mensagem curta a cada passo. Problemas que não impedem a
    geração (conflitos shift/reduce, terminais que o léxico não produz) viram
    `warnings`, que também passam por `log`.
    """
    say = log or (lambda _message: None)
    warnings: list[str] = []

    def warn(message: str) -> None:
        warnings.append(message)
        say(f"AVISO: {message}")

    say("Iniciando gerador léxico")
    lexical = gal.application.generate_analyzer(lexical_text, progress=say)
    say(f"Tokens gerados: {', '.join(lexical.token_names)}")

    reserved = tuple(dict.fromkeys(reserved_words))
    say(f"Carregando {len(reserved)} palavra(s) reservada(s) na tabela de símbolos")

    say("Iniciando gerador sintático")
    syntactic = gas.application.generate_parser(grammar_text, strict=strict, progress=say)
    for conflict in syntactic.conflicts:
        warn(conflict.describe(syntactic.table.productions))

    say("Verificando a compatibilidade entre o léxico e a gramática")
    terminals = tuple(t.name for t in syntactic.grammar.terminals)
    for terminal in find_unproducible_terminals(
        terminals, lexical.table, reserved, lexical.token_names
    ):
        warn(f"o terminal '{terminal}' da gramática não é produzido pelo analisador léxico")

    say("Geração concluída")
    project = Project(lexical.table, syntactic.table, reserved, terminals)
    return ProjectGeneration(project, lexical, syntactic, tuple(warnings))


@dataclass(frozen=True)
class Execution:
    """Resultado de analisar um texto fonte com um projeto."""

    tokens: tuple[ResolvedToken, ...]
    symbols: tuple[SymbolEntry, ...]
    parse: ParseResult | None  # None: a análise sintática não rodou (erro léxico)

    @property
    def lexical_errors(self) -> tuple[ResolvedToken, ...]:
        return tuple(token for token in self.tokens if token.is_error)

    @property
    def accepted(self) -> bool:
        return self.parse is not None and self.parse.accepted


def analyze_source(project: Project, source_text: str) -> Execution:
    """Léxico -> tabela de símbolos -> sintático, sobre `source_text`.

    Com erro léxico a análise sintática não é executada: o texto já está
    rejeitado e um segundo erro, em cascata, só atrapalharia o diagnóstico.
    """
    symbols = SymbolTable(project.reserved_words)
    resolver = TokenResolver(project.terminals, symbols)
    tokens = tuple(
        resolver.resolve(token) for token in run_analyzer(project.lexical_table, source_text)
    )
    if any(token.is_error for token in tokens):
        return Execution(tokens, symbols.entries, None)
    parse = run_parser(project.parse_table, to_parser_tokens(tokens))
    return Execution(tokens, symbols.entries, parse)
