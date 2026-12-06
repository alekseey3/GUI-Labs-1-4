from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot


class Data(QObject):
    """Общие данные для всех трёх представлений рейтинга."""
    mySignal = pyqtSignal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.myData = 8.6

    def getData(self):
        return self.myData

    @pyqtSlot(float)
    def setData(self, value):
        self.myData = max(0.0, min(10.0, value))
        self.mySignal.emit(self.myData)
