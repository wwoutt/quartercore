// Voltages: every voltage the sensors report (hwmon, like lm-sensors)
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
        text: qsTr("No voltage sensors found. Many boards need a sensor driver (for example it87 or nct6775); see lm-sensors' sensors-detect.")
        color: card.subTextColor
        font.pixelSize: card.unit * 0.95
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 3
        model: info.voltages || []
        delegate: RowLayout {
            width: ListView.view.width
            Label {
                text: modelData.chip
                color: card.subTextColor
                font.pixelSize: card.unit * 0.75
                Layout.preferredWidth: card.unit * 3.5
                elide: Text.ElideRight
            }
            Label {
                text: modelData.name
                color: card.textColor
                font.pixelSize: card.unit * 0.9
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Label {
                text: modelData.value
                color: card.accent
                font.pixelSize: card.unit * 0.95
                font.bold: true
            }
        }
    }
}
