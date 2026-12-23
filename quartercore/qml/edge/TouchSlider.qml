// A big slider for the touchscreen (0-100); moved() while dragging, released() at the end
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// value comes from the data and is never written here, so its binding stays; while a
// finger is on it, the slider shows the dragged value instead.

import QtQuick

Item {
    id: slider
    property real value: 0
    property color color: "#38bdf8"
    property real from: 0
    property real to: 100
    signal moved(real value)
    signal released(real value)
    implicitHeight: 48

    property real dragged: 0
    readonly property bool dragging: touch.pressed
    readonly property real shown: dragging ? dragged : value
    readonly property real fraction: Math.max(0, Math.min(1, (shown - from) / (to - from)))

    Rectangle {
        anchors.verticalCenter: parent.verticalCenter
        width: parent.width
        height: 12
        radius: 6
        color: "#232b36"
        Rectangle { width: parent.width * slider.fraction; height: parent.height; radius: 6; color: slider.color }
    }
    Rectangle {
        width: 36; height: 36; radius: 18
        color: "#e6e6e6"
        border.color: slider.color
        border.width: 4
        anchors.verticalCenter: parent.verticalCenter
        x: slider.fraction * (slider.width - width)
    }
    MouseArea {
        id: touch
        anchors.fill: parent
        preventStealing: true
        function at(mx) {
            return Math.round(slider.from + Math.max(0, Math.min(1, (mx - 18) / (width - 36))) * (slider.to - slider.from))
        }
        onPressed: mouse => { slider.dragged = at(mouse.x); slider.moved(slider.dragged) }
        onPositionChanged: mouse => { slider.dragged = at(mouse.x); slider.moved(slider.dragged) }
        onReleased: slider.released(slider.dragged)
    }
}
