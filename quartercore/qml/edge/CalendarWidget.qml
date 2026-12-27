// Calendar: this month, with buttons for the previous and next month
// Author: wwoutt (2026-11-10), written by Claude (Anthropic)
// License: GPL-3.0 or later
// Modified by wwoutt, 2026-12-27: week numbers

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    readonly property bool sundayFirst: (settings.weekStart || 0) === 1
    property date today: new Date()
    property int year: today.getFullYear()
    property int month: today.getMonth() + 1
    readonly property var cells: edge.calendar(year, month, sundayFirst)
    readonly property bool weekNumbers: !!settings.weekNumbers
    // With week numbers each row starts with one: the ISO week of the row's Monday
    readonly property var gridCells: {
        if (!weekNumbers) return cells
        const out = []
        for (let i = 0; i < cells.length; i++) {
            if (i % 7 === 0) out.push({week: cells[Math.min(cells.length - 1, i + (sundayFirst ? 1 : 0))].week})
            out.push(cells[i])
        }
        return out
    }
    Timer { interval: 60000; running: true; repeat: true; onTriggered: card.today = new Date() }

    function step(delta) {
        let m = month + delta, y = year
        if (m < 1) { m = 12; y-- } else if (m > 12) { m = 1; y++ }
        month = m; year = y
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 4
        RowLayout {
            Layout.fillWidth: true
            ToolButton { icon.name: "go-previous"; onClicked: card.step(-1) }
            Label {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: Qt.locale().standaloneMonthName(card.month - 1) + " " + card.year
                color: card.textColor
                font.pixelSize: card.unit * 1.3
                font.bold: true
            }
            ToolButton { icon.name: "go-next"; onClicked: card.step(1) }
        }
        GridLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            columns: card.weekNumbers ? 8 : 7
            rowSpacing: 0
            columnSpacing: 0
            Repeater {
                // Locale day 0 is Sunday; with week numbers an empty first column
                model: card.weekNumbers ? 8 : 7
                delegate: Label {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    text: card.weekNumbers && index === 0 ? ""
                        : Qt.locale().dayName((index - (card.weekNumbers ? 1 : 0) + (card.sundayFirst ? 0 : 1)) % 7,
                                              Locale.ShortFormat)
                    color: card.subTextColor
                    font.pixelSize: card.unit
                }
            }
            Repeater {
                model: card.gridCells
                delegate: Rectangle {
                    readonly property bool weekCell: modelData.day === undefined
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 6
                    color: modelData.today ? card.accent : "transparent"
                    Label {
                        anchors.centerIn: parent
                        text: parent.weekCell ? modelData.week : modelData.day
                        color: parent.weekCell ? card.accent : modelData.today ? "#07090c" : modelData.muted ? "#4b5563"
                             : modelData.weekend ? card.subTextColor : card.textColor
                        font.pixelSize: card.unit * (parent.weekCell ? 0.8 : 1.05)
                        font.bold: !!modelData.today
                    }
                }
            }
        }
    }
}
