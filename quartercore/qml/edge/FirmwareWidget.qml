// Firmware: the firmware version of every device OpenLinkHub knows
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
        text: info.reason === "noDevices" ? qsTr("No devices found")
            : info.reason === "loading" ? "" : qsTr("Firmware versions need OpenLinkHub")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 4
        model: info.devices || []
        delegate: RowLayout {
            width: ListView.view.width
            Label {
                text: modelData.name
                color: card.textColor
                font.pixelSize: card.unit
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Label {
                text: modelData.firmware || qsTr("unknown")
                color: modelData.firmware ? card.accent : card.subTextColor
                font.pixelSize: card.unit
                font.bold: !!modelData.firmware
            }
        }
    }
}
