"""Configuración única de logs para toda la aplicación."""

import logging

FORMATO = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"


def configurar_logging(nivel: int = logging.INFO) -> None:
    """Se llama una sola vez, al crear la aplicación."""
    logging.basicConfig(level=nivel, format=FORMATO)
