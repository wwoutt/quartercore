// Countdown to a game's release: your own date, or the date on its Steam store page
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    ColumnLayout {
        anchors.centerIn: parent
        width: parent.width
        spacing: 2
        Label {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            textFormat: Text.PlainText
            text: info.name || ""
            color: card.textColor
            font.pixelSize: card.unit * 1.1
            font.bold: true
            elide: Text.ElideRight
        }
        Label {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            textFormat: Text.PlainText
            text: !info.available
                  ? (info.reason === "loading" ? ""
                     : info.reason === "noApp" ? qsTr("Steam doesn't know this app ID")
                     : info.reason === "network" ? qsTr("Steam can't be reached")
                     : qsTr("Set a Steam app ID or a date in the widget's settings"))
                  : !info.known ? info.text
                  : info.out ? qsTr("Out now!")
                  : info.days === 1 ? qsTr("Tomorrow") : qsTr("%1 days").arg(info.days)
            color: info.available ? card.accent : card.subTextColor
            font.pixelSize: info.available ? card.unit * 2.6 : card.unit
            font.bold: !!info.available
        }
        Label {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            visible: !!info.known
            text: info.date || ""
            color: card.subTextColor
            font.pixelSize: card.unit * 0.85
        }
    }
}
