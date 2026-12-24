// Countdown to a date of your own: a holiday, a birthday (every year) or anything else
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    property real now: Date.now()
    onInfoChanged: now = Date.now()
    Timer { interval: 1000; repeat: true; running: !!(info.available && info.hasTime && info.days < 2); onTriggered: card.now = Date.now() }

    function big() {
        if (info.today && !info.hasTime) return qsTr("Today!")
        if (info.past) return qsTr("Over")
        if (info.hasTime && info.days < 2) {
            var s = Math.max(0, Math.round((info.targetAt - now) / 1000))
            if (s === 0) return info.today ? qsTr("Now!") : qsTr("Over")
            var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), sec = s % 60
            return h + ":" + (m < 10 ? "0" : "") + m + ":" + (sec < 10 ? "0" : "") + sec
        }
        return info.days === 1 ? qsTr("1 day") : qsTr("%1 days").arg(info.days)
    }

    ColumnLayout {
        anchors.centerIn: parent
        width: parent.width
        spacing: 2
        Label {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            textFormat: Text.PlainText
            text: info.available ? (info.title || "") : qsTr("Set a date in the widget's settings")
            color: info.available ? card.textColor : card.subTextColor
            wrapMode: Text.WordWrap
            font.pixelSize: card.unit * 1.1
            font.bold: !!info.available
        }
        Label {
            visible: !!info.available
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: info.available ? card.big() : ""
            color: card.accent
            font.pixelSize: card.unit * 2.8
            font.bold: true
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 12
        }
        Label {
            visible: !!info.available
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: (info.date || "") + (info.years ? " · " + qsTr("%1 years").arg(info.years) : "")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.85
        }
    }
}
