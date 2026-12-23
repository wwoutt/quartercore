// Steam launcher: a button per installed game, the ones played last first; a tap starts it
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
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
        text: info.reason === "noGames" ? qsTr("No Steam games installed") : qsTr("Steam isn't installed")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    Grid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        readonly property int count: (info.games || []).length
        columns: Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / 2.2))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 8
        Repeater {
            model: info.games || []
            delegate: Rectangle {
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: Math.min(card.unit * 4, (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount)
                radius: 10
                color: touch.pressed ? card.accent : "#18202a"
                border.color: "#2a3442"
                Label {
                    anchors.fill: parent
                    anchors.margins: 8
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                    text: modelData.name
                    color: touch.pressed ? "#07090c" : card.textColor
                    font.pixelSize: card.unit * 0.95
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
