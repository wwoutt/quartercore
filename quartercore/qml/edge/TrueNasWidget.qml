// TrueNAS: every pool with its health and how full it is, and the open alerts
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    function size(bytes) {
        const units = ["B", "KB", "MB", "GB", "TB", "PB"]
        let i = 0
        while (bytes >= 1000 && i < units.length - 1) { bytes /= 1000; i++ }
        return Number(bytes).toLocaleString(Qt.locale(), "f", bytes >= 100 ? 0 : 1) + " " + units[i]
    }

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "notSet" ? qsTr("Set the TrueNAS address and an API key in the settings of the widget")
            : info.reason === "notHttps" ? qsTr("Use https: TrueNAS revokes an API key that is sent without it")
            : info.reason === "key" ? qsTr("TrueNAS refused the API key")
            : info.reason === "certificate" ? qsTr("The certificate of TrueNAS isn't trusted (self-signed?)")
            : info.reason === "offline" ? qsTr("TrueNAS can't be reached")
            : ""
        color: info.reason === "loading" || info.reason === "notSet" ? card.subTextColor : "#f87171"
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6

        Repeater {
            model: info.pools || []
            delegate: ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                RowLayout {
                    Layout.fillWidth: true
                    Label {
                        textFormat: Text.PlainText
                        text: modelData.name
                        color: card.textColor
                        font.pixelSize: card.unit * 0.9
                        font.bold: true
                    }
                    Label {
                        textFormat: Text.PlainText
                        text: modelData.healthy ? qsTr("healthy") : modelData.status
                        color: modelData.healthy ? card.accent : "#f87171"
                        font.pixelSize: card.unit * 0.75
                        font.bold: !modelData.healthy
                    }
                    Item { Layout.fillWidth: true }
                    Label {
                        text: card.size(modelData.used) + " / " + card.size(modelData.size)
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.7
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 8
                    radius: 4
                    color: "#232b36"
                    Rectangle {
                        width: parent.width * modelData.fraction
                        height: parent.height
                        radius: 4
                        color: modelData.fraction > 0.9 ? "#f87171" : modelData.fraction > 0.8 ? "#fbbf24" : card.accent
                    }
                }
            }
        }

        Label {
            Layout.fillWidth: true
            text: info.alertCount ? qsTr("%1 alerts").arg(info.alertCount) : qsTr("No alerts")
            color: info.worst >= 2 ? "#f87171" : info.worst === 1 ? "#fbbf24" : card.subTextColor
            font.pixelSize: card.unit * 0.8
            font.bold: info.alertCount > 0
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 2
            model: info.alerts || []
            delegate: Label {
                width: ListView.view.width
                textFormat: Text.PlainText
                text: "• " + modelData.text
                color: modelData.level >= 2 ? "#f87171" : modelData.level === 1 ? "#fbbf24" : card.subTextColor
                font.pixelSize: card.unit * 0.7
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
        }
    }
}
