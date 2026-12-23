// A bar per CPU core: load (widget 37) or clock speed (widget 38)
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    property bool clocks: false
    title: settings.headerText || ""

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: card.clocks ? qsTr("The clock speeds can't be read on this computer")
                          : qsTr("The core loads can't be read on this computer")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        RowLayout {
            Layout.fillWidth: true
            Label {
                text: info.average || ""
                color: card.accent
                font.pixelSize: card.unit * 1.8
                font.bold: true
            }
            Item { Layout.fillWidth: true }
            Label {
                text: card.clocks ? qsTr("highest %1").arg(info.highest || "")
                                  : qsTr("%1 cores").arg((info.cores || []).length)
                color: card.subTextColor
                font.pixelSize: card.unit * 0.85
            }
        }
        Row {
            id: bars
            Layout.fillWidth: true
            Layout.fillHeight: true
            readonly property int count: Math.max(1, (info.cores || []).length)
            spacing: count > 24 ? 2 : 4
            Repeater {
                model: info.cores || []
                delegate: Item {
                    width: (bars.width - bars.spacing * (bars.count - 1)) / bars.count
                    height: bars.height
                    Rectangle {
                        anchors.fill: parent
                        radius: 3
                        color: "#18202a"
                    }
                    Rectangle {
                        anchors.bottom: parent.bottom
                        width: parent.width
                        height: parent.height * Math.max(0, Math.min(1, modelData.fill))
                        radius: 3
                        color: !card.clocks && modelData.value >= 90 ? "#f87171" : card.accent
                    }
                    // The value inside the bar when there is room
                    Label {
                        visible: parent.width >= 26
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 2
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: modelData.value
                        color: "#07090c"
                        font.pixelSize: Math.min(card.unit * 0.75, parent.width / 2.6)
                        font.bold: true
                    }
                }
            }
        }
    }
}
