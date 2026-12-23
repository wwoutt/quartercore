// Power supply rails: voltage, current and power per rail, red outside the ATX tolerance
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
        text: qsTr("No power supply found")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: card.unit * 0.5

        Repeater {
            model: info.rows || []
            delegate: ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                RowLayout {
                    Layout.fillWidth: true
                    Label { text: modelData.name; color: card.textColor; font.pixelSize: card.unit; elide: Text.ElideRight; Layout.fillWidth: true }
                    Label { text: modelData.watts; color: card.accent; font.pixelSize: card.unit * 1.1; font.bold: true }
                }
                RowLayout {
                    Layout.fillWidth: true
                    Label {
                        text: modelData.volts + (modelData.deviation ? "  (" + modelData.deviation + ")" : "")
                        color: modelData.warning ? "#f87171" : card.subTextColor
                        font.pixelSize: card.unit * 0.9
                        font.bold: modelData.warning
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }
                    Label { text: modelData.amps; color: card.subTextColor; font.pixelSize: card.unit * 0.9 }
                }
                Rectangle {
                    Layout.fillWidth: true
                    height: 5; radius: 2.5; color: "#232b36"
                    Rectangle { width: parent.width * modelData.share; height: parent.height; radius: 2.5; color: card.accent }
                }
            }
        }
        Item { Layout.fillHeight: true }
        Label {
            Layout.fillWidth: true
            text: [info.product, info.inputVoltage ? qsTr("in %1").arg(info.inputVoltage) : "",
                   info.temperature, info.fan].filter(t => !!t).join(" · ")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.85
            elide: Text.ElideRight
        }
    }
}
