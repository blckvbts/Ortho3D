"""Diagnostico independente das dependencias do Ortho3D."""

import ast
import os
import subprocess
import sys

from pathlib import Path


RAIZ = Path(__file__).resolve().parent

IGNORAR = {
    ".venv",
    "venv",
    ".git",
    "__pycache__",
    "build",
    "dist",
    ".pytest_cache"
}

MODULOS = (
    "numpy",
    "scipy",
    "shapely",
    "trimesh",
    "triangle",
    "open3d",
    "fcl",
    "rtree",
    "networkx",
    "mapbox_earcut",
    "pandas",
    "matplotlib",
    "PySide6",
    "vtk",
    "pyvista",
    "pyvistaqt",
    "reportlab",
    "pypdf",
    "pytest"
)


def verificar_sintaxe():

    erros = []
    quantidade = 0

    for pasta, diretorios, arquivos in os.walk(str(RAIZ)):

        diretorios[:] = [
            d for d in diretorios
            if d not in IGNORAR
            and not d.startswith("resultados")
        ]

        for nome in arquivos:

            if not nome.endswith(".py"):
                continue

            arquivo = Path(pasta) / nome

            quantidade += 1

            try:

                ast.parse(
                    arquivo.read_bytes(),
                    filename=str(arquivo)
                )

            except Exception as erro:

                erros.append(
                    "{}: {}".format(
                        arquivo.relative_to(RAIZ),
                        erro
                    )
                )

    return quantidade, erros


def verificar_dependencia(nome):

    codigo = (
        "import importlib; "
        "modulo = importlib.import_module({!r}); "
        "print(getattr(modulo, '__version__', 'OK'))"
    ).format(nome)

    ambiente = os.environ.copy()

    ambiente["QT_API"] = "pyside6"

    try:

        processo = subprocess.run(
            [sys.executable, "-c", codigo],
            cwd=str(RAIZ),
            env=ambiente,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            errors="replace",
            timeout=120
        )

        saida = processo.stdout.strip()

        if processo.returncode == 0:

            return True, "[OK] {}: {}".format(
                nome,
                saida
            )

        return False, (
            "[FALHA] {}\n"
            "Codigo de retorno: {}\n{}"
        ).format(
            nome,
            processo.returncode,
            saida
        )

    except subprocess.TimeoutExpired:

        return False, (
            "[FALHA] {}: tempo limite excedido."
        ).format(nome)

    except Exception as erro:

        return False, "[FALHA] {}: {}".format(
            nome,
            erro
        )


def executar_testes():

    print("\nExecutando testes automatizados...\n")

    processo = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests",
            "-v",
            "--tb=short"
        ],
        cwd=str(RAIZ),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        errors="replace"
    )

    print(processo.stdout)

    return processo.returncode, processo.stdout


def main():

    linhas = []

    def registrar(texto):

        print(texto, flush=True)

        linhas.append(texto)

    registrar("=" * 60)
    registrar("DIAGNOSTICO ORTHO3D")
    registrar("=" * 60)

    registrar("Python: " + sys.version)

    registrar("Executavel: " + sys.executable)

    quantidade, erros = verificar_sintaxe()

    registrar("\nVERIFICACAO DE SINTAXE")

    registrar(
        "Arquivos analisados: {}".format(
            quantidade
        )
    )

    registrar(
        "Erros de sintaxe: {}".format(
            len(erros)
        )
    )

    for erro in erros:

        registrar(erro)

    registrar("\nVERIFICACAO DE DEPENDENCIAS")

    aprovadas = 0
    reprovadas = 0

    for nome in MODULOS:

        sucesso, mensagem = verificar_dependencia(
            nome
        )

        registrar(mensagem)

        if sucesso:

            aprovadas += 1

        else:

            reprovadas += 1

    registrar("\nRESUMO")

    registrar(
        "Dependencias aprovadas: {}".format(
            aprovadas
        )
    )

    registrar(
        "Dependencias com falha: {}".format(
            reprovadas
        )
    )

    codigo = 1

    if not erros and reprovadas == 0:

        codigo, resultado = executar_testes()

        linhas.append(resultado)

        if codigo == 0:

            registrar("\nTESTES APROVADOS")

        else:

            registrar("\nTESTES COM FALHAS")

    else:

        registrar(
            "\nTestes automaticos nao executados "
            "devido as falhas encontradas."
        )

    destino = RAIZ / "diagnostico_ortho3d.txt"

    destino.write_text(
        "\n".join(linhas),
        encoding="utf-8"
    )

    print("\nRelatorio:", destino)

    return codigo


if __name__ == "__main__":

    sys.exit(main())