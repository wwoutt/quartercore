// The kiosk: a fullscreen window (or a normal one) with the widgets on a grid
// Author: wwoutt (2026-11-10), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// Native version of the OpenLinkHub kiosk page with the layout of the fork
// wwoutt/OpenLinkHub. The widgets are in qml/edge/.
// Modified by wwoutt, 2026-12-27: a button when there is an update
// Modified by wwoutt, 2026-12-27: any screen or a window, pages, night mode

// QtWebEngine is imported here first: importing it only in qml/edge (CustomWidget.qml) hangs Qt's type loader
import QtQuick
import QtWebEngine
import QtQuick.Controls
import QtQuick.Window
import "edge"

Window {
    id: win
    title: qsTr("Quartercore XENEON EDGE")
    width: 2560
    height: 720
    color: "#07090c"
    flags: Qt.FramelessWindowHint

    onVisibleChanged: { edge.setActive(visible); kiosk.setShown(visible) }
    Component.onCompleted: { edge.setActive(visible); kiosk.setShown(visible) }

    // Closing the window turns the kiosk off. Later, because quitting Quartercore closes it as well
    Timer { id: turnOff; interval: 400; onTriggered: kiosk.close() }
    onClosing: if (!kiosk.onEdge) turnOff.start()
    Shortcut { sequence: "Escape"; enabled: !kiosk.onEdge; onActivated: kiosk.close() }

    // On a screen the grid fills it; in a window the layout keeps its shape and scales along
    Item {
        id: canvas
        readonly property real shapeW: edge.columns * 2560 / 24
        readonly property real shapeH: edge.rows * 60
        readonly property real zoom: kiosk.windowed ? Math.min(win.width / shapeW, win.height / shapeH) : settings.kioskZoom / 100
        width: kiosk.windowed ? shapeW : win.width / zoom
        height: kiosk.windowed ? shapeH : win.height / zoom
        x: (win.width - width * zoom) / 2
        y: (win.height - height * zoom) / 2
        scale: zoom
        transformOrigin: Item.TopLeft

        readonly property int margin: 6
        readonly property bool paged: edge.pages.length > 1
        readonly property real cellW: width / edge.columns
        readonly property real cellH: (height - (paged ? tabs.height : 0)) / edge.rows

        SwipeView {
            id: view
            objectName: "kioskPages"
            width: parent.width
            height: canvas.cellH * edge.rows
            clip: true
            interactive: canvas.paged
            onCurrentIndexChanged: if (count === edge.pages.length) edge.showPage(currentIndex)

            Repeater {
                model: edge.pages.length
                Item {
                    id: sheet
                    required property int index
                    // Made when it is first shown and kept then, so a note or web page isn't lost
                    property bool opened: SwipeView.isCurrentItem
                    readonly property bool near: Math.abs(view.currentIndex - index) <= 1
                    Connections {
                        target: view
                        function onCurrentIndexChanged() { if (view.currentIndex === sheet.index) sheet.opened = true }
                    }
                    Connections {
                        target: view.contentItem
                        function onMovingChanged() { if (sheet.near) sheet.opened = true }
                    }
                    Component.onCompleted: opened = opened     // no longer follows the current page

                    Repeater {
                        model: sheet.opened ? edge.items.filter(i => i.page === sheet.index) : []
                        delegate: WidgetLoader {
                            required property var modelData
                            widget: modelData
                            visible: sheet.near
                            x: modelData.x * canvas.cellW + canvas.margin
                            y: modelData.y * canvas.cellH + canvas.margin
                            width: modelData.w * canvas.cellW - 2 * canvas.margin
                            height: modelData.h * canvas.cellH - 2 * canvas.margin
                        }
                    }
                }
            }
        }
        Connections {
            target: edge
            function onPageChanged() { view.setCurrentIndex(edge.page) }
        }

        // The pages: swipe, or tap a name
        Row {
            id: tabs
            visible: canvas.paged
            height: 34
            anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
            spacing: 8
            Repeater {
                model: canvas.paged ? edge.pages : []
                Rectangle {
                    required property var modelData
                    required property int index
                    readonly property bool current: edge.page === index
                    y: 3
                    width: Math.max(56, name.implicitWidth + 28)
                    height: 26
                    radius: 13
                    color: current ? "#1e3a4c" : "transparent"
                    border.color: current ? "#38bdf8" : "#2a333f"
                    Label {
                        id: name
                        anchors.centerIn: parent
                        text: parent.modelData.name || String(parent.index + 1)
                        textFormat: Text.PlainText
                        color: parent.current ? "#e6e6e6" : "#a1a1a1"
                        font.pixelSize: 14
                    }
                    MouseArea { anchors.fill: parent; anchors.margins: -4; onClicked: edge.showPage(parent.index) }
                }
            }
        }

        // A new Quartercore brings new versions of all built-in widgets; own widgets have their own badge
        UpdateBadge {
            visible: !!appUpdates.app.version && appUpdates.canInstall
            anchors { right: parent.right; bottom: parent.bottom; margins: 12 }
            text: appUpdates.error !== "" ? appUpdates.error : qsTr("Update to %1").arg(appUpdates.app.version || "")
            maximumWidth: canvas.width / 3
            onPressed: appUpdates.updateAll()
        }

        // Device widgets, batteries and profiles still come from OpenLinkHub
        Label {
            visible: !backend.connected && edge.items.some(i => i.page === edge.page && ["xeneon-device-temp", "xeneon-device-rpm",
                "xeneon-cooling-overview", "xeneon-profile-shortcuts", "xeneon-battery-status"].indexOf(i.template) >= 0)
            anchors { bottom: view.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 4 }
            text: qsTr("Not connected to OpenLinkHub")
            color: "#a1a1a1"
            font.pixelSize: 13
        }
    }

    // Night mode: dark until someone touches the screen; that touch does nothing else
    Rectangle {
        anchors.fill: parent
        z: 100
        color: "black"
        opacity: kiosk.shade
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 600 } }
        MouseArea {
            anchors.fill: parent
            enabled: kiosk.shade > 0
            onPressed: kiosk.wake()
        }
    }
}
