// News: the newest headlines of an RSS or Atom feed; a tap opens the article on the desktop
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: (settings.headerText || "") + (info.available && info.title ? "  ·  " + info.title : "")

    function ago(t) {
        if (!t) return ""
        const m = Math.max(0, Math.round((Date.now() / 1000 - t) / 60))
        return m < 60 ? qsTr("%1 min ago").arg(m) : m < 1440 ? qsTr("%1 h ago").arg(Math.round(m / 60))
             : Qt.formatDate(new Date(t * 1000), "d MMM")
    }

    Label {
        visible: !info.available && info.reason !== "loading"
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "offline" ? qsTr("The news feed can't be reached")
            : qsTr("Fill in the address of an RSS or Atom feed in the settings of the widget")
        color: info.reason === "offline" ? "#f87171" : card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 4
        model: info.items || []
        delegate: Rectangle {
            width: ListView.view.width
            height: column.height + 12
            radius: 8
            color: touch.pressed ? "#243040" : "transparent"
            Column {
                id: column
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 6 }
                Label {
                    width: parent.width
                    textFormat: Text.PlainText
                    text: modelData.title
                    color: card.textColor
                    font.pixelSize: card.unit * 0.85
                    font.bold: index === 0
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
                Label {
                    visible: text !== ""
                    textFormat: Text.PlainText
                    text: [modelData.source || "", card.ago(modelData.time)].filter(t => t).join(" · ")
                    color: card.accent
                    font.pixelSize: card.unit * 0.6
                }
            }
            MouseArea { id: touch; anchors.fill: parent; enabled: !!modelData.link; onClicked: edge.openLink(modelData.link) }
        }
    }
}
