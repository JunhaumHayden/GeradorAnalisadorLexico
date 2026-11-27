"""Casos de uso do GAS: projetar um analisador SLR e executá-lo."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from gas.algorithms import (
    augment,
    build_slr_table,
    canonical_collection,
    compute_first,
    compute_follow,
    parse,
)
from gas.application.grammar_reader import parse_grammar
from gas.domain import (
    Conflict,
    ConflictError,
    Grammar,
    Lr0Automaton,
    NonTerminal,
    ParseResult,
    ParseTable,
    Symbol,
    Terminal,
    TokenLike,
)


@dataclass(frozen=True)
class GenerationResult:
    """Todos os artefatos produzidos ao projetar um analisador sintático SLR."""

    grammar: Grammar
    augmented: Grammar
    first: dict[Symbol, frozenset[Terminal]]
    nullable: frozenset[NonTerminal]
    follow: dict[NonTerminal, frozenset[Terminal]]
    automaton: Lr0Automaton
    table: ParseTable

    @property
    def conflicts(self) -> tuple[Conflict, ...]:
        """Conflitos aceitos pela política (shift/reduce resolvidos a favor do shift)."""
        return self.table.conflicts


def generate_parser(
    grammar_text: str,
    *,
    strict: bool = False,
    progress: Callable[[str], None] | None = None,
) -> GenerationResult:
    """Projeta o analisador SLR a partir do texto da gramática.

    Pipeline: leitura → FIRST → FOLLOW → coleção canônica LR(0) → tabela SLR.

    Conflitos reduce/reduce são sempre erro. Conflitos shift/reduce são erro só
    com `strict=True`; caso contrário ficam resolvidos a favor do shift (como
    nos geradores usuais, p. ex. o "else pendente") e listados em `conflicts`.

    `progress` recebe uma mensagem curta ao iniciar cada etapa.
    """
    notify = progress or (lambda _message: None)

    notify("Lendo a gramática")
    grammar = parse_grammar(grammar_text)
    augmented = augment(grammar)

    notify("Calculando FIRST")
    first, nullable = compute_first(grammar)
    notify("Calculando FOLLOW")
    follow = compute_follow(grammar, first, nullable)
    notify("Construindo a coleção canônica de itens LR(0)")
    automaton = canonical_collection(augmented)
    notify("Construindo a tabela SLR")
    table = build_slr_table(augmented, automaton, follow)

    fatal = [c for c in table.conflicts if strict or c.kind == "reduce/reduce"]
    if fatal:
        lines = "\n".join(f"  - {c.describe(table.productions)}" for c in fatal)
        raise ConflictError(f"a gramática não é SLR(1): {len(fatal)} conflito(s)\n{lines}")

    return GenerationResult(grammar, augmented, first, nullable, follow, automaton, table)


def run_parser(table: ParseTable, tokens: Sequence[TokenLike]) -> ParseResult:
    """Executa o analisador (tabela) sobre a lista de tokens."""
    return parse(table, tokens)
