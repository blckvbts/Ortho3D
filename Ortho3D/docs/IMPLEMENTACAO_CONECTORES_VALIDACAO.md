# Conectores entre segmentos e validacao geometrica

## Separacao de responsabilidades

- `modelos.fechamento` e `geometria.fixacao` continuam responsaveis pelas fixacoes
  usadas para fechar as duas metades anatomicas.
- `fabricacao.conectores` contem uma API separada para unir segmentos resultantes
  dos cortes de fabricacao. Ela nao modifica o mecanismo de fechamento anatomico.

## API de conectores

A funcao `gerar_conectores_macho_femea(...)` recebe os dois segmentos, o plano de
corte, posicoes 3D no plano, diametro, comprimento, tolerancia radial e
embutimento. Retorna duas novas malhas (macho e femea) e um relatorio com a
variacao volumetrica. As malhas de entrada nao sao modificadas.

As posicoes dos conectores devem ser fornecidas pelo chamador. Isso e deliberado:
na geometria clinica real, o algoritmo precisa consultar as zonas proibidas de
Voronoi, as fixacoes originais e a superficie interna anatomica antes de escolher
pontos. O modulo nao presume que qualquer ponto do plano esteja livre. A
validacao final de solidos e obrigatoria, mas nao substitui a verificacao dessas
zonas de exclusao.

As operacoes booleanas dependem de um backend. Para usar o backend `manifold`,
instale `requirements-connectores.txt`. Sem ele, a funcao retorna erro explicito
em vez de gerar uma malha aproximada ou potencialmente invalida.

Exemplo de uso (medidas em mm):

```python
from fabricacao.conectores import gerar_conectores_macho_femea

macho, femea, relatorio = gerar_conectores_macho_femea(
    segmento_macho=parte_a,
    segmento_femea=parte_b,
    origem_corte=[50, 0, 0],
    normal_corte=[1, 0, 0],
    posicoes=[[50, -10, 0], [50, 10, 0]],
    diametro=6.0,
    comprimento=8.0,
    tolerancia=0.25,
)
```

## Validacao geometrica

`geometria.validation.analisar_malha` continua verificando arestas abertas,
arestas nao manifold, faces degeneradas, orientacao, normais, volume e qualidade
dos triangulos. Agora tambem informa autointersecoes quando Open3D esta
instalado; quando nao esta, o campo fica `None` e a disponibilidade e indicada
separadamente. Assim, uma verificacao nao executada nao e apresentada como
aprovada.

A funcao `verificar_dimensoes_impressora` permite comparar as dimensoes da malha
com o volume util da impressora, considerando margem. `calcular_variacao_volume`
registra a alteracao absoluta e percentual de volume apos a aplicacao de
conectores.

## Limites desta entrega

A geracao automatica dos pontos de fixacao ainda precisa ser ligada a uma
representacao explicita das zonas de exclusao da malha (Voronoi, fixacoes
existentes e superficie anatômica). Por isso, esta entrega disponibiliza a
operacao geometrica controlada e os validadores, mas nao aplica conectores
automaticamente a todos os cortes nem declara a órtese apta para uso clínico.
A compatibilidade dimensional deve ser verificada apos orientar cada segmento
para a impressora.
