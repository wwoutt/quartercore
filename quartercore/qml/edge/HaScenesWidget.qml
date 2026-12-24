// Scenes: Home Assistant scenes (and scripts) as buttons; the one that ran last lights up for a while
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
        readonly property int count: (info.scenes || []).length
        columns: Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / 2.2))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 8
        Repeater {
            model: info.scenes || []
            delegate: Rectangle {
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: Math.min(card.unit * 4, (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount)
                radius: 10
                color: touch.pressed ? card.accent : modelData.recent ? Qt.darker(card.accent, 2.2) : "#18202a"
                border.color: modelData.recent ? card.accent : "#2a3442"
                Label {
                    anchors.fill: parent
                    anchors.margins: 6
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    wrapMode: Text.WordWrap
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                    text: modelData.name
                    color: touch.pressed ? "#07090c" : card.textColor
                    font.pixelSize: card.unit * 0.85
                    font.bold: true
                }
                MouseArea { id: touch; anchors.fill: parent; onClicked: edge.haRunScene(modelData.entity) }
            }
        }
    }
}
