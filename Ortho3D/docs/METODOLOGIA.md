# Metodologia computacional

## Modelagem

Medidas e parâmetros definem perfis geométricos aproximados do membro superior. Seções elípticas e interpolação de perfis permitem variar a geometria ao longo do comprimento. Para o cotovelo, uma trajetória curva orienta as seções locais.

## Perfurações e malha

Diagramas de Voronoi definem regiões associadas a pontos geradores. Operações geométricas delimitam as perfurações, preservando margens e regiões de fechamento. A triangulação e a construção tridimensional produzem as superfícies da órtese.

## Validação

A análise considera propriedades geométricas e topológicas, incluindo qualidade dos triângulos, fechamento da malha, orientação, volume e verificações de interseção. A aprovação computacional não demonstra resistência mecânica ou segurança clínica.

## Fabricação

Transformações espaciais permitem comparar orientações. A preparação considera dimensões disponíveis e indicadores geométricos de regiões que podem exigir suporte. A segmentação divide modelos quando necessário. A exportação STL fornece geometria para processamento posterior em um fatiador.

## Experimentos

A avaliação varia parâmetros geométricos e de triangulação. A economia volumétrica é calculada em relação a um modelo sólido correspondente: `100 × (1 − volume_vazado / volume_solido)`. Tempos, qualidade geométrica e aprovação são registrados. As estimativas não equivalem ao consumo real de filamento.

Resultados anatômicos, de otimização e segmentação devem ser apresentados com os respectivos dados experimentais completos, sem extrapolar os resultados preliminares tubulares.
