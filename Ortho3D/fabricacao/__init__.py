"""Ferramentas de segmentacao e preparacao para fabricacao."""

from .planejamento_conectores import (
    analisar_segmentos,
    sugerir_posicoes_conectores,
    aplicar_conectores,
)

__all__ = [
    "analisar_segmentos",
    "sugerir_posicoes_conectores",
    "aplicar_conectores",
]
