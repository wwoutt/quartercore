// Audio output: one button per output (speakers, headset, HDMI); a tap makes it the default
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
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
        text: qsTr("Switching the output needs pactl (PipeWire or PulseAudio)")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    Grid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        readonly property int count: (info.outputs || []).length
        columns: card.settings.columns > 0 ? Math.min(Math.max(1, count), card.settings.columns)
                                            : Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / 1.8))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 8
        Repeater {
            model: info.outputs || []
            delegate: Rectangle {
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: Math.min(card.unit * 5, (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount)
                radius: 10
                color: modelData.default ? card.accent : touch.pressed ? "#243040" : "#18202a"
                border.color: modelData.default ? card.accent : "#2a3442"
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 12
                    Label {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: modelData.headset ? "🎧" : modelData.bus === "bluetooth" ? "📶" : "🔊"
                        font.pixelSize: card.unit * 1.5
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                        text: modelData.description
                        color: modelData.default ? "#07090c" : card.textColor
                        font.pixelSize: card.unit * 0.8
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
