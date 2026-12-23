// Fan grid: a small tile per fan or pump with its speed; a stopped fan is red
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
        text: info.reason === "noDevices" ? qsTr("No fans or pumps found")
            : info.reason === "loading" ? "" : qsTr("Fan speeds need OpenLinkHub")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    Grid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        readonly property int count: (info.fans || []).length
        // As many columns as keep the tiles about square
        columns: Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height)))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 8
        Repeater {
            model: info.fans || []
            delegate: Rectangle {
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount
                radius: 10
                color: modelData.stopped ? "#7f1d1d" : "#18202a"
                border.color: modelData.stopped ? "#f87171" : "#2a3442"
                // Speed as a fill from the bottom
                Rectangle {
                    anchors.bottom: parent.bottom
                    width: parent.width
                    height: parent.height * modelData.fill
                    radius: 10
                    color: card.accent
                    opacity: 0.25
                }
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 10
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData.rpm
                        color: modelData.stopped ? "#fecaca" : card.textColor
                        font.pixelSize: Math.max(12, Math.min(card.unit * 1.6, parent.width / 4))
                        font.bold: true
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: "RPM"
                        color: card.subTextColor
                        font.pixelSize: Math.max(9, card.unit * 0.7)
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData.name
                        elide: Text.ElideRight
                        color: card.subTextColor
                        font.pixelSize: Math.max(9, card.unit * 0.75)
                    }
                }
            }
        }
    }
}
