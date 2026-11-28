"""Registro dos passos da execução (usado só nas operações de gerar)."""

from __future__ import annotations

import sys
from typing import TextIO

PREFIX = "[LOGGER] - "


class StepLogger:
    """Imprime `[LOGGER] - mensagem`. Chamável, para servir de callback de progresso."""

    def __init__(self, stream: TextIO | None = None) -> None:
        self._stream = stream

    def __call__(self, message: str) -> None:
        print(f"{PREFIX}{message}", file=self._stream or sys.stdout, flush=True)
