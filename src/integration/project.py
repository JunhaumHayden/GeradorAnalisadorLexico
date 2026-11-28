"""Projeto: tudo o que a fase de gerar produz e a fase de executar consome.

Um projeto é um diretório com:

    lexica.json     tabela de análise léxica (GAL)
    sintatica.json  tabela SLR (GAS)
    projeto.json    palavras reservadas e terminais da gramática
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from gal.domain import Dfa
from gal.infrastructure import load_table as load_lexical_table
from gal.infrastructure import save_table as save_lexical_table
from gas.domain import ParseTable
from gas.infrastructure import load_table as load_parse_table
from gas.infrastructure import save_table as save_parse_table
from integration.errors import ProjectFormatError

LEXICAL_FILE = "lexica.json"
SYNTACTIC_FILE = "sintatica.json"
MANIFEST_FILE = "projeto.json"
_VERSION = 1


@dataclass(frozen=True)
class Project:
    lexical_table: Dfa
    parse_table: ParseTable
    reserved_words: tuple[str, ...]
    terminals: tuple[str, ...]  # terminais da gramática, sem o `$`


def save_project(directory: str | Path, project: Project) -> None:
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    save_lexical_table(project.lexical_table, target / LEXICAL_FILE)
    save_parse_table(project.parse_table, target / SYNTACTIC_FILE)
    manifest = {
        "versao": _VERSION,
        "reservadas": list(project.reserved_words),
        "terminais": list(project.terminals),
    }
    text = json.dumps(manifest, ensure_ascii=False, indent=1) + "\n"
    (target / MANIFEST_FILE).write_text(text, encoding="utf-8")


def load_project(directory: str | Path) -> Project:
    source = Path(directory)
    manifest_path = source / MANIFEST_FILE
    if not manifest_path.is_file():
        raise ProjectFormatError(
            f"'{source}' não é um diretório de projeto (falta {MANIFEST_FILE}); "
            "gere-o antes com 'analyzer gerar'"
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("versao") != _VERSION:
            raise ProjectFormatError(f"versão de projeto não suportada: {manifest.get('versao')!r}")
        reserved = tuple(str(word) for word in manifest["reservadas"])
        terminals = tuple(str(name) for name in manifest["terminais"])
    except (json.JSONDecodeError, KeyError, TypeError, AttributeError) as error:
        raise ProjectFormatError(
            f"arquivo de projeto inválido: {manifest_path} ({error})"
        ) from error

    return Project(
        lexical_table=load_lexical_table(source / LEXICAL_FILE),
        parse_table=load_parse_table(source / SYNTACTIC_FILE),
        reserved_words=reserved,
        terminals=terminals,
    )
