// Microphone: big and red when the default microphone is muted; a tap mutes or unmutes it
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
        text: qsTr("No microphone found (PipeWire or PulseAudio)")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    Rectangle {
        visible: !!info.available
        anchors.fill: parent
        radius: 12
        color: info.muted ? "#7f1d1d" : touch.pressed ? "#243040" : "#18202a"
        border.color: info.muted ? "#f87171" : card.accent
        border.width: 3

        ColumnLayout {
            anchors.centerIn: parent
            width: parent.width - 20
            spacing: 4
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: info.muted ? "🔇" : "🎙"
                font.pixelSize: Math.min(card.unit * 4, parent.width / 3)
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: info.muted ? qsTr("Muted") : qsTr("Live")
                color: info.muted ? "#fecaca" : card.accent
                font.pixelSize: card.unit * 1.6
                font.bold: true
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: info.muted ? qsTr("Tap to unmute") : qsTr("Volume %1 · tap to mute").arg(info.volume || "")
                color: card.subTextColor
                font.pixelSize: card.unit * 0.85
            }
        }
        MouseArea {
            id: touch
            anchors.fill: parent
            onClicked: edge.toggleMicrophone(settings.microphone || "")
        }
    }
}
