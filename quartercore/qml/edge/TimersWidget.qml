// Stopwatch with laps, and timers started with one tap; a finished timer blinks until tapped
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    property real now: Date.now()
    onInfoChanged: now = Date.now()
    Timer {
        interval: 100
        repeat: true
        running: !!info.running || (info.timers || []).length > 0
        onTriggered: card.now = Date.now()
    }
    property bool blink: false
    Timer { interval: 500; repeat: true; running: (info.timers || []).some(t => t.ringing); onTriggered: card.blink = !card.blink }

    function watch(ms) {
        var tenths = Math.floor(ms / 100), s = Math.floor(tenths / 10), m = Math.floor(s / 60), h = Math.floor(m / 60)
        var text = (m % 60 < 10 && h ? "0" : "") + (m % 60) + ":" + (s % 60 < 10 ? "0" : "") + (s % 60) + "." + (tenths % 10)
        return h ? h + ":" + text : text
    }
    function countdown(ms) {
        var s = Math.max(0, Math.ceil(ms / 1000)), m = Math.floor(s / 60)
        return (m >= 60 ? Math.floor(m / 60) + ":" + (m % 60 < 10 ? "0" : "") + (m % 60) : m) + ":" + (s % 60 < 10 ? "0" : "") + (s % 60)
    }
    readonly property real stopwatch: (info.elapsed || 0) + (info.running ? now - info.startedAt : 0)

    component Button2: Rectangle {
        property string label
        signal tapped
        Layout.fillWidth: true
        Layout.preferredHeight: card.unit * 2
        radius: 8
        color: area.pressed ? card.accent : "#18202a"
        border.color: "#2a3442"
        Label {
            anchors.centerIn: parent
            text: parent.label
            color: card.textColor
            font.pixelSize: card.unit * 0.85
        }
        MouseArea { id: area; anchors.fill: parent; onClicked: parent.tapped() }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 12
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Label {
                Layout.fillWidth: true
                text: card.watch(card.stopwatch)
                color: card.textColor
                font.pixelSize: card.unit * 2
                font.bold: true
                font.family: "monospace"
            }
            RowLayout {
                Layout.fillWidth: true
                Button2 { label: info.running ? qsTr("Stop") : qsTr("Start"); onTapped: edge.stopwatchToggle() }
                Button2 { label: info.running ? qsTr("Lap") : qsTr("Reset"); onTapped: info.running ? edge.stopwatchLap() : edge.stopwatchReset() }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: info.laps || []
                delegate: Label {
                    text: qsTr("Lap %1").arg((info.laps || []).length - index) + "   " + card.watch(modelData)
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.75
                }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Flow {
                Layout.fillWidth: true
                spacing: 6
                Repeater {
                    model: info.presets || []
                    delegate: Rectangle {
                        width: card.unit * 3.2
                        height: card.unit * 1.8
                        radius: 8
                        color: presetTouch.pressed ? card.accent : "#18202a"
                        border.color: card.accent
                        Label {
                            anchors.centerIn: parent
                            text: qsTr("%1 min").arg(modelData)
                            color: card.textColor
                            font.pixelSize: card.unit * 0.8
                        }
                        MouseArea { id: presetTouch; anchors.fill: parent; onClicked: edge.addTimer(modelData) }
                    }
                }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 4
                model: info.timers || []
                delegate: Rectangle {
                    width: ListView.view.width
                    height: card.unit * 1.8
                    radius: 6
                    color: modelData.ringing && card.blink ? card.accent : "#18202a"
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 8
                        anchors.rightMargin: 8
                        Label {
                            Layout.fillWidth: true
                            text: modelData.ringing ? qsTr("%1 min done!").arg(modelData.minutes)
                                                    : card.countdown(modelData.endsAt - card.now)
                            color: modelData.ringing && card.blink ? "#07090c" : card.textColor
                            font.pixelSize: card.unit * 0.9
                            font.bold: true
                        }
                        Label {
                            text: "✕"
                            color: card.subTextColor
                            font.pixelSize: card.unit * 0.9
                        }
                    }
                    MouseArea { anchors.fill: parent; onClicked: edge.removeTimer(modelData.id) }
                }
            }
        }
    }
}
