"""Conceitos fundamentais do GAS: gramática, itens LR, tabela SLR e resultado da análise."""

from gas.domain.errors import ConflictError, GasError, GrammarSyntaxError, TableFormatError
from gas.domain.grammar import (
    END,
    EPSILON,
    Grammar,
    NonTerminal,
    Production,
    Symbol,
    Terminal,
)
from gas.domain.lr import (
    Accept,
    Action,
    Conflict,
    Item,
    Lr0Automaton,
    ParseTable,
    Reduce,
    Shift,
    describe_action,
)
from gas.domain.parsing import ParseResult, ParseStep, SyntaxErrorInfo, TokenLike

__all__ = [
    "END",
    "EPSILON",
    "Accept",
    "Action",
    "Conflict",
    "ConflictError",
    "GasError",
    "Grammar",
    "GrammarSyntaxError",
    "Item",
    "Lr0Automaton",
    "NonTerminal",
    "ParseResult",
    "ParseStep",
    "ParseTable",
    "Production",
    "Reduce",
    "Shift",
    "Symbol",
    "SyntaxErrorInfo",
    "TableFormatError",
    "Terminal",
    "TokenLike",
    "describe_action",
]
