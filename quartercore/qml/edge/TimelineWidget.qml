// Today's agenda as a timeline: the hours down, appointments as blocks, a line at the time now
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
        text: info.reason === "loading" ? ""
            : info.reason === "noSource" ? qsTr("Put a calendar link (iCal) or a Home Assistant calendar in the widget's settings")
            : info.reason === "badUrl" ? qsTr("The calendar link must start with https:// or webcal://")
            : info.reason === "refused" ? qsTr("The calendar link was refused")
            : info.reason === "notCalendar" ? qsTr("The link doesn't give a calendar")
            : info.reason === "noHa" ? qsTr("Set the Home Assistant address and token in the settings")
            : info.reason === "haError" ? qsTr("Home Assistant doesn't give this calendar")
            : qsTr("The calendar can't be reached")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 4
        Flow {
            Layout.fillWidth: true
            spacing: 4
            visible: (info.allDay || []).length > 0
            Repeater {
                model: info.allDay || []
                delegate: Rectangle {
                    width: dayLabel.implicitWidth + 12
                    height: dayLabel.implicitHeight + 4
                    radius: 4
                    color: Qt.darker(card.accent, 2.2)
                    Label {
                        id: dayLabel
                        anchors.centerIn: parent
                        textFormat: Text.PlainText
                        text: modelData
                        color: card.textColor
                        font.pixelSize: card.unit * 0.7
                    }
                }
            }
        }
        Item {
            id: day
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            readonly property real span: Math.max(60, (info.to || 1200) - (info.from || 480))
            function yOf(minute) { return (minute - (info.from || 0)) / span * height }
            readonly property real gutter: card.unit * 2.6

            Repeater {
                model: Math.round(day.span / 60) + 1
                delegate: Item {
                    y: day.yOf((info.from || 0) + index * 60)
                    width: day.width
                    Rectangle { x: day.gutter; width: day.width - day.gutter; height: 1; color: "#232b36" }
                    Label {
                        y: -height / 2
                        text: Math.floor(((info.from || 0) + index * 60) / 60) + ":00"
                        visible: index < Math.round(day.span / 60)
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.6
                    }
                }
            }
            Repeater {
                model: info.events || []
                delegate: Rectangle {
                    readonly property real laneWidth: (day.width - day.gutter - 4) / (info.lanes || 1)
                    x: day.gutter + 2 + modelData.lane * laneWidth
                    y: day.yOf(modelData.start) + 1
                    width: laneWidth - 3
                    height: Math.max(card.unit * 0.9, day.yOf(modelData.end) - day.yOf(modelData.start) - 2)
                    radius: 4
                    color: Qt.darker(card.accent, modelData.end <= info.now ? 3.2 : 1.8)
                    border.color: card.accent
                    clip: true
                    Column {
                        x: 4
                        width: parent.width - 8
                        Label {
                            width: parent.width
                            textFormat: Text.PlainText
                            text: modelData.summary
                            color: card.textColor
                            font.pixelSize: card.unit * 0.7
                            font.bold: true
                            elide: Text.ElideRight
                        }
                        Label {
                            width: parent.width
                            visible: parent.parent.height > card.unit * 1.8
                            text: modelData.time
                            color: card.textColor
                            opacity: 0.75
                            font.pixelSize: card.unit * 0.6
                        }
                    }
                }
            }
            Rectangle {
                visible: info.now >= info.from && info.now <= info.to
                x: day.gutter - 4
                y: day.yOf(info.now || 0)
                width: day.width - day.gutter + 4
                height: 2
                color: "#f87171"
                Rectangle { x: -3; y: -3; width: 8; height: 8; radius: 4; color: "#f87171" }
            }
            Label {
                visible: (info.events || []).length === 0
                anchors.centerIn: parent
                text: qsTr("Nothing planned today")
                color: card.subTextColor
                font.pixelSize: card.unit * 0.9
            }
        }
    }
}
