// Scenes: Home Assistant scenes (and scripts) as buttons; the one that ran last lights up for a while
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
        count: (info.scenes || []).length
        aspect: 2.2
        unit: card.unit
        spacing: 8
        Repeater {
            model: info.scenes || []
            delegate: Rectangle {
                x: grid.cellX(index)
                y: grid.cellY(index)
                width: grid.cellWidth(index)
                height: grid.cellHeight
                radius: 10
                color: touch.pressed ? card.accent : modelData.recent ? Qt.darker(card.accent, 2.2) : "#18202a"
                border.color: modelData.recent ? card.accent : "#2a3442"
                Label {
                    anchors.fill: parent
                    anchors.margins: 6
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    wrapMode: Text.Wrap
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                    text: modelData.name
                    color: touch.pressed ? "#07090c" : card.textColor
                    font.pixelSize: grid.textUnit(2) * 0.85
                    font.bold: true
                }
                MouseArea { id: touch; anchors.fill: parent; onClicked: edge.haRunScene(modelData.entity) }
            }
        }
    }
}
