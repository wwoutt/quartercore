// Energy: what the computer used today, this week and this month, with the cost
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
        text: qsTr("No power supply that measures its power found")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: card.unit * 0.4

        Repeater {
            model: info.rows || []
            delegate: RowLayout {
                Layout.fillWidth: true
                Label {
                    text: modelData.period === "today" ? qsTr("Today")
                        : modelData.period === "week" ? qsTr("This week") : qsTr("This month")
                    color: card.subTextColor
                    font.pixelSize: card.unit
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                }
                Label {
                    text: modelData.cost || modelData.kwh
                    color: index === 0 ? card.accent : card.textColor
                    font.pixelSize: card.unit * (index === 0 ? 1.8 : 1.2)
                    font.bold: true
                }
                Label {
                    visible: !!modelData.cost
                    text: modelData.kwh
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.85
                    Layout.preferredWidth: card.unit * 5.5
                    horizontalAlignment: Text.AlignRight
                }
            }
        }
        Item { Layout.fillHeight: true }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: info.measuring ? qsTr("Counted while Quartercore runs")
                                 : qsTr("Not measuring now: no data from the power supply")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.8
        }
    }
}
