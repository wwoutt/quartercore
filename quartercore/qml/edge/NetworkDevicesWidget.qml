// Devices in your network: what the computer has seen lately (neighbour table), the ones online lit
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: (settings.headerText || "") + (info.available ? "  " + qsTr("%1 of %2 online").arg(info.online).arg(info.count) : "")

    Label {
        visible: !info.available || (info.devices || []).length === 0
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: !info.available ? qsTr("The network devices need the ip command") : qsTr("No devices seen yet")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 3
        model: info.devices || []
        delegate: RowLayout {
            width: ListView.view.width
            spacing: 8
            Rectangle {
                Layout.preferredWidth: card.unit * 0.6
                Layout.preferredHeight: card.unit * 0.6
                radius: width / 2
                color: modelData.online ? card.accent : "#4b5563"
            }
            Label {
                Layout.fillWidth: true
                textFormat: Text.PlainText
                text: modelData.name || modelData.ip
                color: modelData.online ? card.textColor : card.subTextColor
                font.pixelSize: card.unit * 0.8
                font.bold: modelData.known
                elide: Text.ElideRight
            }
            Label {
                visible: !!modelData.name
                textFormat: Text.PlainText
                text: modelData.ip
                color: card.subTextColor
                font.pixelSize: card.unit * 0.7
            }
        }
    }
}
