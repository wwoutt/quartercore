// AIO cooler: liquid temperature, pump speed and the liquid temperature of the last minutes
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
        text: qsTr("No AIO cooler found")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 4

        RowLayout {
            Layout.fillWidth: true
            Label {
                text: info.liquid || "–"
                color: info.warning ? "#f87171" : card.textColor
                font.pixelSize: card.unit * 2.6
                font.bold: true
            }
            Item { Layout.fillWidth: true }
            Column {
                Label {
                    anchors.right: parent.right
                    text: info.pump || "–"
                    color: card.accent
                    font.pixelSize: card.unit * 1.4
                    font.bold: true
                }
                Label {
                    anchors.right: parent.right
                    text: qsTr("Pump")
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.9
                }
            }
        }
        Label {
            Layout.fillWidth: true
            text: (info.name || "") + " · " + qsTr("liquid")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.9
            elide: Text.ElideRight
        }
        MiniGraph {
            Layout.fillWidth: true
            Layout.fillHeight: true
            values: info.history || []
            color: info.warning ? "#f87171" : card.accent
            slots: (card.settings.historyMinutes || 10) * 30
        }
    }
}
