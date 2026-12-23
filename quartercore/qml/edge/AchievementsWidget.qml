// Steam achievements of the game you play or played last
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        textFormat: Text.PlainText
        text: info.reason === "loading" ? ""
            : info.reason === "noKey" ? qsTr("Put your Steam Web API key in the widget's settings (steamcommunity.com/dev/apikey)")
            : info.reason === "noId" ? qsTr("Put your SteamID64 in the widget's settings")
            : info.reason === "noGame" ? qsTr("No Steam game played yet")
            : info.reason === "noStats" ? qsTr("%1 has no achievements").arg(info.name || qsTr("This game"))
            : info.reason === "private" ? qsTr("Your game details are private; make them public in your Steam privacy settings")
            : info.reason === "badKey" ? qsTr("Steam doesn't accept this API key")
            : qsTr("Steam can't be reached")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: info.name || ""
            color: card.textColor
            font.pixelSize: card.unit * 1.1
            font.bold: true
            elide: Text.ElideRight
        }
        RowLayout {
            Layout.fillWidth: true
            Label {
                text: "%1 / %2".arg(info.done || 0).arg(info.total || 0)
                color: card.accent
                font.pixelSize: card.unit * 1.6
                font.bold: true
            }
            Rectangle {
                Layout.fillWidth: true
                height: card.unit * 0.6
                radius: height / 2
                color: "#18202a"
                Rectangle {
                    width: parent.width * (info.fraction || 0)
                    height: parent.height
                    radius: parent.radius
                    color: card.accent
                }
            }
            Label {
                text: Math.round(100 * (info.fraction || 0)) + "%"
                color: card.subTextColor
                font.pixelSize: card.unit * 0.9
            }
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: info.recent || []
            delegate: RowLayout {
                width: ListView.view.width
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: "🏆 " + modelData.name
                    color: card.textColor
                    font.pixelSize: card.unit * 0.85
                    elide: Text.ElideRight
                }
                Label {
                    text: modelData.date
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.75
                }
            }
        }
    }
}
