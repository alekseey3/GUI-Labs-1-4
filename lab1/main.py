from pathlib import Path
HERE = Path(__file__).resolve().parent

import sys
from pathlib import Path
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QPixmap, QKeySequence
from PyQt5.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                             QVBoxLayout, QHBoxLayout, QFileDialog, QMessageBox, QShortcut, QSizePolicy)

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


class PosterWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('КиноПолка | ЛР 1 — просмотр постеров')
        self.setFixedSize(640, 620)
        self.poster = QPixmap()
        self.preview = False
        self.drag_position = None
        self.normal_position = QPoint()
        self.layout_main = QVBoxLayout(self)
        self.layout_main.setContentsMargins(24, 20, 24, 20)
        self.heading = QLabel('КиноПолка / Постеры')
        self.heading.setObjectName('heading')
        self.label = QLabel('Постер не загружен\nВыберите изображение фильма')
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setMinimumSize(1, 1)
        self.label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.label.setStyleSheet('background: #151a22; color: #a7abb5; border-radius: 8px;')
        self.info = QLabel('PNG, JPEG, WebP · Esc — выход из предпросмотра')
        self.info.setObjectName('muted')
        self.load_button = QPushButton('Загрузить постер')
        self.load_button.setObjectName('primary')
        self.preview_button = QPushButton('Предпросмотр')
        self.preview_button.setEnabled(False)
        self.load_button.clicked.connect(self.choose_poster)
        self.preview_button.clicked.connect(self.toggle_preview)
        self.buttons = QWidget()
        row = QHBoxLayout(self.buttons)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.load_button)
        row.addWidget(self.preview_button)
        self.layout_main.addWidget(self.heading)
        self.layout_main.addWidget(self.label, 1)
        self.layout_main.addWidget(self.info)
        self.layout_main.addWidget(self.buttons)
        self.escape = QShortcut(QKeySequence('Esc'), self)
        self.escape.activated.connect(self.exit_preview)
        self.label.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def choose_poster(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, 'Выберите постер', str(HERE),
            'Изображения (*.png *.jpg *.jpeg *.webp);;Все файлы (*)')
        if filename:
            self.load_poster(filename)

    def load_poster(self, filename):
        pixmap = QPixmap(str(filename))
        if pixmap.isNull():
            QMessageBox.warning(self, 'Ошибка', 'Не удалось открыть изображение.')
            return False
        self.poster = pixmap
        self.info.setText(Path(filename).name + ' · Esc — выход из предпросмотра')
        self.preview_button.setEnabled(True)
        self.update_poster()
        return True

    def update_poster(self):
        if hasattr(self, 'label') and not self.poster.isNull():
            self.label.setPixmap(self.poster.scaled(
                self.label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_poster()

    def toggle_preview(self):
        if self.preview:
            self.exit_preview()
            return
        if self.poster.isNull():
            return
        mask = QPixmap(str(HERE / 'window_mask.png'))
        if mask.isNull():
            QMessageBox.warning(self, 'Ошибка', 'Не найден window_mask.png')
            return
        self.normal_position = self.pos()
        self.preview = True
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.heading.hide()
        self.info.hide()
        self.buttons.hide()
        self.layout_main.setContentsMargins(0, 0, 0, 0)
        self.label.setToolTip('Esc или двойной щелчок — обычное окно')
        self.setFixedSize(mask.size())
        self.setMask(mask.mask())  # Фактическое изменение формы окна по альфа-каналу PNG
        self.move(self.normal_position)
        self.show()
        self.layout_main.activate()
        self.update_poster()

    def exit_preview(self):
        if not self.preview:
            return
        self.preview = False
        self.clearMask()
        self.setWindowFlag(Qt.FramelessWindowHint, False)
        self.setFixedSize(640, 620)
        self.layout_main.setContentsMargins(24, 20, 24, 20)
        self.heading.show()
        self.info.show()
        self.buttons.show()
        self.move(self.normal_position)
        self.show()
        self.layout_main.activate()
        self.update_poster()

    def mousePressEvent(self, event):
        if self.preview and event.button() == Qt.LeftButton:
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self.preview and self.drag_position is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPos() - self.drag_position)

    def mouseReleaseEvent(self, event):
        self.drag_position = None

    def mouseDoubleClickEvent(self, event):
        if self.preview:
            self.exit_preview()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = PosterWindow()
    window.show()
    sys.exit(app.exec_())
