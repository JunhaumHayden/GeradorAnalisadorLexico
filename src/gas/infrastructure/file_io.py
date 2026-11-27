"""Leitura e escrita de arquivos texto."""

from __future__ import annotations

from pathlib import Path


def read_text(path: str | Path) -> str:
    # utf-8-sig descarta o BOM que alguns editores do Windows inserem.
    return Path(path).read_text(encoding="utf-8-sig")


def write_text(path: str | Path, content: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
