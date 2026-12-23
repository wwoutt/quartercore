// Game controllers: which are connected, how (USB or Bluetooth) and their battery
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: (info.pads || []).length === 0
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: qsTr("No controller connected")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: (info.pads || []).length > 0
        anchors.fill: parent
        spacing: 8
        Repeater {
            model: info.pads || []
            delegate: RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Label {
                    text: "🎮"
                    font.pixelSize: card.unit * 1.6
                }
                Column {
                    Layout.fillWidth: true
                    Label {
                        width: parent.width
                        textFormat: Text.PlainText
                        text: modelData.name
                        color: card.textColor
                        font.pixelSize: card.unit * 0.95
                        elide: Text.ElideRight
                    }
                    Label {
                        text: modelData.connection === "bluetooth" ? qsTr("Bluetooth")
                            : modelData.connection === "usb" ? qsTr("USB") : qsTr("Connected")
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.75
                    }
                }
                Label {
                    visible: modelData.level !== null && modelData.level !== undefined
                    text: (modelData.charging ? "⚡" : "") + modelData.level + "%"
                    color: modelData.level <= 15 && !modelData.charging ? "#f87171" : card.accent
                    font.pixelSize: card.unit * 1.2
                    font.bold: true
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
