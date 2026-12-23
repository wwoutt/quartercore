// RGB effects: one tap sets an effect on every device that has it
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "noDevices" ? qsTr("No devices with RGB lighting found")
            : info.reason === "loading" ? ""
            : qsTr("RGB lighting needs OpenLinkHub")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    Flow {
        visible: !!info.available
        anchors.fill: parent
        spacing: 10
        Repeater {
            model: info.effects || []
            // Big touch targets; the desktop style would draw small buttons
            delegate: Rectangle {
                readonly property bool active: modelData.name === info.active
                width: name.implicitWidth + 40
                height: Math.max(48, name.implicitHeight + 24)
                radius: 10
                color: active ? card.accent : touch.pressed ? "#243040" : "#18202a"
                border.color: active ? card.accent : "#2a3442"
                Label {
                    id: name
                    anchors.centerIn: parent
                    text: modelData.label + (modelData.devices < info.count ? " · " + modelData.devices : "")
                    color: parent.active ? "#07090c" : card.textColor
                    font.pixelSize: card.unit * 1.2
                    font.bold: parent.active
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    onClicked: edge.setRgbEffect(modelData.name)
                }
            }
        }
    }
}
