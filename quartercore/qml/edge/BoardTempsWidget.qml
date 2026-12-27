// Board temperatures: motherboard, chipset, VRM and memory sensors (hwmon, like lm-sensors)
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later
// Modified by wwoutt, 2026-12-27: the tiles fill the whole widget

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
        text: qsTr("No motherboard sensors found. Many boards need a sensor driver (for example it87 or nct6775); see lm-sensors' sensors-detect.")
        color: card.subTextColor
        font.pixelSize: card.unit * 0.95
    }

    FillGrid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        count: (info.sensors || []).length
        aspect: 1.6
        unit: card.unit
        spacing: 6
        Repeater {
            model: info.sensors || []
            delegate: Rectangle {
                x: grid.cellX(index)
                y: grid.cellY(index)
                width: grid.cellWidth(index)
                height: grid.cellHeight
                radius: 8
                color: modelData.warn ? "#7f1d1d" : "#18202a"
                border.color: modelData.warn ? "#f87171" : "#2a3442"
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 8
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData.value + " " + (info.unit || "")
                        color: modelData.warn ? "#fecaca" : card.accent
                        font.pixelSize: Math.min(grid.textUnit(3) * 1.3, parent.width / 4)
                        font.bold: true
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData.name
                        elide: Text.ElideRight
                        color: card.subTextColor
                        font.pixelSize: grid.textUnit(3) * 0.7
                    }
                }
            }
        }
    }
}
