# Ortho3D

**Da geometria computacional à fabricação personalizada.**

## Sobre o projeto

O Ortho3D é um software acadêmico desenvolvido em Python para modelagem paramétrica de órteses ortopédicas personalizadas, utilizando fundamentos de Computação Gráfica e diagramas de Voronoi.

O sistema permite gerar modelos tridimensionais a partir das dimensões de um antebraço, aplicar padrões geométricos vazados, analisar a qualidade das malhas e preparar os modelos para fabricação aditiva.

## Funcionalidades

- Modelagem paramétrica tridimensional.
- Geração de estruturas utilizando diagramas de Voronoi.
- Personalização das dimensões e características geométricas.
- Visualização tridimensional interativa.
- Análise topológica e geométrica.
- Mapeamento da qualidade dos triângulos.
- Experimentos computacionais automatizados.
- Estimativa de economia de material.
- Preparação geométrica para impressão 3D.
- Exportação de arquivos STL.
- Salvamento e carregamento de projetos.

## Tecnologias utilizadas

- Python
- NumPy
- SciPy
- Shapely
- Trimesh
- Triangle
- PyVista
- PySide6
- Open3D
- Pandas
- Matplotlib

## Instalação

```bash
python -m venv .venv
```

No Windows:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Resultados experimentais

Foram realizados dez experimentos computacionais, variando os parâmetros geométricos e a resolução da triangulação.

Todos os modelos passaram nas verificações geométricas implementadas, apresentando redução de volume de material entre 61,88% e 72,72% em relação aos respectivos modelos sólidos de referência.

## Contexto acadêmico

Projeto desenvolvido para a disciplina de Computação Gráfica do curso de Engenharia da Computação do Instituto Federal do Maranhão (IFMA).

## Limitações

O Ortho3D constitui um protótipo acadêmico experimental. Os modelos gerados não possuem validação mecânica ou clínica e não devem ser utilizados para tratamento ou imobilização de fraturas reais.