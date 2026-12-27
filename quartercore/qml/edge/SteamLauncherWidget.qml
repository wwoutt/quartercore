// Steam launcher: a button per installed game, the ones played last first; a tap starts it
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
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
        text: info.reason === "noGames" ? qsTr("No Steam games installed") : qsTr("Steam isn't installed")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    FillGrid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        count: (info.games || []).length
        aspect: 2.2
        unit: card.unit
        spacing: 8
        Repeater {
            model: info.games || []
            delegate: Rectangle {
                x: grid.cellX(index)
                y: grid.cellY(index)
                width: grid.cellWidth(index)
                height: grid.cellHeight
                radius: 10
                color: touch.pressed ? card.accent : "#18202a"
                border.color: "#2a3442"
                Label {
                    anchors.fill: parent
                    anchors.margins: 8
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                    text: modelData.name
                    color: touch.pressed ? "#07090c" : card.textColor
                    font.pixelSize: grid.textUnit(2.2) * 0.95
                    font.bold: true
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    onClicked: edge.launchSteamGame(modelData.app)
                }
            }
        }
    }
}
