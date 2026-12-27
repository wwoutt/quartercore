// Audio output: one button per output (speakers, headset, HDMI); a tap makes it the default
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later
// Modified by wwoutt, 2026-12-27: the buttons fill the whole widget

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
        text: qsTr("Switching the output needs pactl (PipeWire or PulseAudio)")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    FillGrid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        count: (info.outputs || []).length
        wantedColumns: card.settings.columns || 0
        aspect: 1.8
        unit: card.unit
        spacing: 8
        Repeater {
            model: info.outputs || []
            delegate: Rectangle {
                x: grid.cellX(index)
                y: grid.cellY(index)
                width: grid.cellWidth(index)
                height: grid.cellHeight
                radius: 10
                color: modelData.default ? card.accent : touch.pressed ? "#243040" : "#18202a"
                border.color: modelData.default ? card.accent : "#2a3442"
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 12
                    Label {
                        anchors.horizontalCenter: parent.horizontalCenter
                        visible: grid.cellHeight >= 56      // a low button has room for the name only
                        text: modelData.headset ? "🎧" : modelData.bus === "bluetooth" ? "📶" : "🔊"
                        font.pixelSize: grid.textUnit(5.6) * 1.5
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        maximumLineCount: grid.cellHeight >= 72 ? 3 : 2
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                        text: modelData.description
                        color: modelData.default ? "#07090c" : card.textColor
                        font.pixelSize: grid.textUnit(5.6) * 0.8
                        font.bold: modelData.default
                    }
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    onClicked: if (!modelData.default) edge.setDefaultOutput(modelData.name)
                }
            }
        }
    }
}
