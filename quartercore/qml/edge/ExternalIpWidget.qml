// External IP: the address the internet sees, the provider and the place; can stay hidden until tapped
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    property bool shown: false
    Timer { id: hideAgain; interval: 15000; onTriggered: card.shown = false }

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "offline" ? qsTr("No internet connection") : ""
        color: "#f87171"
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 2
        Item { Layout.fillHeight: true }
        Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: info.hidden && !card.shown ? (info.masked || "") : (info.ip || "")
            color: card.accent
            font.pixelSize: card.unit * 1.9
            font.bold: true
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: card.unit
            MouseArea {
                anchors.fill: parent
                enabled: !!info.hidden
                onClicked: { card.shown = !card.shown; if (card.shown) hideAgain.restart() }
            }
        }
        Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: info.provider || ""
            visible: !!info.provider
            color: card.textColor
            font.pixelSize: card.unit
            elide: Text.ElideRight
        }
        Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: [info.city, info.country, info.asn].filter(t => t).join("  ·  ")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.75
            elide: Text.ElideRight
        }
        Label {
            visible: !!info.changedAt
            Layout.fillWidth: true
            text: qsTr("Changed at %1").arg(new Date((info.changedAt || 0) * 1000).toLocaleString(Qt.locale(), "d MMM HH:mm"))
            color: "#fbbf24"
            font.pixelSize: card.unit * 0.7
        }
        Label {
            visible: !!info.hidden && !card.shown
            Layout.fillWidth: true
            text: qsTr("Tap to show")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.65
        }
        Item { Layout.fillHeight: true }
    }
}
