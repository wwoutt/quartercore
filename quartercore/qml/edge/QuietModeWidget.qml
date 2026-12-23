// Quiet mode: one tap puts every fan and pump on the quiet profile, another tap back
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
        text: info.reason === "noDevices" ? qsTr("No fans or pumps found")
            : info.reason === "loading" ? "" : qsTr("Fan control needs OpenLinkHub")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    Rectangle {
        visible: !!info.available
        anchors.fill: parent
        radius: 12
        color: info.quiet ? card.accent : touch.pressed ? "#243040" : "#18202a"
        border.color: card.accent
        border.width: 3

        ColumnLayout {
            anchors.centerIn: parent
            width: parent.width - 20
            spacing: 4
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: info.quiet ? qsTr("Quiet") : qsTr("Quiet mode off")
                color: info.quiet ? "#07090c" : card.textColor
                font.pixelSize: card.unit * 1.8
                font.bold: true
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: info.quiet ? qsTr("Tap for %1").arg(info.normalProfile || "")
                                 : qsTr("Now %1 · tap for %2").arg(info.current || "–").arg(info.quietProfile || "")
                color: info.quiet ? "#07090c" : card.subTextColor
                font.pixelSize: card.unit * 0.9
            }
        }
        MouseArea {
            id: touch
            anchors.fill: parent
            onClicked: edge.toggleQuietMode()
        }
    }
}
