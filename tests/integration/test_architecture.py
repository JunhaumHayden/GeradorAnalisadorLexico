"""Regras de arquitetura: pacotes independentes e camadas com dependência em um só sentido."""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src"

# camada -> camadas do mesmo pacote que ela pode importar
LAYER_RULES = {
    "domain": set(),
    "algorithms": {"domain"},
    "application": {"domain", "algorithms"},
    "infrastructure": {"domain"},
    "presentation": {"domain", "algorithms", "application", "infrastructure"},
}


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
    return found


def python_files(package: str):
    return sorted((SRC / package).rglob("*.py"))


def top_level(module: str) -> str:
    return module.split(".")[0]


@pytest.mark.parametrize(("package", "forbidden"), [("gal", "gas"), ("gas", "gal")])
def test_gal_and_gas_never_import_each_other(package, forbidden):
    offenders = [
        f"{path.relative_to(SRC)} importa {module}"
        for path in python_files(package)
        for module in imported_modules(path)
        if top_level(module) in {forbidden, "integration"}
    ]
    assert offenders == []


@pytest.mark.parametrize("package", ["gal", "gas"])
def test_layers_only_depend_downwards(package):
    offenders = []
    for path in python_files(package):
        layer = path.relative_to(SRC / package).parts[0]
        if layer not in LAYER_RULES:  # __init__.py, __main__.py na raiz do pacote
            continue
        for module in imported_modules(path):
            parts = module.split(".")
            target = parts[1] if parts[0] == package and len(parts) > 1 else None
            if target in LAYER_RULES and target != layer and target not in LAYER_RULES[layer]:
                offenders.append(f"{path.relative_to(SRC)}: {layer} -> {target}")
    assert offenders == []


def test_integration_is_where_gal_and_gas_meet():
    imported = {
        top_level(module)
        for path in python_files("integration")
        for module in imported_modules(path)
    }
    assert {"gal", "gas"} <= imported


def test_source_trees_exist():
    assert all(python_files(name) for name in ("gal", "gas", "integration"))
