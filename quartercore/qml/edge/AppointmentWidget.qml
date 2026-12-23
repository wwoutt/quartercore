// Next appointment: what comes next and how long until it starts, then the ones after it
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
    Timer { interval: 1000; repeat: true; running: !!(info.next && !info.next.now); onTriggered: card.now = Date.now() }

    function countdown() {
        var n = info.next
        if (!n) return ""
        if (n.now) return qsTr("Now")
        var s = Math.max(0, Math.round((n.startsAt - now) / 1000))
        if (n.allDay || s >= 86400) {
            return n.days === 0 ? qsTr("Today") : n.days === 1 ? qsTr("Tomorrow") : qsTr("In %1 days").arg(n.days)
        }
        var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60)
        return h > 0 ? qsTr("In %1 h %2 min").arg(h).arg(m) : m > 0 ? qsTr("In %1 min").arg(m) : qsTr("Starting")
    }
    function when(row) {
        var day = row.days === 0 ? qsTr("Today") : row.days === 1 ? qsTr("Tomorrow") : row.date
        return row.allDay ? day : day + " " + row.time
    }

    Label {
        visible: !info.available || !info.next
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "loading" ? ""
            : info.reason === "noSource" ? qsTr("Put a calendar link (iCal) or a Home Assistant calendar in the widget's settings")
            : info.reason === "badUrl" ? qsTr("The calendar link must start with https:// or webcal://")
            : info.reason === "refused" ? qsTr("The calendar link was refused")
            : info.reason === "notCalendar" ? qsTr("The link doesn't give a calendar")
            : info.reason === "noHa" ? qsTr("Set the Home Assistant address and token in the settings")
            : info.reason === "haError" ? qsTr("Home Assistant doesn't give this calendar")
            : info.reason === "network" ? qsTr("The calendar can't be reached")
            : qsTr("No appointments in the next 60 days")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!(info.available && info.next)
        anchors.fill: parent
        spacing: 4
        Label {
            text: card.countdown()
            color: card.accent
            font.pixelSize: card.unit * 1.8
            font.bold: true
        }
        Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: info.next ? info.next.summary : ""
            color: card.textColor
            font.pixelSize: card.unit * 1.1
            font.bold: true
            elide: Text.ElideRight
        }
        Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: info.next ? card.when(info.next) + (info.next.location ? " · " + info.next.location : "") : ""
            color: card.subTextColor
            font.pixelSize: card.unit * 0.8
            elide: Text.ElideRight
        }
        Rectangle { Layout.fillWidth: true; height: 1; color: "#2a3442"; visible: (info.later || []).length > 0 }
        Repeater {
            model: info.later || []
            delegate: RowLayout {
                Layout.fillWidth: true
                Label {
                    text: card.when(modelData)
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.75
                }
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: modelData.summary
                    color: card.textColor
                    font.pixelSize: card.unit * 0.8
                    elide: Text.ElideRight
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
