// Updates: how many updates wait, for the system and for Flatpak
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
        text: info.reason === "loading" ? qsTr("Checking for updates…") : qsTr("No package manager found")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: (info.pending || 0) > 0 ? qsTr("Updates waiting") : qsTr("Up to date")
            color: (info.pending || 0) > 0 ? "#fbbf24" : card.accent
            font.pixelSize: card.unit * 1.6
            font.bold: true
        }
        Repeater {
            model: info.rows || []
            delegate: RowLayout {
                Layout.fillWidth: true
                Label { text: modelData.name; color: card.textColor; font.pixelSize: card.unit; Layout.fillWidth: true }
                Label {
                    text: modelData.count === null ? qsTr("check failed")
                        : modelData.image ? (modelData.count > 0 ? qsTr("new image") : qsTr("none"))
                        : modelData.count > 0 ? qsTr("%1 waiting").arg(modelData.count) : qsTr("none")
                    color: modelData.count === null ? card.subTextColor : modelData.count > 0 ? "#fbbf24" : card.accent
                    font.pixelSize: card.unit
                    font.bold: modelData.count > 0
                }
            }
        }
        Item { Layout.fillHeight: true }
        Label {
            text: info.checked ? qsTr("Checked at %1, every %2 h").arg(info.checked).arg(info.every || 6) : ""
            color: card.subTextColor
            font.pixelSize: card.unit * 0.75
        }
    }
}
