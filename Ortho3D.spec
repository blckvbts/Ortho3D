# -*- mode: python ; coding: utf-8 -*-

import os
import sysconfig

from pathlib import Path
from PyInstaller.utils.hooks import collect_all


# ==========================================
# CONFIGURACOES
# ==========================================

datas = []
binaries = []

hiddenimports = [
    "vtkmodules.all",
    "vtkmodules.vtkCommonCore",
    "vtkmodules.vtkRenderingOpenGL2",
    "vtkmodules.vtkInteractionStyle",
    "vtkmodules.vtkRenderingFreeType",
]

site_packages = Path(sysconfig.get_path("platlib"))


# ==========================================
# BIBLIOTECAS NATIVAS
# ==========================================

for nome_pasta in ("vtk.libs", "shapely.libs"):

    pasta = site_packages / nome_pasta

    if not pasta.is_dir():
        raise RuntimeError(
            "Diretorio de bibliotecas nao encontrado: "
            + str(pasta)
        )

    arquivos = list(pasta.rglob("*.dll"))

    if not arquivos:
        raise RuntimeError(
            "Nenhuma DLL encontrada em: " + str(pasta)
        )

    os.environ["PATH"] = (
        str(pasta)
        + os.pathsep
        + os.environ.get("PATH", "")
    )

    for dll in arquivos:

        binaries.append((str(dll), "."))

    print(
        "[Ortho3D] {}: {} DLLs adicionadas".format(
            nome_pasta,
            len(arquivos)
        )
    )


# ==========================================
# COLETA DAS DEPENDENCIAS
# ==========================================

pacotes = (
    "vtkmodules",
    "vtk",
    "pyvista",
    "pyvistaqt",
    "open3d",
    "triangle",
    "trimesh",
    "shapely",
    "reportlab",
)

for pacote in pacotes:

    dados, bibliotecas, imports = collect_all(pacote)

    datas += dados
    binaries += bibliotecas
    hiddenimports += imports


# Remover entradas duplicadas

datas = list(dict.fromkeys(datas))
binaries = list(dict.fromkeys(binaries))
hiddenimports = list(dict.fromkeys(hiddenimports))


# ==========================================
# ANALISE DO PROJETO
# ==========================================

block_cipher = None

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)


# ==========================================
# EMPACOTAMENTO
# ==========================================

pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher
)


# ==========================================
# EXECUTAVEL
# ==========================================

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Ortho3D",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)


# ==========================================
# DISTRIBUICAO
# ==========================================

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Ortho3D",
)