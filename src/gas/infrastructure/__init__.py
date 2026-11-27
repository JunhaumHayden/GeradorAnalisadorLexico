"""Entrada e saída: arquivos de texto e persistência da tabela sintática."""

from gas.infrastructure.file_io import read_text, write_text
from gas.infrastructure.table_storage import load_table, save_table

__all__ = ["load_table", "read_text", "save_table", "write_text"]
