// Lights per room: one button per Home Assistant area with lights; a tap turns the room on or off
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    HaNotice { info: card.info; unit: card.unit }

    Grid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        readonly property int count: (info.rooms || []).length
        columns: Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / 1.8))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 8
        Repeater {
            model: info.rooms || []
            delegate: Rectangle {
                readonly property bool lit: modelData.on > 0
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: Math.min(card.unit * 5, (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount)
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
                        font.pixelSize: card.unit * 0.9
                        font.bold: true
                        elide: Text.ElideRight
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: lit ? qsTr("%1 of %2 on").arg(modelData.on).arg(modelData.count) : qsTr("off")
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.7
                    }
                }
                MouseArea { id: touch; anchors.fill: parent; onClicked: edge.haToggleRoom(card.widget.key, index) }
            }
        }
    }
}
