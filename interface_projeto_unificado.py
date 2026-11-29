
import json

from copy import deepcopy
from pathlib import Path

from PySide6.QtGui import QAction
from PySide6.QtCore import QSignalBlocker
from gerenciador_configuracoes import GerenciadorConfiguracoes

from PySide6.QtWidgets import (
    QFileDialog,
    QMessageBox,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QCheckBox
)

from interface_unificada import (
    Ortho3DUnificado
)

from interface_segmentacao import (
    InterfaceSegmentacao
)

from gerenciador_opengl import (
    GerenciadorOpenGL
)


class Ortho3DProjetoUnificado(Ortho3DUnificado):

    VERSAO_PROJETO = 1

    def __init__(self):

        super().__init__()

        self.arquivo_projeto = None

        self.encerrando = False

        # ==================================
        # SEGMENTACAO 3D
        # ==================================

        self.segmentacao = InterfaceSegmentacao(
            self.gerenciador
        )

        self.abas.insertTab(
            self.abas.indexOf(self.relatorios),
            self.segmentacao,
            "Segmentacao 3D"
        )

        # ==================================
        # CONFIGURACAO INICIAL
        # ==================================

        self.integrar_impressora()
        self.relatorios.interface_segmentacao = self.segmentacao
        self.relatorios.interface_experimentos = self.experimentos
        self.experimentos.gerenciador = self.gerenciador
        self.experimentos.obter_impressora = lambda: (
            tuple(getattr(self.fabricacao, n).value() for n in ("mesa_x", "mesa_y", "mesa_z")),
            self.fabricacao.margem.value()
        )

        self.criar_menu_projeto()

        self.estado_inicial = deepcopy(
            self.obter_estado()
        )

        self.estado_salvo = deepcopy(
            self.estado_inicial
        )

        self.atualizar_titulo()

    # ======================================
    # MENU DE PROJETO
    # ======================================

    CAMPOS_IMPRESSORA = ("mesa_x", "mesa_y", "mesa_z", "margem")

    def integrar_impressora(self):
        self.configuracoes_impressora = GerenciadorConfiguracoes(self)
        # Limites comuns: preservam o intervalo da fabricacao.
        for nome in self.CAMPOS_IMPRESSORA:
            origem = getattr(self.fabricacao, nome)
            destino = getattr(self.segmentacao, nome)
            destino.setRange(origem.minimum(), origem.maximum())
            destino.setDecimals(origem.decimals())
            destino.setSingleStep(origem.singleStep())
            for interface in (self.fabricacao, self.segmentacao):
                campo = getattr(interface, nome)
                campo.valueChanged.connect(
                    lambda valor, n=nome: self.alterar_impressora(n, valor)
                )
        self.configuracoes_impressora.geometria_impressao_alterada.connect(
            self.sincronizar_impressora
        )
        self.configuracoes_impressora.atualizar(**{
            nome: getattr(self.fabricacao, nome).value()
            for nome in self.CAMPOS_IMPRESSORA
        })
        self.sincronizar_impressora()

    def alterar_impressora(self, nome, valor):
        self.configuracoes_impressora.atualizar(**{nome: valor})

    def sincronizar_impressora(self):
        config = self.configuracoes_impressora.obter()
        for interface in (self.fabricacao, self.segmentacao):
            for nome in self.CAMPOS_IMPRESSORA:
                campo = getattr(interface, nome)
                bloqueador = QSignalBlocker(campo)
                campo.setValue(getattr(config, nome))
                del bloqueador
        self.fabricacao.invalidar()
        self.segmentacao.invalidar()

    def criar_menu_projeto(self):

        menu = self.menuBar().addMenu(
            "Projeto"
        )

        acao_novo = QAction(
            "Novo projeto",
            self
        )

        acao_novo.setShortcut("Ctrl+N")

        acao_novo.triggered.connect(
            self.novo_projeto
        )

        menu.addAction(acao_novo)

        acao_abrir = QAction(
            "Abrir projeto",
            self
        )

        acao_abrir.setShortcut("Ctrl+O")

        acao_abrir.triggered.connect(
            self.abrir_projeto
        )

        menu.addAction(acao_abrir)

        menu.addSeparator()

        acao_salvar = QAction(
            "Salvar projeto",
            self
        )

        acao_salvar.setShortcut("Ctrl+S")

        acao_salvar.triggered.connect(
            self.salvar
        )

        menu.addAction(acao_salvar)

        acao_salvar_como = QAction(
            "Salvar projeto como",
            self
        )

        acao_salvar_como.setShortcut(
            "Ctrl+Shift+S"
        )

        acao_salvar_como.triggered.connect(
            self.salvar_como
        )

        menu.addAction(acao_salvar_como)

        menu.addSeparator()

        acao_restaurar = QAction(
            "Restaurar configuracoes iniciais",
            self
        )

        acao_restaurar.triggered.connect(
            self.novo_projeto
        )

        menu.addAction(acao_restaurar)

    # ======================================
    # TITULO DA JANELA
    # ======================================

    def atualizar_titulo(self):

        nome = "Projeto sem nome"

        if self.arquivo_projeto is not None:

            nome = Path(
                self.arquivo_projeto
            ).stem

        self.setWindowTitle(
            f"Ortho3D | {nome}"
        )

    # ======================================
    # IDENTIFICAR CONTROLES
    # ======================================

    def obter_controles(self, interface):

        controles = {}

        if interface is None:
            return controles

        for nome, objeto in vars(
            interface
        ).items():

            if isinstance(
                objeto,
                (
                    QComboBox,
                    QSpinBox,
                    QDoubleSpinBox,
                    QCheckBox
                )
            ):

                controles[nome] = objeto

        return controles

    # ======================================
    # LER VALORES DOS CONTROLES
    # ======================================

    def obter_valores(self, interface):

        valores = {}

        controles = self.obter_controles(
            interface
        )

        for nome, controle in controles.items():

            if isinstance(
                controle,
                QComboBox
            ):

                valores[nome] = {
                    "tipo": "combo",
                    "indice": controle.currentIndex(),
                    "texto": controle.currentText()
                }

            elif isinstance(
                controle,
                QCheckBox
            ):

                valores[nome] = {
                    "tipo": "checkbox",
                    "valor": controle.isChecked()
                }

            elif isinstance(
                controle,
                QSpinBox
            ):

                valores[nome] = {
                    "tipo": "inteiro",
                    "valor": controle.value()
                }

            elif isinstance(
                controle,
                QDoubleSpinBox
            ):

                valores[nome] = {
                    "tipo": "decimal",
                    "valor": controle.value()
                }

        return valores

    # ======================================
    # INTERFACES SALVAVEIS
    # ======================================

    def obter_interfaces(self):

        interfaces = {
            "modelagem": getattr(
                self,
                "modelagem",
                None
            ),

            "fabricacao": getattr(
                self,
                "fabricacao",
                None
            ),

            "segmentacao": getattr(
                self,
                "segmentacao",
                None
            )
        }

        return interfaces

    # ======================================
    # ESTADO DO PROJETO
    # ======================================

    def obter_estado(self):

        estado = {
            "versao": self.VERSAO_PROJETO,
            "software": "Ortho3D",
            "interfaces": {},
            "finalidade": (
                "Prototipo academico experimental. "
                "Nao destinado ao uso clinico."
            )
        }

        interfaces = self.obter_interfaces()

        # Controles de visualizacao e selecao
        # de resultados nao fazem parte dos
        # parametros persistentes do projeto.

        ignorar = {
            "modo",
            "selecao",
            "wireframe",
            "transparencia",
            "cor",
            "mostrar_braco"
        }

        for nome, interface in interfaces.items():

            valores = self.obter_valores(
                interface
            )

            estado["interfaces"][nome] = {
                chave: valor

                for chave, valor in valores.items()

                if chave not in ignorar
                and not (nome == "segmentacao" and chave in self.CAMPOS_IMPRESSORA)
            }

        return estado

    # ======================================
    # ALTERACOES NAO SALVAS
    # ======================================

    def possui_alteracoes(self):

        estado_atual = self.obter_estado()

        return (
            estado_atual != self.estado_salvo
        )

    def confirmar_alteracoes(self):

        if not self.possui_alteracoes():
            return True

        resposta = QMessageBox.question(

            self,

            "Alteracoes nao salvas",

            "O projeto possui alteracoes "
            "nao salvas.\n\n"
            "Deseja salvar antes de continuar?",

            QMessageBox.StandardButton.Save

            | QMessageBox.StandardButton.Discard

            | QMessageBox.StandardButton.Cancel,

            QMessageBox.StandardButton.Save
        )

        if resposta == (
            QMessageBox.StandardButton.Save
        ):

            return self.salvar()

        if resposta == (
            QMessageBox.StandardButton.Discard
        ):

            return True

        return False

    # ======================================
    # PROCESSAMENTOS ATIVOS
    # ======================================

    def ocupado(self):

        if super().ocupado():
            return True

        interfaces = [

            getattr(
                self,
                "modelagem",
                None
            ),

            getattr(
                self,
                "experimentos",
                None
            ),

            getattr(
                self,
                "fabricacao",
                None
            ),

            getattr(
                self,
                "segmentacao",
                None
            )
        ]

        for interface in interfaces:

            if interface is None:
                continue

            metodo = getattr(
                interface,
                "ocupado",
                None
            )

            if callable(metodo):

                if metodo():
                    return True

            worker = getattr(
                interface,
                "worker",
                None
            )

            if worker is not None:

                if hasattr(worker, "isRunning"):

                    if worker.isRunning():
                        return True

        return False

    def verificar_disponibilidade(self):

        if self.ocupado():

            QMessageBox.warning(

                self,

                "Processamento ativo",

                "Aguarde a finalizacao dos "
                "processamentos."
            )

            return False

        return True

    # ======================================
    # VALIDAR ESTADO
    # ======================================

    def validar_estado(self, estado):

        if not isinstance(
            estado,
            dict
        ):

            raise ValueError(
                "Formato de projeto invalido."
            )

        if estado.get("versao") != (
            self.VERSAO_PROJETO
        ):

            raise ValueError(
                "Versao de projeto incompativel."
            )

        if estado.get("software") != "Ortho3D":

            raise ValueError(
                "Arquivo nao pertence ao Ortho3D."
            )

        interfaces = estado.get(
            "interfaces"
        )

        if not isinstance(
            interfaces,
            dict
        ):

            raise ValueError(
                "Configuracoes invalidas."
            )

        if "modelagem" not in interfaces:

            raise ValueError(
                "Configuracao de modelagem ausente."
            )

        for nome, valores in interfaces.items():

            if not isinstance(
                valores,
                dict
            ):

                raise ValueError(
                    f"Interface invalida: {nome}"
                )

            for chave, dados in valores.items():

                if not isinstance(dados, dict):

                    raise ValueError(
                        f"Controle invalido: {chave}"
                    )

                tipo = dados.get("tipo")

                if tipo not in (
                    "combo",
                    "checkbox",
                    "inteiro",
                    "decimal"
                ):

                    raise ValueError(
                        f"Tipo invalido: {chave}"
                    )

                if tipo == "combo":

                    if not isinstance(
                        dados.get("indice"),
                        int
                    ):

                        raise ValueError(
                            f"Indice invalido: {chave}"
                        )

                elif tipo == "checkbox":

                    if not isinstance(
                        dados.get("valor"),
                        bool
                    ):

                        raise ValueError(
                            f"Valor invalido: {chave}"
                        )

                elif tipo == "inteiro":

                    if type(
                        dados.get("valor")
                    ) is not int:

                        raise ValueError(
                            f"Inteiro invalido: {chave}"
                        )

                elif tipo == "decimal":

                    import math

                    valor = dados.get("valor")

                    if type(valor) not in (
                        int,
                        float
                    ):

                        raise ValueError(
                            f"Decimal invalido: {chave}"
                        )

                    if not math.isfinite(valor):

                        raise ValueError(
                            f"Valor nao finito: {chave}"
                        )

        return True

    # ======================================
    # APLICAR VALOR A UM CONTROLE
    # ======================================

    def aplicar_valor(
        self,
        controle,
        dados
    ):

        tipo = dados["tipo"]

        if isinstance(
            controle,
            QComboBox
        ) and tipo == "combo":

            texto = dados.get("texto", "")

            indice = controle.findText(texto)

            if indice < 0:

                indice = dados["indice"]

            if not 0 <= indice < controle.count():

                raise ValueError(
                    "Opcao de selecao invalida."
                )

            controle.setCurrentIndex(
                indice
            )

        elif isinstance(
            controle,
            QCheckBox
        ) and tipo == "checkbox":

            controle.setChecked(
                dados["valor"]
            )

        elif isinstance(
            controle,
            QSpinBox
        ) and tipo == "inteiro":

            valor = dados["valor"]

            if not (
                controle.minimum()
                <= valor
                <= controle.maximum()
            ):

                raise ValueError(
                    "Valor inteiro fora dos limites."
                )

            controle.setValue(valor)

        elif isinstance(
            controle,
            QDoubleSpinBox
        ) and tipo == "decimal":

            valor = dados["valor"]

            if not (
                controle.minimum()
                <= valor
                <= controle.maximum()
            ):

                raise ValueError(
                    "Valor decimal fora dos limites."
                )

            controle.setValue(valor)

        else:

            raise ValueError(
                "Tipo de controle incompativel."
            )

    # ======================================
    # APLICAR CONFIGURACOES
    # ======================================

    def aplicar_estado(self, estado):

        self.validar_estado(estado)

        interfaces = self.obter_interfaces()

        configuracoes = estado[
            "interfaces"
        ]

        for nome, valores in configuracoes.items():

            interface = interfaces.get(
                nome
            )

            if interface is None:
                continue

            controles = self.obter_controles(
                interface
            )

            # Aplicar primeiro o tipo de ortese,
            # pois ele modifica outros controles.

            if "tipo" in valores:

                if "tipo" in controles:

                    self.aplicar_valor(

                        controles["tipo"],

                        valores["tipo"]
                    )

            for chave, dados in valores.items():

                if chave == "tipo":
                    continue

                # Projetos antigos podem ter valores duplicados.
                if (nome == "segmentacao" and chave in self.CAMPOS_IMPRESSORA
                        and chave in configuracoes.get("fabricacao", {})):
                    continue

                controle = controles.get(
                    chave
                )

                if controle is None:
                    continue

                self.aplicar_valor(

                    controle,

                    dados
                )

        # Os resultados anteriores nao
        # correspondem aos novos parametros.

        self.invalidar_resultados()

    # ======================================
    # INVALIDAR RESULTADOS
    # ======================================

    def invalidar_resultados(self):

        self.gerenciador.invalidar()

        modelagem = getattr(
            self,
            "modelagem",
            None
        )

        if modelagem is not None:

            metodo = getattr(
                modelagem,
                "marcar_alteracao",
                None
            )

            if callable(metodo):

                metodo()

    # ======================================
    # NOVO PROJETO
    # ======================================

    def novo_projeto(self, *_):

        if not self.verificar_disponibilidade():
            return

        if not self.confirmar_alteracoes():
            return

        try:

            self.aplicar_estado(

                deepcopy(
                    self.estado_inicial
                )
            )

            self.arquivo_projeto = None

            self.estado_salvo = deepcopy(
                self.obter_estado()
            )

            self.atualizar_titulo()

            self.abas.setCurrentIndex(0)

            self.statusBar().showMessage(

                "Novo projeto criado. "
                "Gere a ortese para continuar.",

                5000
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro ao criar projeto",

                str(erro)
            )

    # ======================================
    # SALVAR PROJETO
    # ======================================

    def salvar(self, *_):

        if not self.verificar_disponibilidade():
            return False

        if self.arquivo_projeto is None:

            return self.salvar_como()

        return self.salvar_em(
            self.arquivo_projeto
        )

    # ======================================
    # SALVAR COMO
    # ======================================

    def salvar_como(self, *_):

        if not self.verificar_disponibilidade():
            return False

        arquivo, _ = QFileDialog.getSaveFileName(

            self,

            "Salvar projeto Ortho3D",

            "projeto.ortho3d",

            "Projetos Ortho3D (*.ortho3d)"
        )

        if not arquivo:
            return False

        arquivo = Path(arquivo)

        if arquivo.suffix.lower() != ".ortho3d":

            arquivo = arquivo.with_suffix(
                ".ortho3d"
            )

        return self.salvar_em(
            arquivo
        )

    # ======================================
    # GRAVAR ARQUIVO
    # ======================================

    def salvar_em(self, arquivo):

        arquivo = Path(arquivo)

        temporario = arquivo.with_name(

            arquivo.name + ".tmp"
        )

        try:

            estado = self.obter_estado()

            conteudo = json.dumps(

                estado,

                indent=4,

                ensure_ascii=False,

                allow_nan=False
            )

            temporario.write_text(

                conteudo,

                encoding="utf-8"
            )

            temporario.replace(
                arquivo
            )

            self.arquivo_projeto = arquivo

            self.estado_salvo = deepcopy(
                estado
            )

            self.atualizar_titulo()

            self.statusBar().showMessage(

                f"Projeto salvo: {arquivo.name}",

                5000
            )

            return True

        except Exception as erro:

            if temporario.exists():

                try:
                    temporario.unlink()

                except OSError:
                    pass

            QMessageBox.critical(

                self,

                "Erro ao salvar projeto",

                str(erro)
            )

            return False

    # ======================================
    # ABRIR PROJETO
    # ======================================

    def abrir_projeto(self, *_):

        if not self.verificar_disponibilidade():
            return

        if not self.confirmar_alteracoes():
            return

        arquivo, _ = QFileDialog.getOpenFileName(

            self,

            "Abrir projeto Ortho3D",

            "",

            "Projetos Ortho3D (*.ortho3d)"
        )

        if not arquivo:
            return

        estado_anterior = deepcopy(
            self.obter_estado()
        )

        aplicacao_iniciada = False

        try:

            arquivo = Path(arquivo)

            conteudo = arquivo.read_text(
                encoding="utf-8"
            )

            estado = json.loads(
                conteudo
            )

            self.validar_estado(
                estado
            )

            aplicacao_iniciada = True

            self.aplicar_estado(
                estado
            )

            self.arquivo_projeto = arquivo

            self.estado_salvo = deepcopy(
                self.obter_estado()
            )

            self.atualizar_titulo()

            self.abas.setCurrentIndex(0)

            self.statusBar().showMessage(

                f"Projeto aberto: {arquivo.name}",

                5000
            )

            QMessageBox.information(

                self,

                "Projeto aberto",

                "Configuracoes carregadas.\n\n"
                "Clique em Gerar modelo para "
                "reconstruir a ortese."
            )

        except Exception as erro:

            mensagem = str(erro)

            if aplicacao_iniciada:

                try:

                    self.aplicar_estado(
                        estado_anterior
                    )

                except Exception as restauracao:

                    mensagem += (

                        "\n\nFalha ao restaurar "
                        "configuracoes anteriores:\n"

                        + str(restauracao)
                    )

            QMessageBox.critical(

                self,

                "Erro ao abrir projeto",

                mensagem
            )

    # ======================================
    # ENCERRAMENTO SEGURO
    # ======================================

    def closeEvent(self, evento):

        # Evitar encerramento duplicado.

        if self.encerrando:

            evento.accept()

            return

        # Nao fechar enquanto houver
        # threads em processamento.

        if self.ocupado():

            QMessageBox.warning(

                self,

                "Processamento ativo",

                "Aguarde a finalizacao dos "
                "processamentos antes de fechar."
            )

            evento.ignore()

            return

        # Confirmar alteracoes nao salvas.

        if not self.confirmar_alteracoes():

            evento.ignore()

            return

        self.encerrando = True

        # Encerrar OpenGL antes de destruir
        # a janela principal.

        print(
            "\nEncerrando Ortho3D...",
            flush=True
        )

        print(

            "Visualizadores registrados:",

            GerenciadorOpenGL.quantidade(),

            flush=True
        )

        try:

            GerenciadorOpenGL.encerrar_todos()

            print(

                "Visualizadores encerrados.",

                flush=True
            )

        except Exception as erro:

            print(

                "Erro durante encerramento OpenGL:",

                erro,

                flush=True
            )

        print(

            "Finalizando aplicacao.",

            flush=True
        )

        evento.accept()
