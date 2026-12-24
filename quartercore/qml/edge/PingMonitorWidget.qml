// Ping monitor: chosen addresses (NAS, router, a site) with their latency, a small history and uptime
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: (settings.headerText || "") + (info.down ? "  " + qsTr("%1 down").arg(info.down) : "")

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: qsTr("Add addresses in the settings of the widget")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 6
        model: info.targets || []
        delegate: RowLayout {
            width: ListView.view.width
            spacing: 8
            Rectangle {
                Layout.preferredWidth: card.unit * 0.6
                Layout.preferredHeight: card.unit * 0.6
                radius: width / 2
                color: modelData.waiting ? "#4b5563" : modelData.online ? card.accent : "#f87171"
            }
            Label {
                Layout.preferredWidth: parent.width * 0.3
                textFormat: Text.PlainText
                text: modelData.name
                color: card.textColor
                font.pixelSize: card.unit * 0.8
                font.bold: true
                elide: Text.ElideRight
            }
            Row {
                Layout.fillWidth: true
                Layout.preferredHeight: card.unit * 1.2
                spacing: 1
                Repeater {
                    model: modelData.history
                    delegate: Rectangle {
                        anchors.bottom: parent.bottom
                        width: Math.max(2, (parent.width - 29) / 30)
                        height: modelData < 0 ? parent.height : Math.max(2, parent.height * modelData)
                        color: modelData < 0 ? "#7f1d1d" : Qt.darker(card.accent, 1.4)
                    }
                }
            }
            Label {
                Layout.preferredWidth: card.unit * 3.6
                horizontalAlignment: Text.AlignRight
                text: modelData.waiting ? "…" : modelData.online ? Math.round(modelData.ms) + " ms" : qsTr("down")
                color: modelData.online || modelData.waiting ? card.textColor : "#f87171"
                font.pixelSize: card.unit * 0.8
            }
            Label {
                Layout.preferredWidth: card.unit * 2.6
                horizontalAlignment: Text.AlignRight
                text: modelData.uptime === null || modelData.uptime === undefined ? "" : modelData.uptime + " %"
                color: card.subTextColor
                font.pixelSize: card.unit * 0.7
            }
        }
    }
}
