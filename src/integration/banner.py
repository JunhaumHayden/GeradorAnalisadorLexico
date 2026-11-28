"""Letreiro ASCII exibido ao iniciar o programa."""

from __future__ import annotations

import sys
from typing import TextIO

SUBTITLE = "Linguagens Formais e Compiladores  |  GAL + GAS"

# Gerado com: figlet -f standard "INE5421"
BANNER = r"""
 ___ _   _ _____ ____  _  _  ____  _ 
|_ _| \ | | ____| ___|| || ||___ \/ |
 | ||  \| |  _| |___ \| || |_ __) | |
 | || |\  | |___ ___) |__   _/ __/| |
|___|_| \_|_____|____/   |_||_____|_|
"""


def print_banner(stream: TextIO | None = None) -> None:
    print(f"{BANNER}\n{SUBTITLE}\n", file=stream or sys.stdout)