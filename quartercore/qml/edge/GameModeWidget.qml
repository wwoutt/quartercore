// Game mode: one tap for Do Not Disturb, the performance profile and (if chosen) a fan profile; another tap back
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: qsTr("Game mode needs a notification service or power profiles")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    Rectangle {
        visible: !!info.available
        anchors.fill: parent
        radius: 12
        color: info.on ? card.accent : touch.pressed ? "#243040" : "#18202a"
        border.color: card.accent
        border.width: 3

        ColumnLayout {
            anchors.centerIn: parent
            width: parent.width - 20
            spacing: 4
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: "🎮"
                font.pixelSize: card.unit * 2.2
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: info.on ? qsTr("Game mode on") : qsTr("Game mode off")
                color: info.on ? "#07090c" : card.textColor
                font.pixelSize: card.unit * 1.4
                font.bold: true
            }
            Label {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: {
                    var parts = []
                    var p = info.parts || []
                    if (p.indexOf("dnd") >= 0) parts.push(qsTr("no notifications"))
                    if (p.indexOf("power") >= 0) parts.push(qsTr("performance"))
                    if (p.indexOf("fans") >= 0) parts.push(qsTr("fans %1").arg(info.fanProfile || ""))
                    return parts.join(" · ")
                }
                color: info.on ? "#07090c" : card.subTextColor
                font.pixelSize: card.unit * 0.8
            }
        }
        MouseArea {
            id: touch
            anchors.fill: parent
            onClicked: edge.toggleGameMode()
        }
    }
}
