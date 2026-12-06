import sys
from pathlib import Path
from PyQt5.QtCore import QUrl, QObject, QTimer, pyqtSignal, pyqtSlot
from PyQt5.QtWidgets import QApplication, QFileDialog, QMessageBox
from PyQt5.QtQml import QQmlApplicationEngine

HERE = Path(__file__).resolve().parent
POSTERS = HERE


class Interface(QObject):
    # Python управляет таймером; QML сохраняет непосредственно Canvas.
    saveRequested = pyqtSignal(str, arguments=['filename'])
    statusChanged = pyqtSignal(str, arguments=['message'])

    def __init__(self):
        super().__init__()
        POSTERS.mkdir(exist_ok=True)
        self.autosave_path = str(POSTERS / 'autosave.png')
        self.timer = QTimer(self)
        self.timer.setInterval(5000)
        self.timer.timeout.connect(self.autosave)

    @pyqtSlot()
    def autosave(self):
        self.saveRequested.emit(self.autosave_path)

    @pyqtSlot(result=str)
    def autosavePath(self):
        return self.autosave_path

    @pyqtSlot(result=str)
    def restoreImage(self):
        # При запуске возвращаем адрес последнего сохранённого рисунка.
        path = Path(self.autosave_path)
        return QUrl.fromLocalFile(str(path)).toString() if path.is_file() else ''

    @pyqtSlot()
    def stopAutosave(self):
        self.timer.stop()

    @pyqtSlot()
    def startAutosave(self):
        self.timer.start()

    @pyqtSlot(str, result=bool)
    def isAutosave(self, filename):
        return Path(filename).resolve() == Path(self.autosave_path).resolve()

    @pyqtSlot(str, result=str)
    def saveTarget(self, filename):
        if self.isAutosave(filename):
            return str(Path(self.autosave_path).with_name('.autosave.tmp.png'))
        return filename

    @pyqtSlot(str, bool, result=bool)
    def finishSave(self, filename, success):
        # Не заменяем последнее сохранение, пока новый PNG не записан успешно.
        if self.isAutosave(filename):
            temporary = Path(self.saveTarget(filename))
            if success:
                try:
                    temporary.replace(self.autosave_path)
                except OSError:
                    success = False
            if not success:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
        self.reportSave(filename, success)
        return success

    @pyqtSlot(result=bool)
    def confirmCloseWithoutSave(self):
        answer = QMessageBox.question(
            None, 'Не удалось сохранить постер',
            'Последние изменения не сохранены. Закрыть редактор без сохранения?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        return answer == QMessageBox.Yes

    @pyqtSlot(result=str)
    def openImage(self):
        filename, _ = QFileDialog.getOpenFileName(None, 'Открыть постер', str(POSTERS),
            'Изображения (*.png *.jpg *.jpeg *.webp);;Все файлы (*)')
        return QUrl.fromLocalFile(filename).toString() if filename else ''

    @pyqtSlot(result=str)
    def saveImage(self):
        filename, _ = QFileDialog.getSaveFileName(None, 'Сохранить постер',
            str(POSTERS / 'poster.png'), 'PNG (*.png)')
        if filename and not filename.lower().endswith('.png'):
            filename += '.png'
        return filename

    @pyqtSlot(str, bool)
    def reportSave(self, filename, success):
        if success:
            self.statusChanged.emit('Сохранено: ' + Path(filename).name)
        else:
            self.statusChanged.emit('Не удалось сохранить: ' + Path(filename).name)

    @pyqtSlot(str)
    def reportStatus(self, message):
        self.statusChanged.emit(message)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    interface = Interface()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty('_backend', interface)
    engine.load(QUrl.fromLocalFile(str(HERE / 'mainWindow.qml')))
    if not engine.rootObjects():
        print('Ошибка: Не удалось загрузить QML файл!')
        sys.exit(-1)
    interface.timer.start()
    sys.exit(app.exec_())
