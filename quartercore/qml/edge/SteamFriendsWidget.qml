// Steam friends: who is online, and what they play
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available || (info.friends || []).length === 0
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "loading" ? ""
            : info.reason === "noKey" ? qsTr("Put your Steam Web API key in the widget's settings (steamcommunity.com/dev/apikey)")
            : info.reason === "noId" ? qsTr("Put your SteamID64 in the widget's settings")
            : info.reason === "badKey" ? qsTr("Steam doesn't accept this API key")
            : info.reason === "private" ? qsTr("Your friends list is private; make it public in your Steam privacy settings")
            : info.reason === "network" ? qsTr("Steam can't be reached")
            : qsTr("No friends online")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available && (info.friends || []).length > 0
        anchors.fill: parent
        clip: true
        spacing: 4
        model: info.friends || []
        delegate: RowLayout {
            width: ListView.view.width
            spacing: 8
            Rectangle {
                width: 10; height: 10; radius: 5
                color: modelData.game ? "#4ade80" : modelData.state === "online" ? card.accent : "#6b7280"
            }
            Column {
                Layout.fillWidth: true
                Label {
                    width: parent.width
                    textFormat: Text.PlainText
                    text: modelData.name
                    color: card.textColor
                    font.pixelSize: card.unit * 0.95
                    elide: Text.ElideRight
                }
                Label {
                    width: parent.width
                    textFormat: Text.PlainText
                    text: modelData.game ? modelData.game
                        : modelData.state === "away" ? qsTr("away") : modelData.state === "busy" ? qsTr("busy")
                        : modelData.state === "snooze" ? qsTr("snoozing") : qsTr("online")
                    color: modelData.game ? "#86efac" : card.subTextColor
                    font.pixelSize: card.unit * 0.75
                    elide: Text.ElideRight
                }
            }
        }
    }
}
