// RGB brightness: one slider for every device with a brightness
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
        text: info.reason === "noDevices" ? qsTr("No devices with a brightness found")
            : info.reason === "loading" ? "" : qsTr("RGB lighting needs OpenLinkHub")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: card.unit * 0.5
        RowLayout {
            Layout.fillWidth: true
            Label {
                text: Math.round(bar.shown) + " %"
                color: card.accent
                font.pixelSize: card.unit * 2.4
                font.bold: true
            }
            Item { Layout.fillWidth: true }
            Label {
                text: qsTr("%1 devices").arg(info.count || 0)
                color: card.subTextColor
                font.pixelSize: card.unit * 0.9
            }
        }
        TouchSlider {
            id: bar
            Layout.fillWidth: true
            color: card.accent
            value: info.value || 0
            // Only on release: a drag would send a change for every step
            onReleased: v => edge.setAllBrightness(v)
        }
        Item { Layout.fillHeight: true }
    }
}
