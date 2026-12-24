// Appliances: how long the washing machine, dishwasher or dryer still runs, from Home Assistant
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    function timeLeft(m) {
        if (m === null || m === undefined) return ""
        return m >= 60 ? qsTr("%1 h %2 min").arg(Math.floor(m / 60)).arg(m % 60) : qsTr("%1 min").arg(m)
    }

    HaNotice {
        info: card.info
        unit: card.unit
        notSetText: qsTr("Choose the remaining-time or status sensors of your machines in the settings of the widget")
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        Repeater {
            model: info.appliances || []
            delegate: Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: card.unit * 2.8
                Layout.maximumHeight: card.unit * 4
                radius: 10
                color: modelData.running ? Qt.darker(card.accent, 3) : "#18202a"
                border.color: modelData.running ? card.accent : modelData.done ? "#4ade80" : "#2a3442"
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 10
                    Label {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        text: modelData.name
                        color: card.textColor
                        font.pixelSize: card.unit * 0.9
                        font.bold: true
                        elide: Text.ElideRight
                    }
                    Column {
                        Label {
                            anchors.right: parent.right
                            text: modelData.running ? (modelData.minutesLeft !== null ? card.timeLeft(modelData.minutesLeft)
                                                                                    : qsTr("running"))
                                : modelData.done ? qsTr("done") : (modelData.state || qsTr("off"))
                            textFormat: Text.PlainText
                            color: modelData.running ? card.accent : modelData.done ? "#4ade80" : card.subTextColor
                            font.pixelSize: card.unit * (modelData.running ? 1.15 : 0.9)
                            font.bold: modelData.running
                        }
                        Label {
                            anchors.right: parent.right
                            visible: modelData.running && !!modelData.endsAt
                            text: qsTr("ready at %1").arg(Qt.formatTime(new Date(modelData.endsAt * 1000), "HH:mm"))
                            color: card.subTextColor
                            font.pixelSize: card.unit * 0.65
                        }
                    }
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
