// World clocks: the time in other time zones, with the day and the difference from here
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
        text: qsTr("Put time zones in the widget's settings, e.g. Europe/London")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    GridLayout {
        visible: !!info.available
        anchors.fill: parent
        readonly property int count: (info.clocks || []).length
        columns: Math.max(1, Math.min(count, Math.floor(width / (card.unit * 8))))
        rowSpacing: 6
        columnSpacing: 10
        Repeater {
            model: info.clocks || []
            delegate: ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 0
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: (modelData.night ? "🌙 " : "☀ ") + modelData.name
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.8
                    elide: Text.ElideRight
                }
                Label {
                    text: modelData.unknown ? qsTr("unknown zone") : modelData.time
                    color: modelData.unknown ? "#f87171" : card.textColor
                    font.pixelSize: modelData.unknown ? card.unit * 0.8 : card.unit * 1.8
                    font.bold: true
                }
                Label {
                    visible: !modelData.unknown
                    text: [modelData.day ? (modelData.day === "+1" ? qsTr("tomorrow") : qsTr("yesterday")) : "",
                           modelData.offset].filter(t => t).join(" · ")
                    color: card.accent
                    font.pixelSize: card.unit * 0.7
                }
            }
        }
    }
}
