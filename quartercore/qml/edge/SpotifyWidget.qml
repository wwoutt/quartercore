// Spotify playlists as buttons: a tap plays it in the Spotify app (or opens it when Spotify isn't running)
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
        text: qsTr("Add playlists in the settings of the widget")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    Label {
        id: hint
        visible: !!info.available && !info.running
        anchors.bottom: parent.bottom
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        text: qsTr("Spotify isn't running: a tap opens it")
        color: card.subTextColor
        font.pixelSize: card.unit * 0.7
    }

    Grid {
        id: grid
        visible: !!info.available
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: hint.visible ? hint.top : parent.bottom
        anchors.bottomMargin: hint.visible ? 6 : 0
        readonly property int count: (info.buttons || []).length
        columns: Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / 2.2))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 8
        Repeater {
            model: info.buttons || []
            delegate: Rectangle {
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: Math.min(card.unit * 4, (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount)
                radius: 10
                color: touch.pressed ? card.accent : "#18202a"
                border.color: modelData.ok ? Qt.darker(card.accent, 1.6) : "#7f1d1d"
                Label {
                    anchors.fill: parent
                    anchors.margins: 6
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    wrapMode: Text.WordWrap
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                    text: modelData.ok ? modelData.name : modelData.name + "\n" + qsTr("(not a Spotify link)")
                    color: touch.pressed ? "#07090c" : card.textColor
                    font.pixelSize: card.unit * 0.85
                    font.bold: true
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    enabled: modelData.ok
                    onClicked: edge.openSpotify(card.widget.key, index)
                }
            }
        }
    }
}
