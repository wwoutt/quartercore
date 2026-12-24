// Date with week number: the day, the ISO week and how far the year is
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    readonly property var day: info.year ? new Date(info.year, info.month - 1, info.day) : new Date()

    RowLayout {
        anchors.fill: parent
        spacing: card.unit
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            Label {
                text: card.day.toLocaleDateString(Qt.locale(), "dddd")
                color: card.subTextColor
                font.pixelSize: card.unit * 1.1
            }
            Label {
                Layout.fillWidth: true
                text: card.day.toLocaleDateString(Qt.locale(), "d MMMM yyyy")
                color: card.textColor
                font.pixelSize: card.unit * 1.7
                font.bold: true
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: 10
            }
            Label {
                text: qsTr("Day %1 of %2").arg(info.dayOfYear || 0).arg(info.daysInYear || 365)
                color: card.subTextColor
                font.pixelSize: card.unit * 0.8
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.topMargin: 4
                height: card.unit * 0.4
                radius: height / 2
                color: "#18202a"
                Rectangle {
                    width: parent.width * (info.yearPart || 0)
                    height: parent.height
                    radius: parent.radius
                    color: card.accent
                }
            }
        }
        Rectangle {
            Layout.preferredWidth: card.unit * 5
            Layout.preferredHeight: card.unit * 5
            radius: 12
            color: "#18202a"
            border.color: card.accent
            border.width: 2
            Column {
                anchors.centerIn: parent
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: qsTr("Week")
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.8
                }
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: info.week || ""
                    color: card.accent
                    font.pixelSize: card.unit * 2.4
                    font.bold: true
                }
            }
        }
    }
}
