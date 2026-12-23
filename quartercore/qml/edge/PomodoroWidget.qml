// Pomodoro: work and break periods with a ring; start/pause, skip and reset
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    // Counts down here, from the end time Quartercore keeps
    property real now: Date.now()
    onInfoChanged: now = Date.now()
    Timer { interval: 250; repeat: true; running: !!info.running; onTriggered: card.now = Date.now() }
    readonly property int secondsLeft: info.running ? Math.max(0, Math.ceil((info.endsAt - now) / 1000)) : (info.left || 0)
    readonly property color phaseColor: info.phase === "work" ? card.accent : "#4ade80"

    function clock(seconds) {
        var m = Math.floor(seconds / 60), s = seconds % 60
        return m + ":" + (s < 10 ? "0" : "") + s
    }

    RowLayout {
        anchors.fill: parent
        spacing: 12
        Item {
            Layout.fillHeight: true
            Layout.preferredWidth: Math.min(height, card.width * 0.55)
            Layout.maximumWidth: Math.min(height, card.width * 0.55)
            Canvas {
                id: ring
                anchors.fill: parent
                property real part: info.total ? card.secondsLeft / info.total : 0
                onPartChanged: requestPaint()
                onPaint: {
                    var ctx = getContext("2d"), r = Math.min(width, height) / 2 - 8
                    ctx.reset()
                    ctx.lineWidth = 10
                    ctx.strokeStyle = "#18202a"
                    ctx.beginPath(); ctx.arc(width / 2, height / 2, r, 0, 2 * Math.PI); ctx.stroke()
                    ctx.strokeStyle = card.phaseColor
                    ctx.beginPath(); ctx.arc(width / 2, height / 2, r, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * part); ctx.stroke()
                }
            }
            Column {
                anchors.centerIn: parent
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: card.clock(card.secondsLeft)
                    color: card.textColor
                    font.pixelSize: card.unit * 2
                    font.bold: true
                }
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: info.phase === "work" ? qsTr("Work") : info.phase === "long" ? qsTr("Long break") : qsTr("Break")
                    color: card.phaseColor
                    font.pixelSize: card.unit * 0.85
                }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 8
            Label {
                text: qsTr("Round %1 of %2").arg(info.round || 1).arg(info.rounds || 4)
                color: card.subTextColor
                font.pixelSize: card.unit * 0.85
            }
            Repeater {
                model: [
                    { "label": info.running ? qsTr("Pause") : qsTr("Start"), "act": "toggle" },
                    { "label": qsTr("Skip"), "act": "skip" },
                    { "label": qsTr("Reset"), "act": "reset" }
                ]
                delegate: Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.maximumHeight: card.unit * 2.4
                    radius: 8
                    color: touch.pressed ? card.accent : "#18202a"
                    border.color: "#2a3442"
                    Label {
                        anchors.centerIn: parent
                        text: modelData.label
                        color: card.textColor
                        font.pixelSize: card.unit * 0.9
                        font.bold: modelData.act === "toggle"
                    }
                    MouseArea {
                        id: touch
                        anchors.fill: parent
                        onClicked: modelData.act === "toggle" ? edge.pomodoroToggle()
                                 : modelData.act === "skip" ? edge.pomodoroSkip() : edge.pomodoroReset()
                    }
                }
            }
        }
    }
}
