import sys
from pathlib import Path
from PyQt5.QtCore import Qt, pyqtSlot
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel,
                             QDoubleSpinBox, QVBoxLayout, QFormLayout)
from cl1 import RatingField
from cl2 import Data

STYLE = """
QWidget { background: #0f1115; color: #eaeaea; font-size: 14px; }
QLabel#heading { color: #f5c542; font-size: 23px; font-weight: bold; }
QLabel#muted { color: #a7abb5; }
QPushButton, QComboBox, QDoubleSpinBox, QLineEdit { background: #151a22; border: 1px solid #414650; border-radius: 6px; padding: 8px; min-height: 22px; }
QPushButton:hover { border-color: #f5c542; }
QPushButton:disabled, QComboBox:disabled { color: #626671; }
QPushButton#primary { background: #f5c542; color: #101218; font-weight: bold; }
QTableView { background: #151a22; alternate-background-color: #1b2029; gridline-color: #30343c; selection-background-color: #55471e; }
QHeaderView::section { background: #242830; color: #f5c542; padding: 7px; border: 1px solid #30343c; }
QTabWidget::pane { border: 1px solid #30343c; }
QTabBar::tab { background: #151a22; padding: 10px 14px; }
QTabBar::tab:selected { background: #f5c542; color: #101218; }
QMenuBar, QMenu { background: #151a22; }
QMenu::item:selected, QMenuBar::item:selected { background: #55471e; }
"""


class Some(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('КиноПолка | ЛР 2 — конвертер рейтингов')
        self.resize(540, 360)
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)
        title = QLabel('КиноПолка / Рейтинг фильма')
        title.setObjectName('heading')
        layout.addWidget(title)
        hint = QLabel('Измените любое поле — остальные пересчитаются автоматически.')
        hint.setWordWrap(True)
        hint.setObjectName('muted')
        layout.addWidget(hint)
        form = QFormLayout()
        form.setSpacing(12)
        self.data = Data(self)
        self.fields = []
        for name, maximum, decimals, step in [
            ('Десятибалльная шкала', 10, 2, 0.1),
            ('Пятибалльная шкала', 5, 2, 0.05),
            ('Стобалльная шкала', 100, 1, 1),
        ]:
            spin = QDoubleSpinBox()
            spin.setRange(0, maximum)
            spin.setDecimals(decimals)
            spin.setSingleStep(step)
            spin.setSuffix(' / ' + str(maximum))
            spin.setAlignment(Qt.AlignRight)
            form.addRow(name, spin)
            field = RatingField(spin, maximum, self)
            field.mySignal.connect(self.data.setData)
            self.data.mySignal.connect(field.receive_rating)
            self.fields.append(field)
        layout.addLayout(form)
        self.result = QLabel()
        self.result.setAlignment(Qt.AlignCenter)
        self.result.setStyleSheet('font-size: 21px; font-weight: bold; color: #f5c542; padding: 12px;')
        layout.addWidget(self.result)
        layout.addStretch()
        self.data.mySignal.connect(self.show_rating)
        self.data.setData(self.data.getData())

    @pyqtSlot(float)
    def show_rating(self, rating):
        status = 'Хит' if rating >= 8.0 else 'Обычный рейтинг'
        self.result.setText(f'{rating:.2f} / 10   |   {status}')


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = Some()
    window.show()
    sys.exit(app.exec_())
