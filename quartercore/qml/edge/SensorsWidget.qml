// Temperature sensors: every temperature of the devices in a row, red from the warning temperature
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
        text: info.reason === "noDevices" ? qsTr("No temperature sensors found")
            : info.reason === "loading" ? "" : qsTr("Device temperatures need OpenLinkHub")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    Flow {
        id: flow
        visible: !!info.available
        anchors.fill: parent
        spacing: 10
        Repeater {
            id: sensors
            model: info.sensors || []
            delegate: Rectangle {
                // Fill the width: up to four in a row
                readonly property int perRow: Math.min(4, Math.max(1, sensors.count))
                width: (flow.width - 10 * (perRow - 1)) / perRow
                height: card.unit * 4.2
                radius: 10
                color: modelData.warn ? "#7f1d1d" : "#18202a"
                border.color: modelData.warn ? "#f87171" : "#2a3442"
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 12
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData.value + " " + (info.unit || "")
                        color: modelData.warn ? "#fecaca" : card.accent
                        font.pixelSize: card.unit * 1.5
                        font.bold: true
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData.name
                        elide: Text.ElideRight
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.8
                    }
                }
            }
        }
    }
}
