// Wishlist deals: games on your Steam wishlist that are on sale now
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available || (info.deals || []).length === 0
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "loading" ? ""
            : info.reason === "noId" ? qsTr("Put your SteamID64 in the widget's settings")
            : info.reason === "private" ? qsTr("Your wishlist is private; make your game details public in your Steam privacy settings")
            : info.reason === "network" ? qsTr("Steam can't be reached")
            : qsTr("No deals on the %1 games of your wishlist").arg(info.count || 0)
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available && (info.deals || []).length > 0
        anchors.fill: parent
        clip: true
        spacing: 4
        model: info.deals || []
        delegate: RowLayout {
            width: ListView.view.width
            spacing: 8
            Rectangle {
                Layout.preferredWidth: card.unit * 3.2
                Layout.preferredHeight: card.unit * 1.5
                radius: 4
                color: "#4c6b22"
                Label {
                    anchors.centerIn: parent
                    text: "-" + modelData.discount + "%"
                    color: "#d9f99d"
                    font.pixelSize: card.unit * 0.85
                    font.bold: true
                }
            }
            Column {
                Layout.fillWidth: true
                Label {
                    width: parent.width
                    textFormat: Text.PlainText
                    text: modelData.name
                    color: card.textColor
                    font.pixelSize: card.unit * 0.9
                    elide: Text.ElideRight
                }
                Label {
                    width: parent.width
                    textFormat: Text.PlainText
                    text: modelData.until ? qsTr("until %1").arg(modelData.until) : ""
                    visible: text !== ""
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.7
                }
            }
            Column {
                Label {
                    anchors.right: parent.right
                    textFormat: Text.PlainText
                    text: modelData.price
                    color: card.accent
                    font.pixelSize: card.unit * 0.9
                    font.bold: true
                }
                Label {
                    anchors.right: parent.right
                    textFormat: Text.PlainText
                    text: modelData.was
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.7
                    font.strikeout: true
                }
            }
        }
    }
}
