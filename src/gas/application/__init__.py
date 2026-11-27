"""Casos de uso: projeto e execução do analisador sintático SLR."""

from gas.application.grammar_reader import parse_grammar
from gas.application.use_cases import GenerationResult, generate_parser, run_parser

__all__ = ["GenerationResult", "generate_parser", "parse_grammar", "run_parser"]
