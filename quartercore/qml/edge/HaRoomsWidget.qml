// Lights per room: one button per Home Assistant area with lights; a tap turns the room on or off
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later
// Modified by wwoutt, 2026-12-27: the buttons fill the whole widget

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    HaNotice { info: card.info; unit: card.unit }

    FillGrid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        count: (info.rooms || []).length
        aspect: 1.8
        unit: card.unit
        spacing: 8
        Repeater {
            model: info.rooms || []
            delegate: Rectangle {
                readonly property bool lit: modelData.on > 0
                x: grid.cellX(index)
                y: grid.cellY(index)
                width: grid.cellWidth(index)
                height: grid.cellHeight
                radius: 10
                color: touch.pressed ? "#243040" : lit ? Qt.rgba(0.98, 0.75, 0.14, 0.15 + 0.35 * modelData.brightness) : "#18202a"
                border.color: lit ? card.accent : "#2a3442"
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 10
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        textFormat: Text.PlainText
                        text: (lit ? "💡 " : "") + modelData.name
                        color: card.textColor
                        font.pixelSize: grid.textUnit(2.6) * 0.9
                        font.bold: true
                        elide: Text.ElideRight
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: lit ? qsTr("%1 of %2 on").arg(modelData.on).arg(modelData.count) : qsTr("off")
                        color: card.subTextColor
                        font.pixelSize: grid.textUnit(2.6) * 0.7
                    }
                }
                MouseArea { id: touch; anchors.fill: parent; onClicked: edge.haToggleRoom(card.widget.key, index) }
            }
        }
    }
}
