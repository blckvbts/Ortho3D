
import json
import math
import os

from pathlib import Path
from datetime import datetime
from copy import deepcopy
from tempfile import NamedTemporaryFile


VERSAO_PROJETO = 1

TIPOS_VALIDOS = (
    "tubular",
    "radio",
    "cotovelo"
)


def validar_valores(objeto):

    if isinstance(objeto, dict):

        for valor in objeto.values():
            validar_valores(valor)

    elif isinstance(objeto, (list, tuple)):

        for valor in objeto:
            validar_valores(valor)

    elif isinstance(objeto, float):

        if not math.isfinite(objeto):

            raise ValueError(
                "O projeto possui valores invalidos."
            )


def criar_projeto(
    tipo,
    parametros,
    fabricacao=None,
    identificacao=None
):

    projeto = {

        "formato": "Ortho3D",

        "versao": VERSAO_PROJETO,

        "data": datetime.now().isoformat(),

        "tipo": tipo,

        "parametros": deepcopy(parametros),

        "fabricacao": deepcopy(
            fabricacao or {}
        ),

        "identificacao": deepcopy(
            identificacao or {}
        ),

        "finalidade": (
            "Prototipo academico experimental. "
            "Nao destinado ao uso clinico."
        )
    }

    validar_projeto(projeto)

    return projeto


def validar_projeto(projeto):

    if not isinstance(projeto, dict):

        raise ValueError(
            "Estrutura de projeto invalida."
        )

    if projeto.get("formato") != "Ortho3D":

        raise ValueError(
            "Arquivo nao reconhecido pelo Ortho3D."
        )

    if projeto.get("versao") != VERSAO_PROJETO:

        raise ValueError(
            "Versao de projeto incompativel."
        )

    if projeto.get("tipo") not in TIPOS_VALIDOS:

        raise ValueError(
            "Tipo de ortese desconhecido."
        )

    parametros = projeto.get("parametros")

    if not isinstance(parametros, dict):

        raise ValueError(
            "Parametros invalidos."
        )

    obrigatorios = [

        "folga",
        "espessura",
        "parede",
        "margem",
        "n_pontos",
        "separacao",
        "area_maxima",
        "densidade"
    ]

    for chave in obrigatorios:

        if chave not in parametros:

            raise ValueError(
                f"Parametro ausente: {chave}"
            )

    if projeto["tipo"] != "tubular":

        if not isinstance(

            parametros.get(
                "parametros_anatomicos"
            ),

            dict
        ):

            raise ValueError(
                "Parametros anatomicos ausentes."
            )

    for chave in [
        "fabricacao",
        "identificacao"
    ]:

        if not isinstance(
            projeto.get(chave, {}),
            dict
        ):

            raise ValueError(
                f"Secao invalida: {chave}"
            )

    validar_valores(projeto)

    return True


def salvar_projeto(arquivo, projeto):

    validar_projeto(projeto)

    caminho = Path(arquivo)

    if caminho.suffix.lower() != ".ortho3d":

        caminho = caminho.with_suffix(
            ".ortho3d"
        )

    temporario = None

    try:

        with NamedTemporaryFile(

            mode="w",

            encoding="utf-8",

            dir=str(caminho.parent),

            suffix=".tmp",

            delete=False

        ) as f:

            temporario = Path(f.name)

            json.dump(

                projeto,

                f,

                indent=4,

                ensure_ascii=False,

                allow_nan=False
            )

        os.replace(

            str(temporario),

            str(caminho)
        )

    finally:

        if (
            temporario is not None
            and temporario.exists()
        ):

            temporario.unlink()

    return caminho


def carregar_projeto(arquivo):

    caminho = Path(arquivo)

    if not caminho.is_file():

        raise FileNotFoundError(
            "Arquivo de projeto nao encontrado."
        )

    with caminho.open(

        "r",

        encoding="utf-8"

    ) as f:

        projeto = json.load(f)

    validar_projeto(projeto)

    return projeto
