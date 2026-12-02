"""Realce de voz con métodos de bajo rango (SVD truncada, SVD por bloques,
SVD con perfil de ruido y RPCA) frente a sustracción espectral y MMSE-STSA."""
from .metodos import METODOS, Config, Resultado, procesar

__all__ = ["METODOS", "Config", "Resultado", "procesar"]
__version__ = "1.0.0"
