// Microphone level: a live meter of the default microphone (level and peak), with a mute button
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    readonly property real rms: edge.micLevel.rms || 0
    readonly property real peak: edge.micLevel.peak || 0
    property real held: 0
    onPeakChanged: if (peak > held) held = peak
    Timer { interval: 60; repeat: true; running: card.held > 0; onTriggered: card.held = Math.max(0, card.held - 0.01) }

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "noMicrophone" ? qsTr("No microphone found")
            : qsTr("The microphone level needs parec or pw-record (PipeWire or PulseAudio)")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            Label {
                Layout.fillWidth: true
                textFormat: Text.PlainText
                text: info.name || ""
                color: card.textColor
                font.pixelSize: card.unit * 0.8
                elide: Text.ElideRight
            }
            Rectangle {
                Layout.preferredWidth: card.unit * 5
                Layout.preferredHeight: card.unit * 1.8
                radius: 8
                color: info.mute ? "#7f1d1d" : muteTouch.pressed ? "#243040" : "#18202a"
                border.color: info.mute ? "#f87171" : "#2a3442"
                Label {
                    anchors.centerIn: parent
                    text: info.mute ? qsTr("Muted") : qsTr("Mute")
                    color: card.textColor
                    font.pixelSize: card.unit * 0.8
                    font.bold: true
                }
                MouseArea {
                    id: muteTouch
                    anchors.fill: parent
                    enabled: !!info.device
                    onClicked: edge.toggleMute("input", info.device)
                }
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Rectangle {
                id: track
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width
                height: Math.min(parent.height, card.unit * 2.4)
                radius: 8
                color: "#232b36"
                Rectangle {
                    width: parent.width * card.rms
                    height: parent.height
                    radius: 8
                    color: info.mute ? "#6b7280" : card.rms > 0.9 ? "#f87171" : card.rms > 0.75 ? "#fbbf24" : card.accent
                    Behavior on width { NumberAnimation { duration: 50 } }
                }
                Rectangle {
                    visible: card.held > 0.02
                    x: Math.max(0, parent.width * card.held - width)
                    width: 3
                    height: parent.height
                    color: card.textColor
                }
            }
        }

        Label {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: info.mute ? qsTr("The microphone is muted")
                : card.rms > 0.9 ? qsTr("Too loud")
                : card.rms > 0.15 ? qsTr("Sound comes in")
                : qsTr("Quiet")
            color: card.rms > 0.9 ? "#f87171" : card.subTextColor
            font.pixelSize: card.unit * 0.75
        }
    }
}
