import numpy as np
import pyvista as pv
from pathlib import Path


def converter_pyvista(malha):
    faces = np.column_stack([
        np.full(len(malha.faces), 3, dtype=np.int64),
        malha.faces
    ]).ravel()
    return pv.PolyData(malha.vertices, faces)


def converter_json(objeto):
    if isinstance(objeto, np.generic):
        return objeto.item()
    if isinstance(objeto, np.ndarray):
        return objeto.tolist()
    if isinstance(objeto, Path):
        return str(objeto)
    raise TypeError(f"Tipo nao serializavel: {type(objeto)}")
