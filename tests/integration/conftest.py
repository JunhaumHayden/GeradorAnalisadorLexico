import pytest

from gal.infrastructure import read_text
from integration.use_cases import generate_project, read_reserved_words
from support import EX01_DIR, EX01_GRAMMAR


@pytest.fixture(scope="session")
def ex01_generation():
    """Projeto da linguagem de exemplo (léxico + gramática ex01 + palavras reservadas)."""
    return generate_project(
        read_text(EX01_DIR / "lexico.txt"),
        read_text(EX01_GRAMMAR),
        read_reserved_words(read_text(EX01_DIR / "reservadas.txt")),
    )


@pytest.fixture(scope="session")
def ex01_project(ex01_generation):
    return ex01_generation.project
