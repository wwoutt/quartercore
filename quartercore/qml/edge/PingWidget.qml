// Ping to a game server: round trip time, average, jitter, loss and a graph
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
        text: info.reason === "noHost" ? qsTr("Set a server in the widget's settings")
            : info.reason === "noPing" ? qsTr("The ping program is missing; set a port to measure over TCP") : ""
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 4
        RowLayout {
            Layout.fillWidth: true
            Label {
                text: info.ms ? info.ms + " ms" : qsTr("no answer")
                color: info.ms ? card.textColor : "#f87171"
                font.pixelSize: card.unit * 2.2
                font.bold: true
            }
            Item { Layout.fillWidth: true }
            Column {
                Label {
                    anchors.right: parent.right
                    text: info.average !== undefined ? qsTr("avg %1 ms · jitter %2 ms").arg(info.average).arg(info.jitter) : ""
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.8
                }
                Label {
                    anchors.right: parent.right
                    text: qsTr("%1% lost").arg(info.lost || 0)
                    color: (info.lost || 0) > 0 ? "#f87171" : card.subTextColor
                    font.pixelSize: card.unit * 0.8
                }
            }
        }
        Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: info.host || ""
            color: card.subTextColor
            font.pixelSize: card.unit * 0.8
            elide: Text.ElideRight
        }
        MiniGraph {
            Layout.fillWidth: true
            Layout.fillHeight: true
            values: info.values || []
            color: card.accent
            slots: 60
        }
    }
}
