"""Diagnostico do Ortho3D, compativel com Python 3.7."""
import ast
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PACOTES = ('anatomia', 'modelos', 'geometria', 'cientifico', 'fabricacao', 'gerenciamento', 'interface', 'relatorios')
IGNORAR = {'.git', '.venv', 'venv', 'env', 'ENV', 'build', 'dist', '__pycache__', '.pytest_cache', 'relatorios_testes', 'htmlcov'}
DEPENDENCIAS = ('numpy', 'scipy', 'shapely', 'triangle', 'trimesh', 'mapbox_earcut', 'networkx', 'open3d', 'fcl', 'rtree', 'vtk', 'pyvista', 'pyvistaqt', 'PySide6', 'qtpy', 'pandas', 'matplotlib', 'reportlab', 'PIL', 'pytest', 'pytestqt', 'pypdf')


def executar(args, timeout=120):
    ambiente = os.environ.copy()
    ambiente['QT_API'] = 'pyside6'
    inicio = time.monotonic()
    try:
        p = subprocess.run([sys.executable] + list(args), cwd=str(RAIZ), env=ambiente, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, errors='replace', timeout=timeout)
        return p.returncode == 0, p.stdout.strip(), time.monotonic() - inicio
    except (OSError, subprocess.TimeoutExpired) as erro:
        return False, str(erro), time.monotonic() - inicio


def verificar_sintaxe():
    erros = []
    quantidade = 0
    antigos = {p.stem for pacote in PACOTES for p in (RAIZ / pacote).glob('*.py') if p.stem != '__init__'}
    antigos.add('fabricacao')
    for pasta, dirs, arquivos in os.walk(str(RAIZ)):
        dirs[:] = [d for d in dirs if d not in IGNORAR and not d.startswith('resultados')]
        for nome in arquivos:
            if not nome.endswith('.py'):
                continue
            caminho = Path(pasta) / nome
            quantidade += 1
            try:
                arvore = ast.parse(caminho.read_bytes(), filename=str(caminho))
                for no in ast.walk(arvore):
                    if isinstance(no, ast.ImportFrom) and no.level == 0:
                        mods = [no.module]
                    elif isinstance(no, ast.Import):
                        mods = [a.name for a in no.names]
                    else:
                        continue
                    for mod in mods:
                        if mod in antigos and mod not in PACOTES:
                            erros.append('{}:{}: import antigo: {}'.format(caminho.relative_to(RAIZ), no.lineno, mod))
            except (SyntaxError, OSError, ValueError) as erro:
                erros.append('{}: {}'.format(caminho.relative_to(RAIZ), erro))
    return quantidade, erros


def main():
    linhas = []
    falhas = 0
    inicio = time.monotonic()

    def registrar(texto):
        linhas.append(texto)
        print(texto, flush=True)

    def verificar(nome, args, timeout=120):
        sucesso, saida, tempo = executar(args, timeout)
        registrar('[{}] {} ({:.2f} s)\n{}'.format('OK' if sucesso else 'FALHA', nome, tempo, saida))
        return sucesso

    registrar('DIAGNOSTICO ORTHO3D\n' + '=' * 60)
    registrar('Python: {}\nExecutavel: {}\nSistema: {}\nArquitetura: {}'.format(sys.version, sys.executable, platform.platform(), platform.machine()))
    quantidade, erros = verificar_sintaxe()
    registrar('\nArquivos Python analisados: {}\nProblemas de sintaxe/imports antigos: {}'.format(quantidade, len(erros)))
    for erro in erros:
        registrar(erro)
    falhas += len(erros)
    registrar('\nCONSISTENCIA DAS DEPENDENCIAS')
    falhas += int(not verificar('pip check', ['-m', 'pip', 'check']))
    registrar('\nDEPENDENCIAS EXTERNAS')
    for nome in DEPENDENCIAS:
        codigo = 'import importlib; m=importlib.import_module({!r}); print(getattr(m,"__version__","OK"))'.format(nome)
        falhas += int(not verificar(nome, ['-c', codigo]))
    registrar('\nPACOTES INTERNOS')
    for pacote in PACOTES:
        pasta = RAIZ / pacote
        if not (pasta / '__init__.py').is_file():
            registrar('[FALHA] Pacote ausente: ' + pacote)
            falhas += 1
            continue
        # Importa o pacote e seus modulos em um mesmo processo.
        nomes = [pacote] + [pacote + '.' + p.stem for p in sorted(pasta.glob('*.py')) if p.stem != '__init__']
        codigo = 'import importlib\n' + '\n'.join('importlib.import_module({!r})\nprint({!r}, flush=True)'.format(n, n) for n in nomes)
        falhas += int(not verificar(pacote, ['-c', codigo]))
    registrar('\nTESTES AUTOMATIZADOS (independentes dos diagnosticos anteriores)')
    falhas += int(not verificar('pytest', ['-m', 'pytest', 'tests', '-q', '--tb=short'], timeout=900))
    registrar('\nRESUMO\nFalhas de diagnostico: {}\nTempo total: {:.2f} s'.format(falhas, time.monotonic() - inicio))
    destino = RAIZ / 'diagnostico_ortho3d.txt'
    destino.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    print('Relatorio:', destino)
    return int(falhas != 0)


if __name__ == '__main__':
    sys.exit(main())
