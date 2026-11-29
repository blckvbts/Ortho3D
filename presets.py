
from copy import deepcopy


PRESETS = {

    "padrao": {

        "nome": "Configuracao padrao",

        "descricao": (
            "Configuracao experimental de referencia."
        ),

        "parametros": {

            "espessura": 3.0,

            "parede": 3.0,

            "margem": 6.0,

            "area_maxima": 4.0
        }
    },

    "leve": {

        "nome": "Reducao de material",

        "descricao": (
            "Menor espessura nominal e "
            "paredes mais estreitas."
        ),

        "parametros": {

            "espessura": 2.5,

            "parede": 2.5,

            "margem": 6.0,

            "area_maxima": 4.0
        }
    },

    "reforcado": {

        "nome": "Maior espessura geometrica",

        "descricao": (
            "Maior espessura nominal "
            "e paredes mais largas."
        ),

        "parametros": {

            "espessura": 4.0,

            "parede": 4.0,

            "margem": 8.0,

            "area_maxima": 4.0
        }
    },

    "alta_resolucao": {

        "nome": "Alta resolucao",

        "descricao": (
            "Triangulacao mais refinada."
        ),

        "parametros": {

            "area_maxima": 1.0
        }
    },

    "rapido": {

        "nome": "Prototipagem rapida",

        "descricao": (
            "Triangulacao menos refinada "
            "para testes computacionais."
        ),

        "parametros": {

            "area_maxima": 12.0
        }
    },

    "voronoi_denso": {

        "nome": "Voronoi denso",

        "descricao": (
            "Maior quantidade de pontos "
            "geradores."
        ),

        "parametros": {}
    },

    "voronoi_esparso": {

        "nome": "Voronoi esparso",

        "descricao": (
            "Menor quantidade de pontos "
            "geradores."
        ),

        "parametros": {}
    }
}


PONTOS_PADRAO = {

    "tubular": 25,

    "radio": 35,

    "cotovelo": 70
}


def listar_presets():

    return deepcopy(PRESETS)


def aplicar_preset(
    nome,
    tipo,
    parametros
):

    if nome not in PRESETS:

        raise ValueError(
            "Preset desconhecido."
        )

    if tipo not in PONTOS_PADRAO:

        raise ValueError(
            "Tipo de ortese desconhecido."
        )

    resultado = deepcopy(parametros)

    configuracao = PRESETS[nome]

    resultado.update(
        configuracao["parametros"]
    )

    pontos = PONTOS_PADRAO[tipo]

    if nome == "padrao":

        resultado["n_pontos"] = pontos

    elif nome == "voronoi_denso":

        resultado["n_pontos"] = int(
            pontos * 1.6
        )

    elif nome == "voronoi_esparso":

        resultado["n_pontos"] = max(
            5,
            int(pontos * 0.6)
        )

    return resultado
