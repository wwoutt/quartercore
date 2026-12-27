// A small button on the kiosk: there is an update, a tap installs it
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

Rectangle {
    id: badge
    property alias text: label.text
    property real maximumWidth: 400
    signal pressed()

    width: Math.min(maximumWidth, label.implicitWidth + 28)
    height: 36
    radius: height / 2
    color: touch.pressed ? "#0369a1" : "#0284c7"

    Label {
        id: label
        visible: !appUpdates.busy
        anchors { left: parent.left; right: parent.right; leftMargin: 14; rightMargin: 14; verticalCenter: parent.verticalCenter }
        horizontalAlignment: Text.AlignHCenter
        textFormat: Text.PlainText
        elide: Text.ElideRight
        color: "#ffffff"
        font.pixelSize: 16
        font.bold: true
    }
    BusyIndicator { visible: appUpdates.busy; running: visible; anchors.centerIn: parent; height: 28; width: 28 }
    MouseArea {
        id: touch
        anchors.fill: parent
        enabled: !appUpdates.busy && !appUpdates.checking
        onClicked: badge.pressed()
    }
}
