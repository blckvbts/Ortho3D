# Arquitetura do Ortho3D

A aplicação é organizada em oito pacotes Python, com `main.py` como ponto de entrada. A divisão abaixo representa responsabilidades funcionais, não um grafo exaustivo de imports.

```mermaid
flowchart TD
 A[main.py] --> B[interface]
 B --> C[gerenciamento]
 B --> D[modelos]
 D --> E[anatomia]
 B --> F[geometria]
 B --> G[fabricacao]
 B --> H[cientifico]
 B --> I[relatorios]
```

## Responsabilidades

- `anatomia`: perfis do antebraço, mão, polegar e cotovelo, seções e trajetórias.
- `modelos`: modelos anatômicos, padrões de Voronoi, fechamento e validação.
- `geometria`: modelo tubular, fixação e indicadores de malha.
- `fabricacao`: preparação, configurações, otimização e segmentação.
- `cientifico`: experimentos, análise estatística e gráficos.
- `gerenciamento`: modelo compartilhado, revisões, configurações, OpenGL e persistência.
- `interface`: janela principal, abas e tema visual.
- `relatorios`: relatórios PDF e saídas experimentais.

`utilitarios.py` reúne conversões compartilhadas. `verificar_projeto.py` executa o diagnóstico e `tests/` contém a suíte automatizada.

## Fluxo funcional

```mermaid
flowchart TD
 A[Parâmetros geométricos e anatômicos] --> B[Modelagem paramétrica]
 B --> C[Padrão de Voronoi]
 C --> D[Triangulação e construção 3D]
 D --> E[Validação geométrica]
 E --> F{Modelo aprovado?}
 F -->|Não| A
 F -->|Sim| G[Preparação e otimização]
 G --> H[Segmentação quando necessária]
 H --> I[Exportação STL]
 E --> J[Análise e relatórios]
```

A persistência possui implementações parcialmente sobrepostas no gerenciamento e na interface. A unificação dessas rotinas permanece como melhoria futura, condicionada à compatibilidade dos formatos existentes.
