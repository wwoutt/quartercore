// Departures: the next buses, trams and trains at a stop, from the open timetables of Transitous
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: (settings.headerText || "") + (info.available && info.stop ? "  ·  " + info.stop : "")

    property real now: Date.now() / 1000
    Timer { interval: 15000; running: true; repeat: true; onTriggered: card.now = Date.now() / 1000 }

    function when(t) {
        const m = Math.round((t - now) / 60)
        return m <= 0 ? qsTr("now") : m < 60 ? qsTr("%1 min").arg(m) : Qt.formatTime(new Date(t * 1000), "HH:mm")
    }

    Label {
        visible: !info.available && info.reason !== "loading"
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "offline" ? qsTr("The timetable can't be reached")
            : info.reason === "noStop" ? qsTr("This stop was not found; try the name as in the timetable")
            : qsTr("Fill in a stop or station in the settings of the widget")
        color: info.reason === "offline" ? "#f87171" : card.subTextColor
        font.pixelSize: card.unit
    }
    Label {
        visible: !!info.available && (info.departures || []).length === 0
        anchors.centerIn: parent
        text: qsTr("No departures soon")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 4
        model: info.departures || []
        delegate: RowLayout {
            width: ListView.view.width
            height: card.unit * 1.9
            spacing: 10
            opacity: modelData.cancelled ? 0.5 : 1
            Rectangle {
                Layout.preferredWidth: card.unit * 3.2
                Layout.preferredHeight: card.unit * 1.5
                radius: 6
                color: modelData.color || "#2a3442"
                Label {
                    anchors.centerIn: parent
                    width: parent.width - 4
                    horizontalAlignment: Text.AlignHCenter
                    textFormat: Text.PlainText
                    text: modelData.line
                    color: modelData.textColor || "#ffffff"
                    font.pixelSize: card.unit * 0.75
                    font.bold: true
                    elide: Text.ElideRight
                }
            }
            Label {
                Layout.fillWidth: true
                textFormat: Text.PlainText
                text: modelData.to + (modelData.track ? "  · " + qsTr("track %1").arg(modelData.track) : "")
                color: card.textColor
                font.pixelSize: card.unit * 0.85
                font.strikeout: modelData.cancelled
                elide: Text.ElideRight
            }
            Label {
                visible: modelData.delay > 0 && !modelData.cancelled
                text: "+" + modelData.delay
                color: "#f87171"
                font.pixelSize: card.unit * 0.75
                font.bold: true
            }
            Label {
                Layout.preferredWidth: card.unit * 3.4
                horizontalAlignment: Text.AlignRight
                text: modelData.cancelled ? qsTr("cancelled") : card.when(modelData.time)
                color: modelData.cancelled ? "#f87171" : modelData.realTime ? card.accent : card.textColor
                font.pixelSize: card.unit * 0.9
                font.bold: true
            }
        }
    }
}
