"""Driver do analisador LR (Aho, algoritmo 4.44 / figura 4.36)."""

from __future__ import annotations

from collections.abc import Sequence

from gas.domain import (
    END,
    Accept,
    GasError,
    ParseResult,
    ParseStep,
    ParseTable,
    Reduce,
    Shift,
    SyntaxErrorInfo,
    Terminal,
    TokenLike,
)

_BASE_STEP_LIMIT = 10_000
_STEPS_PER_TOKEN = 1_000


def parse(table: ParseTable, tokens: Sequence[TokenLike]) -> ParseResult:
    """Analisa `tokens` com a tabela e devolve a pilha de execução passo a passo.

    Cada token é identificado por `token.pattern` (o terminal da gramática).
    A análise para no primeiro erro sintático, sem recuperação.
    """
    states = [table.start]
    symbols: list[str] = []
    steps: list[ParseStep] = []
    position = 0
    limit = _BASE_STEP_LIMIT + _STEPS_PER_TOKEN * (len(tokens) + 1)

    def snapshot() -> tuple[str, ...]:
        stack = [str(states[0])]
        for symbol, state in zip(symbols, states[1:], strict=True):
            stack.extend((symbol, str(state)))
        return tuple(stack)

    while True:
        if len(steps) > limit:
            raise GasError("a análise não terminou (a gramática é cíclica?)")

        at_end = position >= len(tokens)
        name = END.name if at_end else tokens[position].pattern
        action = table.action.get(states[-1], {}).get(END if at_end else Terminal(name))

        match action:
            case None:
                steps.append(ParseStep(snapshot(), name, "erro"))
                return ParseResult(
                    False, tuple(steps), _syntax_error(table, states[-1], tokens, position)
                )
            case Shift(target):
                steps.append(ParseStep(snapshot(), name, f"empilhar {target}"))
                symbols.append(name)
                states.append(target)
                position += 1
            case Reduce(index):
                production = table.productions[index]
                steps.append(ParseStep(snapshot(), name, f"reduzir {production}"))
                if production.body:
                    del states[-len(production.body) :]
                    del symbols[-len(production.body) :]
                target = table.goto.get(states[-1], {}).get(production.head)
                if target is None:
                    raise GasError(
                        f"tabela inconsistente: sem GOTO[{states[-1]}, {production.head}]"
                    )
                symbols.append(production.head.name)
                states.append(target)
            case Accept():
                steps.append(ParseStep(snapshot(), name, "aceitar"))
                return ParseResult(True, tuple(steps))


def _syntax_error(
    table: ParseTable, state: int, tokens: Sequence[TokenLike], position: int
) -> SyntaxErrorInfo:
    expected = tuple(sorted(t.name for t in table.action.get(state, {})))
    if position >= len(tokens):
        return SyntaxErrorInfo(None, END.name, None, None, expected)
    token = tokens[position]
    return SyntaxErrorInfo(token.lexeme, token.pattern, token.line, token.column, expected)
