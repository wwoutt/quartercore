// Swap and zram: how much swap is used, and how well zram compresses
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available || !info.hasSwap
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: !info.available ? qsTr("Swap can't be read on this computer") : qsTr("This computer has no swap")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available && !!info.hasSwap
        anchors.fill: parent
        spacing: 6
        RowLayout {
            Layout.fillWidth: true
            Label {
                text: Math.round(info.percent || 0) + " %"
                color: card.accent
                font.pixelSize: card.unit * 2.2
                font.bold: true
            }
            Item { Layout.fillWidth: true }
            Label {
                text: (info.used || "") + " / " + (info.size || "")
                color: card.subTextColor
                font.pixelSize: card.unit * 0.9
            }
        }
        Repeater {
            model: info.devices || []
            delegate: ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                RowLayout {
                    Layout.fillWidth: true
                    Label { text: modelData.name; color: card.textColor; font.pixelSize: card.unit * 0.85; Layout.fillWidth: true }
                    Label { text: modelData.used + " / " + modelData.size; color: card.subTextColor; font.pixelSize: card.unit * 0.75 }
                }
                Rectangle {
                    Layout.fillWidth: true
                    height: 8
                    radius: 4
                    color: "#18202a"
                    Rectangle { width: parent.width * modelData.fill; height: parent.height; radius: 4; color: card.accent }
                }
            }
        }
        Label {
            visible: !!info.zram
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: qsTr("zram: compressed %1, takes %2 of memory").arg(info.ratio || "–").arg(info.zramMemory || "")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.8
        }
        Item { Layout.fillHeight: true }
    }
}
