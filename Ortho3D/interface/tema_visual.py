"""Tema visual centralizado do Ortho3D; não altera os algoritmos."""
from PySide6.QtGui import QColor, QPalette, QFont

ESTILO = """
QMainWindow, QDialog { background: #f1f5f8; }
QWidget { color: #173344; }
QTabWidget::pane { border: 1px solid #cbd7df; background: #ffffff; }
QTabBar::tab { background: #e5edf2; padding: 10px 15px; margin: 2px; border-top-left-radius: 5px; border-top-right-radius: 5px; }
QTabBar::tab:selected { background: #176d77; color: white; }
QTabBar::tab:hover:!selected { background: #d1e5e9; }
QGroupBox { background: #ffffff; border: 1px solid #cbd7df; border-radius: 7px; margin-top: 15px; padding: 10px; font-weight: bold; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
QGroupBox QWidget { font-weight: normal; }
QPushButton { background: #176d77; color: white; border: 1px solid #176d77; border-radius: 5px; padding: 7px 12px; min-height: 18px; }
QPushButton:hover { background: #115760; }
QPushButton:pressed { background: #103d46; }
QPushButton:disabled { background: #e0e6eb; color: #677783; border-color: #cbd7df; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QPlainTextEdit { background: white; border: 1px solid #b8c8d2; border-radius: 4px; padding: 4px; selection-background-color: #176d77; selection-color: white; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QPushButton:focus { border: 2px solid #218e98; }
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled { background: #e8edf1; color: #677783; }
QHeaderView::section { background: #173344; color: white; padding: 7px; border: 1px solid #345363; }
QTableView { background: white; alternate-background-color: #edf4f6; gridline-color: #d9e3e9; selection-background-color: #176d77; selection-color: white; }
QProgressBar { border: 1px solid #b8c8d2; border-radius: 5px; background: #e5edf2; text-align: center; min-height: 18px; }
QProgressBar::chunk { background: #218e98; border-radius: 4px; }
QMenuBar { background: #173344; color: white; }
QMenuBar::item:selected { background: #176d77; }
QMenu { background: white; border: 1px solid #b8c8d2; }
QMenu::item:selected { background: #176d77; color: white; }
QStatusBar { background: #e5edf2; }
QToolTip { background: #173344; color: white; border: 1px solid #345363; padding: 5px; }
QSplitter::handle { background: #d5e1e7; }
"""


def aplicar_tema(app):
    app.setStyle("Fusion")
    paleta = QPalette()
    for papel, cor in {
        QPalette.Window: "#f1f5f8", QPalette.WindowText: "#173344",
        QPalette.Base: "#ffffff", QPalette.AlternateBase: "#edf4f6",
        QPalette.Text: "#173344", QPalette.Button: "#e5edf2",
        QPalette.ButtonText: "#173344", QPalette.Highlight: "#176d77",
        QPalette.HighlightedText: "#ffffff", QPalette.ToolTipBase: "#173344",
        QPalette.ToolTipText: "#ffffff",
    }.items():
        paleta.setColor(papel, QColor(cor))
    for papel in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        paleta.setColor(QPalette.Disabled, papel, QColor("#677783"))
    app.setPalette(paleta)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(ESTILO)
