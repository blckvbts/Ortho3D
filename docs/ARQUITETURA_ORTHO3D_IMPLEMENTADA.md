# Fluxo integrado de fabricação do Ortho3D

## 1. Segmentação automática

O `fabricacao.segmentacao.SegmentadorOrtese` identifica a necessidade de corte,
seleciona planos de corte e subdivide recursivamente a malha. O relatório mantém
origem, normal, segmento pai e identificadores dos filhos de cada corte.

## 2. Análise geométrica

A função `fabricacao.planejamento_conectores.analisar_segmentos` reúne a análise
de cada segmento e a compatibilidade dimensional com a impressora. São
apresentadas arestas abertas/não manifold, faces degeneradas, volume, qualidade
da malha e autointerseções quando Open3D está disponível. Uma verificação não
executada (`None`) não libera aprovação integral.

## 3. Posicionamento dos conectores

`sugerir_posicoes_conectores` propõe
posições sobre o plano de corte. O algoritmo verifica se existe apoio interno
para os conectores nos dois segmentos e permite fornecer malhas de exclusão,
como regiões de Voronoi, fixações existentes ou superfície anatômica interna.

A interface de Segmentação 3D apresenta sugestões para cortes cujos dois filhos
são segmentos finais. Quando um filho foi subdividido novamente, o sistema não
escolhe silenciosamente um descendente: o par deve ser selecionado pelo operador.
As coordenadas também podem ser ajustadas manualmente e enviadas para
`aplicar_conectores`.

## 4. Aplicação, validação e exportação

`aplicar_conectores` usa o backend booleano do Trimesh para criar pinos e
alojamentos, sem modificar as malhas de entrada, e executa novamente a análise
das duas malhas resultantes. A aprovação integral exige que a análise geométrica
seja aprovada e que a verificação de autointerseções tenha sido executada e
retornado falso. O exportador STL existente continua disponível após a
segmentação aprovada.

## Dependências opcionais

- `manifold3d`: operações booleanas macho/fêmea.
- `open3d`: verificação de autointerseções.
- `rtree`: consultas espaciais usadas para verificar apoio e distância às zonas
de exclusão.

Instale as dependências do projeto e, para operações booleanas, também
`requirements-connectores.txt`.

## Limites e segurança

As sugestões sem malhas de exclusão são apenas geométricas e exibem aviso: não
confirmam ausência de conflito com Voronoi ou superfície anatômica. Para fazer
essa verificação, o chamador deve fornecer as respectivas malhas em
`zonas_exclusao`. A aprovação computacional não substitui inspeção profissional,
prova de encaixe, avaliação de resistência nem validação clínica. O projeto não
deve ser usado para fabricação clínica sem essas etapas.

### Exemplo de ajuste manual dos pontos

```python
from fabricacao.planejamento_conectores import aplicar_conectores

pontos_revisados = [
    [50.0, -10.0, 0.0],
    [50.0, 10.0, 0.0],
]

macho_final, femea_final, relatorio = aplicar_conectores(
    segmento_macho, segmento_femea,
    origem_corte=[50.0, 0.0, 0.0],
    normal_corte=[1.0, 0.0, 0.0],
    posicoes=pontos_revisados,
    diametro=6.0,
    comprimento=8.0,
    tolerancia=0.25,
)
```

As posições são coordenadas XYZ em milímetros. O chamador deve revisar e
ajustar os pontos sugeridos antes da aplicação, além de fornecer as malhas de
exclusão ao planejador quando disponíveis.
