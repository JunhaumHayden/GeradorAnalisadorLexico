"""Exceções do pacote de integração."""

from __future__ import annotations


class IntegrationError(Exception):
    """Erro base das falhas previstas da integração GAL + GAS."""


class ProjectFormatError(IntegrationError):
    """Diretório de projeto ausente, incompleto ou em formato inválido."""
