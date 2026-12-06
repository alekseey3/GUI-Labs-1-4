from pathlib import Path
HERE = Path(__file__).resolve().parent

import sys
from pathlib import Path
from PyQt5.QtSql import QSqlDatabase, QSqlQueryModel
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
                             QComboBox, QTabWidget, QTableView, QFileDialog,
                             QVBoxLayout, QHBoxLayout, QAction, QMessageBox, QInputDialog)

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
COLUMNS = ('type', 'name', 'tbl_name', 'rootpage', 'sql')
FILMS_QUERY = '''SELECT f.title AS Фильм, f.release_year AS Год,
    f.duration_min AS Минуты, f.rating AS Рейтинг,
    d.full_name AS Режиссёр,
    CASE WHEN f.rating >= 8.0 THEN 'Хит' ELSE '' END AS Статус
    FROM films AS f JOIN directors AS d ON f.director_id = d.id
    ORDER BY f.title'''


class CatalogWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('КиноПолка | ЛР 3 — каталог фильмов')
        self.resize(1050, 610)
        self.db = QSqlDatabase.addDatabase('QSQLITE', 'kinopolka_catalog')
        menu = self.menuBar().addMenu('Menu')
        open_action = QAction('Set connection', self)
        close_action = QAction('Close connection', self)
        open_action.triggered.connect(self.choose_database)
        close_action.triggered.connect(self.close_connection)
        menu.addAction(open_action)
        menu.addAction(close_action)
        self.close_action = close_action
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(20, 14, 20, 14)
        title = QLabel('КиноПолка / Каталог фильмов')
        title.setObjectName('heading')
        layout.addWidget(title)
        row = QHBoxLayout()
        self.bt1 = QPushButton('Список объектов')
        self.bt1.setObjectName('primary')
        self.columns = QComboBox()
        self.columns.addItem('Выбрать столбец…', None)
        for col in COLUMNS:
            self.columns.addItem(col, col)
        self.bt2 = QPushButton('Режиссёры')
        self.bt3 = QPushButton('Фильмы и рейтинги')
        self.sql_button = QPushButton('SQL-запрос…')
        for widget in (self.bt1, self.columns, self.bt2, self.bt3, self.sql_button):
            row.addWidget(widget)
        layout.addLayout(row)
        self.tabs = QTabWidget()
        self.views = []
        self.models = []
        for name in ('Tab1 | Структура', 'Tab2 | Объекты', 'Tab3 | Столбец',
                     'Tab4 | Режиссёры', 'Tab5 | Фильмы'):
            view = QTableView()
            view.setAlternatingRowColors(True)
            view.setSelectionBehavior(QTableView.SelectRows)
            model = QSqlQueryModel(self)
            view.setModel(model)
            self.tabs.addTab(view, name)
            self.views.append(view)
            self.models.append(model)
        layout.addWidget(self.tabs, 1)
        self.bt1.clicked.connect(lambda: self.query(1, 'SELECT name FROM sqlite_master'))
        self.columns.currentIndexChanged.connect(self.select_column)
        self.bt2.clicked.connect(lambda: self.query(3, 'SELECT * FROM directors'))
        self.bt3.clicked.connect(lambda: self.query(4, FILMS_QUERY))
        self.sql_button.clicked.connect(self.custom_query)
        self.set_connected(False)
        self.statusBar().showMessage('Выберите Menu → Set connection')

    def set_connected(self, connected):
        for widget in (self.bt1, self.columns, self.bt2, self.bt3, self.sql_button, self.close_action):
            widget.setEnabled(connected)

    def choose_database(self):
        filename, _ = QFileDialog.getOpenFileName(self, 'Выберите базу SQLite',
            str(HERE), 'SQLite (*.sqlite *.sqlite3 *.db);;Все файлы (*)')
        if filename:
            self.open_database(filename)

    def open_database(self, filename):
        self.close_connection()
        # SQLite по умолчанию создаёт отсутствующий файл — не допускаем этого.
        if not Path(filename).is_file():
            QMessageBox.warning(self, 'Ошибка', 'Файл базы данных не найден.')
            return False
        self.db.setDatabaseName(str(filename))
        self.db.setConnectOptions('QSQLITE_OPEN_READONLY')
        if not self.db.open():
            QMessageBox.warning(self, 'Ошибка подключения', self.db.lastError().text())
            return False
        if not self.query(0, 'SELECT * FROM sqlite_master'):
            self.close_connection()
            return False
        self.set_connected(True)
        self.statusBar().showMessage(f'Подключено: {Path(filename).name} (чтение)')
        return True

    def query(self, index, sql):
        if not self.db.isOpen():
            return False
        model = self.models[index]
        model.setQuery(sql, self.db)
        if model.lastError().isValid():
            error = model.lastError().text()
            model.clear()
            QMessageBox.warning(self, 'Ошибка SQL', error)
            return False
        self.views[index].resizeColumnsToContents()
        header = self.views[index].horizontalHeader()
        for col in range(model.columnCount()):
            if header.sectionSize(col) > 400:
                header.resizeSection(col, 400)
        self.tabs.setCurrentIndex(index)
        return True

    def select_column(self, index):
        column = self.columns.itemData(index)
        if column in COLUMNS:
            self.query(2, f'SELECT "{column}" FROM sqlite_master')

    def custom_query(self):
        sql, ok = QInputDialog.getMultiLineText(self, 'SQL-запрос (только чтение)',
            'Введите SELECT-запрос:', 'SELECT * FROM films')
        if not ok or not sql.strip():
            return
        if not sql.lstrip().upper().startswith(('SELECT ', 'SELECT\n', 'WITH ', 'WITH\n')):
            QMessageBox.information(self, 'SQL', 'Разрешены запросы SELECT и WITH.')
            return
        # Дополнительный результат в отдельном модальном окне: пять вкладок сохраняются.
        from PyQt5.QtWidgets import QDialog
        dialog = QDialog(self)
        dialog.setWindowTitle('Результат SQL-запроса')
        dialog.resize(850, 420)
        layout = QVBoxLayout(dialog)
        view = QTableView(dialog)
        model = QSqlQueryModel(dialog)
        model.setQuery(sql, self.db)
        if model.lastError().isValid():
            QMessageBox.warning(self, 'Ошибка SQL', model.lastError().text())
            model.clear()
            return
        view.setModel(model)
        view.resizeColumnsToContents()
        layout.addWidget(view)
        close = QPushButton('Закрыть')
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec_()
        model.clear()

    def close_connection(self):
        for model in self.models:
            model.clear()
        self.db.close()
        self.columns.blockSignals(True)
        self.columns.setCurrentIndex(0)
        self.columns.blockSignals(False)
        self.tabs.setCurrentIndex(0)
        self.set_connected(False)
        self.statusBar().showMessage('Соединение закрыто')

    def closeEvent(self, event):
        self.close_connection()
        name = self.db.connectionName()
        self.db = QSqlDatabase()
        QSqlDatabase.removeDatabase(name)
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = CatalogWindow()
    window.show()
    sys.exit(app.exec_())
