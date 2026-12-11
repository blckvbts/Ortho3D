# Testes e diagnóstico

## Ambiente de referência

Windows, Python 3.7.0, pytest 7.4.4, PySide6 6.2.4.

## Execução

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
python verificar_projeto.py
```

## Registro de validação — 10/12/2026

| Indicador | Resultado |
|---|---:|
| Testes aprovados | 195 |
| Testes reprovados | 0 |
| Avisos | 12 |
| Tempo informado pelo pytest | 47,50 s |
| Pacotes internos aprovados | 8 |
| Falhas de diagnóstico | 0 |
| Tempo total de diagnóstico | 116,31 s |

Registro obtido no ambiente de desenvolvimento após a reorganização dos pacotes. Commit do verificador: `449d0de0`.

A suíte cobre anatomia, geometria, modelos, Voronoi, fechamento, validação, fabricação, otimização, segmentação, exportação, PDF, projetos, configurações, integração, regressão, dependências e análise científica.

## Pendências de validação

- Instalação em ambiente virtual novo, a partir dos arquivos de dependências.
- Testes de interface gráfica e compilação do executável reorganizado.
- Investigação do aviso de possível incompatibilidade binária do NumPy e dos avisos de APIs depreciadas.

A aprovação dos testes não constitui certificação mecânica ou clínica.
