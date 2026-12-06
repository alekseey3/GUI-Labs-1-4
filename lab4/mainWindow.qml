import QtQuick 2.0
import QtQuick.Window 2.3
import "."

Window {
    id: root
    visible: true
    width: 750
    height: 760
    minimumWidth: 620
    minimumHeight: 600
    title: "КиноПолка | ЛР 4 — редактор постеров"
    color: "#0f1115"
    property bool closeRequested: false
    property bool closeReady: false

    // Не закрываем окно, пока Canvas не закончит рисование и сохранение.
    onClosing: {
        if (closeReady) {
            close.accepted = true
        } else {
            close.accepted = false
            if (!closeRequested) {
                closeRequested = true
                _backend.stopAutosave()
                canvas.tryClose()
            }
        }
    }
    Timer {
        id: closeTimer
        interval: 1
        repeat: false
        onTriggered: root.close()
    }

    // Кнопки команд. Компоненты Square и Circle сохранены из каркаса.
    Rectangle {
        id: topbar
        width: parent.width
        height: 85
        color: "#151a22"
        Text {
            text: "КиноПолка / Редактор постеров"
            color: "#f5c542"
            font.pixelSize: 22
            font.bold: true
            anchors.top: parent.top
            anchors.topMargin: 8
            anchors.horizontalCenter: parent.horizontalCenter
        }
        Row {
            spacing: 10
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 8
            anchors.horizontalCenter: parent.horizontalCenter
            Repeater {
                model: ["Новый", "Открыть", "Сохранить"]
                Rectangle {
                    width: 130
                    height: 32
                    radius: 5
                    color: index === 2 ? "#f5c542" : "#242830"
                    border.color: "#414650"
                    Text {
                        anchors.centerIn: parent
                        text: modelData
                        color: index === 2 ? "#101218" : "#eaeaea"
                    }
                    MouseArea {
                        anchors.fill: parent
                        enabled: !root.closeRequested && canvas.initialized
                        onClicked: {
                            if (index === 0) {
                                canvas.newPoster()
                            } else if (index === 1) {
                                var url = _backend.openImage()
                                if (url !== "") canvas.openPoster(url)
                            } else {
                                var path = _backend.saveImage()
                                if (path !== "") canvas.savePoster(path)
                            }
                        }
                    }
                }
            }
        }
    }

    Rectangle {
        id: tools
        anchors.top: topbar.bottom
        width: parent.width
        height: 125
        color: "#151a22"
        property color paintColor: "#33B5E5"
        property int thickness: 1
        property int spacing: 5
        Column {
            spacing: tools.spacing
            anchors.centerIn: parent
            Row {
                spacing: tools.spacing
                anchors.horizontalCenter: parent.horizontalCenter
                Repeater {
                    model: ["#33B5E5", "#99CC00", "#FFBB33", "#FF4444"]
                    Square {
                        width: 65
                        active: tools.paintColor === color
                        color: modelData
                        onClicked: tools.paintColor = color
                    }
                }
            }
            Row {
                spacing: tools.spacing
                anchors.horizontalCenter: parent.horizontalCenter
                Repeater {
                    model: [1, 2, 3, 4, 5]
                    Circle {
                        active: tools.thickness === thickness
                        thickness: modelData
                        text: thickness
                        onClicked: tools.thickness = thickness
                    }
                }
            }
        }
    }

    Rectangle {
        id: workspace
        anchors.top: tools.bottom
        anchors.bottom: footer.top
        width: parent.width
        color: "#242830"
        // Внутренний холст 360x540, а Scale меняет только его отображение.
        // Поэтому размер сохраняемого PNG не зависит от размера окна.
        Item {
            width: canvas.width * factor
            height: canvas.height * factor
            anchors.centerIn: parent
            property real factor: Math.min(1, (workspace.width - 20) / canvas.width,
                                             (workspace.height - 20) / canvas.height)
            Canvas {
                id: canvas
                width: 360
                height: 540
                scale: parent.factor
                transformOrigin: Item.TopLeft
                renderTarget: Canvas.Image
                property real lastX: 0
                property real lastY: 0
                property color color: tools.paintColor
                property var strokes: []
                property string backgroundUrl: ""
                property string pendingUrl: ""
                property bool paintPending: true
                property var pendingSaves: []
                property bool initialized: false
                property bool restoring: false
                property bool restoreFailed: false

                // Загружаем последний PNG только один раз, когда Canvas готов.
                function initialize() {
                    if (!available || initialized) return
                    initialized = true
                    var url = _backend.restoreImage()
                    if (url !== "") openPoster(url, true)
                    else redraw()
                }
                Component.onCompleted: initialize()
                onAvailableChanged: {
                    if (available) {
                        initialize()
                        if (root.closeRequested) tryClose()
                    }
                }

                function redraw() {
                    paintPending = true
                    requestPaint()
                }
                function newPoster() {
                    if (pendingUrl !== "") unloadImage(pendingUrl)
                    if (backgroundUrl !== "") unloadImage(backgroundUrl)
                    pendingUrl = ""
                    backgroundUrl = ""
                    strokes = []
                    restoring = false
                    restoreFailed = false
                    redraw()
                    _backend.reportStatus("Новый постер")
                }
                function openPoster(url, restore) {
                    restoring = (restore === true)
                    if (pendingUrl !== "" && pendingUrl !== url && pendingUrl !== backgroundUrl)
                        unloadImage(pendingUrl)
                    pendingUrl = url
                    loadImage(url)
                    if (isImageLoaded(url)) finishLoading()
                    else _backend.reportStatus("Загрузка изображения…")
                }
                function finishLoading() {
                    if (pendingUrl === "" || !isImageLoaded(pendingUrl)) return
                    if (backgroundUrl !== "" && backgroundUrl !== pendingUrl) unloadImage(backgroundUrl)
                    backgroundUrl = pendingUrl
                    pendingUrl = ""
                    strokes = []
                    var wasRestoring = restoring
                    restoring = false
                    restoreFailed = false
                    redraw()
                    _backend.reportStatus(wasRestoring ? "Последний постер восстановлен" : "Постер загружен")
                }
                onImageLoaded: finishLoading()
                // При ошибке загрузки не блокируем дальнейшее рисование/сохранение.
                Timer {
                    interval: 500
                    repeat: true
                    running: canvas.pendingUrl !== ""
                    onTriggered: {
                        if (canvas.isImageError(canvas.pendingUrl)) {
                            canvas.unloadImage(canvas.pendingUrl)
                            canvas.pendingUrl = ""
                            if (canvas.restoring) {
                                canvas.restoreFailed = true
                                canvas.restoring = false
                                _backend.reportStatus("Не удалось восстановить постер. Старый PNG сохранён.")
                            } else {
                                _backend.reportStatus("Ошибка загрузки изображения")
                            }
                            if (root.closeRequested) canvas.tryClose()
                        } else if (canvas.isImageLoaded(canvas.pendingUrl)) canvas.finishLoading()
                    }
                }
                function savePoster(path) {
                    if (!initialized || !available || pendingUrl !== "") return
                    // Не затираем не загрузившийся автосохранённый файл пустым холстом.
                    if (restoreFailed && _backend.isAutosave(path)) return
                    if (paintPending) {
                        // Ждём окончания отрисовки, иначе возможно сохранение предыдущего кадра.
                        if (pendingSaves.indexOf(path) === -1) pendingSaves.push(path)
                        requestPaint()
                        return
                    }
                    performSave(path)
                }
                function performSave(path) {
                    // Для autosave сначала записываем временный PNG, затем заменяем старый.
                    var target = _backend.saveTarget(path)
                    return _backend.finishSave(path, save(target))
                }
                function tryClose() {
                    if (!root.closeRequested || root.closeReady) return
                    if (!initialized || !available || pendingUrl !== "") return
                    if (paintPending) {
                        requestPaint()
                        return
                    }
                    // Если восстановление не удалось и пользователь ничего не менял,
                    // оставляем прежний файл нетронутым.
                    if (restoreFailed || performSave(_backend.autosavePath()) ||
                            _backend.confirmCloseWithoutSave()) {
                        root.closeReady = true
                        closeTimer.start()
                    } else {
                        root.closeRequested = false
                        _backend.startAutosave()
                    }
                }
                onPaint: {
                    var ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    ctx.fillStyle = "white"
                    ctx.fillRect(0, 0, width, height)
                    if (backgroundUrl !== "" && isImageLoaded(backgroundUrl)) {
                        // Растягивание до размера холста: постер имеет единый формат 2:3.
                        ctx.drawImage(backgroundUrl, 0, 0, width, height)
                    }
                    ctx.lineCap = "round"
                    ctx.lineJoin = "round"
                    for (var i = 0; i < strokes.length; ++i) {
                        var s = strokes[i]
                        ctx.strokeStyle = s.color
                        ctx.fillStyle = s.color
                        ctx.lineWidth = s.thickness
                        ctx.beginPath()
                        if (s.x1 === s.x2 && s.y1 === s.y2) {
                            ctx.arc(s.x1, s.y1, s.thickness / 2, 0, Math.PI * 2)
                            ctx.fill()
                        } else {
                            ctx.moveTo(s.x1, s.y1)
                            ctx.lineTo(s.x2, s.y2)
                            ctx.stroke()
                        }
                    }
                }
                onPainted: {
                    paintPending = false
                    var paths = pendingSaves
                    pendingSaves = []
                    for (var i = 0; i < paths.length; ++i) savePoster(paths[i])
                    if (root.closeRequested) tryClose()
                }
                MouseArea {
                    id: paint_area
                    anchors.fill: parent
                    enabled: canvas.initialized && canvas.pendingUrl === "" && !root.closeRequested
                    onPressed: {
                        canvas.restoreFailed = false
                        canvas.lastX = mouseX
                        canvas.lastY = mouseY
                        canvas.strokes.push({x1: mouseX, y1: mouseY, x2: mouseX, y2: mouseY,
                            color: tools.paintColor.toString(), thickness: tools.thickness})
                        canvas.redraw()
                    }
                    onPositionChanged: {
                        if (!pressed) return
                        canvas.strokes.push({x1: canvas.lastX, y1: canvas.lastY,
                            x2: mouseX, y2: mouseY, color: tools.paintColor.toString(),
                            thickness: tools.thickness})
                        canvas.lastX = mouseX
                        canvas.lastY = mouseY
                        canvas.redraw()
                    }
                }
                Connections {
                    target: _backend
                    onSaveRequested: canvas.savePoster(filename)
                }
            }
        }
    }
    Rectangle {
        id: footer
        width: parent.width
        height: 48
        anchors.bottom: parent.bottom
        color: "#151a22"
        Column {
            anchors.centerIn: parent
            spacing: 3
            Text {
                text: "Автосохранение каждые 5 секунд • autosave.png"
                color: "#f5c542"
                anchors.horizontalCenter: parent.horizontalCenter
            }
            Text {
                id: statusText
                text: "Холст 360 × 540 · Рисуйте мышью"
                color: "#a7abb5"
                anchors.horizontalCenter: parent.horizontalCenter
            }
        }
        Connections {
            target: _backend
            onStatusChanged: statusText.text = message
        }
    }
}
