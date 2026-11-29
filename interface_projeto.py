import json
import math
from pathlib import Path
from PySide6.QtWidgets import QFileDialog, QMessageBox, QInputDialog
from PySide6.QtGui import QAction
from interface_fabricacao import Ortho3DFinal

PRESETS = {
    'Padrão (T1)': {},
    'Economia de material (T4)': {'parede': 2},
    'Alta resolução (T8)': {'area_maxima': 1},
    'Geração rápida (T9)': {'area_maxima': 16},
    'Mais células (T3)': {'n_pontos': 50},
    'Sem fixação (T10)': {'com_fixacao': False},
}
BASE = dict(n_pontos=25, parede=3, espessura=3, area_maxima=4,
            margem=6, folga=2, separacao=4, quantidade_fixacoes=3,
            com_fixacao=True)
CAMPOS = {k:k for k in ('comprimento','largura_pulso','profundidade_pulso',
    'largura_superior','profundidade_superior','folga','espessura','parede',
    'margem','area_maxima','quantidade_fixacoes','separacao')}
CAMPOS['n_pontos'] = 'pontos'

class Ortho3DProjeto(Ortho3DFinal):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Ortho3D | Parametric Orthosis Designer')
        menu = self.menuBar().addMenu('Projeto')
        for nome, funcao, atalho in [
            ('Abrir projeto', self.abrir_projeto, 'Ctrl+O'),
            ('Salvar projeto', self.salvar_projeto, 'Ctrl+S'),
            ('Aplicar preset', self.aplicar_preset, None),
            ('Sobre o Ortho3D', self.sobre, None)]:
            acao = QAction(nome, self)
            if atalho: acao.setShortcut(atalho)
            acao.triggered.connect(funcao)
            menu.addAction(acao)

    def ocupado(self):
        if self.worker_fabricacao is not None:
            QMessageBox.warning(self, 'Aguarde', 'Análise de fabricação em andamento.')
            return True
        return False

    def salvar_projeto(self):
        if self.ocupado(): return
        arquivo, _ = QFileDialog.getSaveFileName(self, 'Salvar projeto', 'projeto.ortho3d', 'Ortho3D (*.ortho3d)')
        if not arquivo: return
        if not arquivo.lower().endswith('.ortho3d'): arquivo += '.ortho3d'
        m = self.modelagem
        dados = {'versao': 1, 'parametros': m.obter_parametros(),
                 'material': m.material.currentText(),
                 'impressora': {'mesa': [self.mesa_x.value(), self.mesa_y.value(), self.mesa_z.value()],
                 'angulo': self.angulo_suporte.value(), 'diametro': self.diametro_filamento.currentText(),
                 'preco': self.preco_filamento.value()}}
        try:
            Path(arquivo).write_text(json.dumps(dados, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')
            self.statusBar().showMessage('Projeto salvo: '+arquivo)
        except Exception as e: QMessageBox.critical(self, 'Erro ao salvar', str(e))

    def abrir_projeto(self):
        if self.ocupado(): return
        arquivo, _ = QFileDialog.getOpenFileName(self, 'Abrir projeto', '', 'Ortho3D (*.ortho3d)')
        if not arquivo: return
        try:
            d = json.loads(Path(arquivo).read_text(encoding='utf-8'))
            if d['versao'] != 1: raise ValueError('Versão incompatível.')
            p = d['parametros']; m = self.modelagem; imp = d['impressora']
            pares = [(getattr(m, campo), p[k]) for k,campo in CAMPOS.items()]
            if len(imp['mesa']) != 3: raise ValueError('Mesa inválida.')
            pares += list(zip((self.mesa_x,self.mesa_y,self.mesa_z), imp['mesa']))
            pares += [(self.angulo_suporte,imp['angulo']), (self.preco_filamento,imp['preco'])]
            for campo,v in pares:
                if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not campo.minimum() <= v <= campo.maximum():
                    raise ValueError('Parâmetro numérico inválido ou fora dos limites.')
                if isinstance(campo.value(),int) and int(v)!=v: raise ValueError('Esperado número inteiro.')
            if not isinstance(p['com_fixacao'],bool): raise ValueError('Fixação inválida.')
            if m.material.findText(d['material']) < 0 or self.diametro_filamento.findText(imp['diametro']) < 0: raise ValueError('Material ou filamento inválido.')
            for campo,v in pares: campo.setValue(int(v) if isinstance(campo.value(),int) else float(v))
            m.com_fixacao.setChecked(p['com_fixacao']); m.material.setCurrentText(d['material'])
            self.diametro_filamento.setCurrentText(imp['diametro'])
            self.invalidar_fabricacao(); m.gerar_modelo(); self.abas.setCurrentIndex(0)
        except Exception as e: QMessageBox.critical(self,'Erro ao abrir',str(e))

    def aplicar_preset(self):
        if self.ocupado(): return
        nome, ok = QInputDialog.getItem(self,'Presets','Configuração geométrica:',list(PRESETS),0,False)
        if not ok: return
        p = {**BASE, **PRESETS[nome]}; m = self.modelagem
        for k,v in p.items():
            if k == 'com_fixacao': m.com_fixacao.setChecked(v)
            else: getattr(m,CAMPOS[k]).setValue(v)
        self.invalidar_fabricacao(); m.gerar_modelo(); self.abas.setCurrentIndex(0)

    def sobre(self):
        QMessageBox.about(self,'Sobre o Ortho3D','Ortho3D — versão acadêmica 1.0\nModelagem paramétrica, Voronoi e análise de malhas.\nProtótipo experimental. Não destinado ao uso clínico.')
