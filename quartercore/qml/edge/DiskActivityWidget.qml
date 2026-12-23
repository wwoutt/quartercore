// Disk activity: reading and writing per disk, live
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
        text: qsTr("Disk activity can't be read on this computer")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        RowLayout {
            Layout.fillWidth: true
            Label { text: "▼ " + (info.read || "–"); color: card.accent; font.pixelSize: card.unit * 1.3; font.bold: true }
            Item { Layout.fillWidth: true }
            Label { text: "▲ " + (info.write || "–"); color: "#fbbf24"; font.pixelSize: card.unit * 1.3; font.bold: true }
        }
        Repeater {
            model: info.disks || []
            delegate: ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                RowLayout {
                    Layout.fillWidth: true
                    Label {
                        text: modelData.name
                        color: card.textColor
                        font.pixelSize: card.unit * 0.85
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                    Label { text: modelData.read + "  " + modelData.write; color: card.subTextColor; font.pixelSize: card.unit * 0.75 }
                }
                Rectangle {
                    Layout.fillWidth: true
                    height: 5
                    radius: 2
                    color: "#18202a"
                    Rectangle { width: parent.width * modelData.readFill; height: parent.height; radius: 2; color: card.accent }
                }
                Rectangle {
                    Layout.fillWidth: true
                    height: 5
                    radius: 2
                    color: "#18202a"
                    Rectangle { width: parent.width * modelData.writeFill; height: parent.height; radius: 2; color: "#fbbf24" }
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
