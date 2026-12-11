# Ortho3D

**Modelagem paramétrica de órteses com diagramas de Voronoi e fabricação aditiva.**

![Python](https://img.shields.io/badge/Python-3.7-blue) ![Testes](https://img.shields.io/badge/testes-195%20aprovados-brightgreen) ![Projeto](https://img.shields.io/badge/projeto-acad%C3%AAmico-lightgrey)

## Sobre

O Ortho3D é um protótipo acadêmico de Computação Gráfica desenvolvido para gerar modelos tridimensionais de órteses do membro superior a partir de parâmetros geométricos e medidas anatômicas. O sistema combina modelagem paramétrica, diagramas de Voronoi, triangulação e validação de malhas com recursos de preparação para impressão 3D.

## Funcionalidades

- Modelos tubulares e anatômicos para as regiões do rádio distal e cotovelo.
- Personalização de dimensões, espessura, folga e padrão de perfurações.
- Visualização 3D interativa e análise da qualidade das malhas.
- Estimativas de volume, massa e economia de material.
- Experimentos computacionais e análise de resultados.
- Otimização de orientação e segmentação conforme o volume disponível da impressora.
- Exportação STL e relatórios; salvamento e abertura de projetos.

## Instalação e execução

Ambiente de referência: Windows, Python 3.7.0 e PySide6 6.2.4. A instalação em outros ambientes ainda precisa ser validada. Python 3.7 está fora do suporte oficial; as versões fixadas são mantidas para reproduzir o ambiente acadêmico de referência.

```powershell
git clone https://github.com/Emillynay/Ortho3D.git
cd Ortho3D
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

O comando de clonagem pressupõe que o repositório já esteja publicado.

## Arquitetura

| Pacote | Responsabilidade |
|---|---|
| `anatomia` | Perfis, seções e trajetórias anatômicas |
| `modelos` | Geração e validação dos modelos anatômicos |
| `geometria` | Geometria, fixação e análise de malhas |
| `cientifico` | Experimentos, análise e gráficos |
| `fabricacao` | Preparação, orientação e segmentação |
| `gerenciamento` | Estado, configurações e persistência |
| `interface` | Interface gráfica e visualização |
| `relatorios` | Exportação de resultados e relatórios |

## Tecnologias

Python, NumPy, SciPy, Shapely, Triangle, Trimesh, Open3D, python-fcl, Rtree, PyVista, VTK, PySide6, pandas, Matplotlib e ReportLab.

## Testes e diagnóstico

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
python verificar_projeto.py
```

No ambiente de referência, o diagnóstico de 10/12/2026 registrou 195 testes aprovados, 8 pacotes internos importados e nenhuma falha de diagnóstico. Permaneceram 12 avisos de bibliotecas, incluindo um aviso de possível incompatibilidade binária do NumPy.

## Resultados experimentais

Nos dez experimentos preliminares com modelos tubulares, a redução de volume em relação aos respectivos modelos sólidos de referência variou de 61,88% a 72,72%. Esses resultados não representam uma avaliação mecânica ou clínica, nem garantem a mesma redução para modelos anatômicos ou condições reais de impressão.

## Compilação

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --clean --noconfirm Ortho3D.spec
```

A compilação da arquitetura reorganizada ainda precisa ser validada no Windows.

## Documentação

- [Arquitetura](docs/ARQUITETURA.md)
- [Metodologia](docs/METODOLOGIA.md)
- [Testes](docs/TESTES.md)

## Contexto acadêmico e limitações

Projeto desenvolvido para a disciplina de Computação Gráfica do curso de Engenharia da Computação do Instituto Federal do Maranhão (IFMA).

**Protótipo exclusivamente acadêmico e experimental.** Os modelos não possuem validação mecânica, biológica ou clínica e não devem ser utilizados para tratamento ou imobilização de fraturas reais. As estimativas de fabricação não substituem um fatiador nem ensaios físicos.

## Demonstração da aplicação

### Interface principal

![Interface principal](docs/imagens/interface_principal.png)

### Modelagem anatômica

| Região distal do rádio | Região do cotovelo |
|---|---|
| ![Rádio](docs/imagens/ortese_radio.png) | ![Cotovelo](docs/imagens/ortese_cotovelo.png) |

### Análise geométrica

![Análise geométrica](docs/imagens/analise_geometrica.png)

### Experimentos científicos

![Experimentos](docs/imagens/experimentos.png)

### Fabricação aditiva

| Otimização da orientação | Segmentação |
|---|---|
| ![Fabricação](docs/imagens/fabricacao.png) | ![Segmentação](docs/imagens/segmentacao.png) |

### Relatórios técnicos

![Relatórios](docs/imagens/relatorios.png)

## Download

A distribuição executável para Windows está disponível na
[página de versões do Ortho3D](https://github.com/Emillynay/Ortho3D/releases).

## Fluxo integrado de segmentação e conectores

A aba **Segmentação 3D** também disponibiliza análise geométrica dos segmentos
e sugestões de posicionamento de conectores para cortes cujos dois filhos
permanecem como segmentos finais. O planejamento e a aplicação controlada dos
conectores estão documentados em `docs/ARQUITETURA_ORTHO3D_IMPLEMENTADA.md` e
implementados em `fabricacao/planejamento_conectores.py`. Para operações booleanas,
instale também `requirements-connectores.txt`.
