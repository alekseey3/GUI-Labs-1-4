from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot


class RatingField(QObject):
    """Объект-посредник: сигнал поля передаёт оценку в общей шкале 0–10."""
    mySignal = pyqtSignal(float)

    def __init__(self, field, maximum, parent=None):
        super().__init__(parent)
        self.field = field
        self.maximum = maximum
        self.field.valueChanged.connect(self.send_rating)

    @pyqtSlot(float)
    def send_rating(self, value):
        self.mySignal.emit(value * 10 / self.maximum)

    @pyqtSlot(float)
    def receive_rating(self, value):
        # Обновление из модели не должно порождать новый сигнал пересчёта.
        previous = self.field.blockSignals(True)
        try:
            self.field.setValue(value * self.maximum / 10)
        finally:
            self.field.blockSignals(previous)
