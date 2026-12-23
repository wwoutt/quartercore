// Battery alert: calm when all batteries are fine, red with the devices that need charging
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""
    readonly property bool alert: (info.low || []).length > 0

    Rectangle {
        anchors.fill: parent
        radius: 12
        color: card.alert ? "#7f1d1d" : "transparent"
        border.color: card.alert ? "#f87171" : "transparent"
        border.width: 3

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 6

            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: card.alert ? qsTr("Charge soon")
                    : (info.count || 0) === 0 ? qsTr("No batteries found")
                    : qsTr("All batteries above %1 %").arg(info.limit || 20)
                color: card.alert ? "#fecaca" : (info.count || 0) === 0 ? card.subTextColor : card.accent
                font.pixelSize: card.unit * (card.alert ? 1.8 : 1.2)
                font.bold: card.alert
            }
            Repeater {
                model: info.low || []
                delegate: RowLayout {
                    Layout.fillWidth: true
                    Label { text: modelData.name; color: "#fee2e2"; font.pixelSize: card.unit * 1.1; elide: Text.ElideRight; Layout.fillWidth: true }
                    Label { text: modelData.level; color: "#ffffff"; font.pixelSize: card.unit * 1.3; font.bold: true }
                }
            }
            Item { Layout.fillHeight: true }
        }
    }
}
