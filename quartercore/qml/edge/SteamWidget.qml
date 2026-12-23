// Steam: the game being played with this session and its total play time, else the last game played
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available || !info.name
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "loading" ? "" : !info.available ? qsTr("Steam isn't installed") : qsTr("No games played yet")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available && !!info.name
        anchors.fill: parent
        spacing: 4
        Label {
            text: info.playing ? qsTr("Playing now") : qsTr("Last played")
            color: info.playing ? "#4ade80" : card.subTextColor
            font.pixelSize: card.unit * 0.85
            font.bold: !!info.playing
        }
        Label {
            Layout.fillWidth: true
            text: info.name || ""
            color: card.textColor
            font.pixelSize: card.unit * 1.6
            font.bold: true
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
        Label {
            visible: !!info.playing
            text: qsTr("This session %1").arg(info.session || "")
            color: card.accent
            font.pixelSize: card.unit * 1.1
        }
        Label {
            text: qsTr("In total %1").arg(info.total || "") + (info.lastPlayed ? " · " + info.lastPlayed : "")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.9
        }
        Item { Layout.fillHeight: true }
    }
}
