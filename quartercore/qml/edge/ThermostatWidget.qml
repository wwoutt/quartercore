// Thermostat: the temperature now, the target with big minus and plus buttons, and the modes
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// Taps change the target here at once; it goes to Home Assistant a second after the last tap,
// so five taps are one change.

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || (info.name || "")

    property real pending: NaN
    readonly property real shownTarget: isNaN(pending) ? (info.target || 0) : pending

    function change(direction) {
        const step = info.step || 0.5
        const next = Math.max(info.min, Math.min(info.max, Math.round((shownTarget + direction * step) / step) * step))
        pending = next
        sendLater.restart()
    }
    function figure(v) { return v === null || v === undefined ? "–" : Number(v).toLocaleString(Qt.locale(), "f", 1) }
    function modeText(m) {
        return m === "off" ? qsTr("Off") : m === "heat" ? qsTr("Heat") : m === "cool" ? qsTr("Cool")
             : m === "auto" ? qsTr("Auto") : m === "heat_cool" ? qsTr("Heat/cool") : m === "dry" ? qsTr("Dry")
             : m === "fan_only" ? qsTr("Fan") : m
    }

    Timer {
        id: sendLater
        interval: 1000
        onTriggered: edge.haSetTemperature(info.entity, card.pending)
    }
    Connections {
        target: card
        function onInfoChanged() {
            if (!sendLater.running && Math.abs((info.target || 0) - card.pending) < 0.01) card.pending = NaN
        }
    }
    Timer { interval: 8000; running: !isNaN(card.pending) && !sendLater.running; onTriggered: card.pending = NaN }

    HaNotice {
        info: card.info
        unit: card.unit
        notSetText: qsTr("Choose the thermostat (climate.…) in the settings of the widget")
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 10
            Rectangle {
                Layout.preferredWidth: Math.min(parent.height, card.unit * 4)
                Layout.preferredHeight: Layout.preferredWidth
                radius: width / 2
                color: minus.pressed ? card.accent : "#18202a"
                border.color: "#2a3442"
                visible: info.target !== null && info.target !== undefined
                Label { anchors.centerIn: parent; text: "−"; color: card.textColor; font.pixelSize: card.unit * 2; font.bold: true }
                MouseArea { id: minus; anchors.fill: parent; onClicked: card.change(-1) }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Label {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    text: info.target !== null && info.target !== undefined ? card.figure(card.shownTarget) + info.unit
                        : card.figure(info.low) + " – " + card.figure(info.high) + info.unit
                    color: isNaN(card.pending) ? card.accent : card.textColor
                    font.pixelSize: card.unit * 2.4
                    font.bold: true
                    fontSizeMode: Text.HorizontalFit
                    minimumPixelSize: card.unit
                }
                Label {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    text: [qsTr("now %1").arg(card.figure(info.current) + info.unit),
                           info.humidity ? info.humidity + " %" : "",
                           info.action === "heating" ? qsTr("heating") : info.action === "cooling" ? qsTr("cooling") : ""]
                          .filter(t => t).join("  ·  ")
                    color: info.action === "heating" ? "#fb923c" : info.action === "cooling" ? "#38bdf8" : card.subTextColor
                    font.pixelSize: card.unit * 0.8
                }
            }
            Rectangle {
                Layout.preferredWidth: Math.min(parent.height, card.unit * 4)
                Layout.preferredHeight: Layout.preferredWidth
                radius: width / 2
                color: plus.pressed ? card.accent : "#18202a"
                border.color: "#2a3442"
                visible: info.target !== null && info.target !== undefined
                Label { anchors.centerIn: parent; text: "+"; color: card.textColor; font.pixelSize: card.unit * 2; font.bold: true }
                MouseArea { id: plus; anchors.fill: parent; onClicked: card.change(1) }
            }
        }

        RowLayout {
            visible: (info.modes || []).length > 1
            Layout.fillWidth: true
            spacing: 6
            Repeater {
                model: info.modes || []
                delegate: Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: card.unit * 1.8
                    radius: 8
                    color: modelData === info.mode ? card.accent : modeTouch.pressed ? "#243040" : "#18202a"
                    Label {
                        anchors.centerIn: parent
                        text: card.modeText(modelData)
                        color: modelData === info.mode ? "#07090c" : card.textColor
                        font.pixelSize: card.unit * 0.75
                        font.bold: modelData === info.mode
                    }
                    MouseArea { id: modeTouch; anchors.fill: parent; onClicked: edge.haSetMode(info.entity, modelData) }
                }
            }
        }
    }
}
