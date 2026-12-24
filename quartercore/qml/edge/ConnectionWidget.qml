// Wifi and connection: network name, signal bars, speed and band, or the wired link and its speed
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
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
        text: info.reason === "offline" ? qsTr("No network connection") : qsTr("The connection can't be read")
        color: info.reason === "offline" ? "#f87171" : card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 8

        RowLayout {
            visible: !!info.wifi
            Layout.fillWidth: true
            spacing: 12
            Row {
                spacing: 3
                Layout.alignment: Qt.AlignBottom
                Repeater {
                    model: 4
                    delegate: Rectangle {
                        anchors.bottom: parent.bottom
                        width: card.unit * 0.45
                        height: card.unit * (0.6 + index * 0.45)
                        radius: 2
                        color: info.wifi && index < info.wifi.bars ? card.accent : "#2a3442"
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: info.wifi ? (info.wifi.ssid || qsTr("Wifi")) : ""
                    color: card.textColor
                    font.pixelSize: card.unit * 1.2
                    font.bold: true
                    elide: Text.ElideRight
                }
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: info.wifi ? [info.wifi.signal + " %", info.wifi.band, info.wifi.rate, info.wifi.security]
                                      .filter(t => t && t !== " %").join("  ·  ") : ""
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.75
                    elide: Text.ElideRight
                }
                Label {
                    visible: !!(info.wifi && info.wifi.ip)
                    textFormat: Text.PlainText
                    text: info.wifi ? info.wifi.ip : ""
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.7
                }
            }
        }

        Repeater {
            model: info.wired || []
            delegate: RowLayout {
                Layout.fillWidth: true
                spacing: 12
                Label { text: "🔌"; font.pixelSize: card.unit * 1.3 }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    Label {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        text: qsTr("Wired") + (modelData.speed ? "  ·  " + (modelData.speed >= 1000
                              ? (modelData.speed / 1000) + " Gbit/s" : modelData.speed + " Mbit/s") : "")
                        color: card.textColor
                        font.pixelSize: card.unit * 1.1
                        font.bold: true
                        elide: Text.ElideRight
                    }
                    Label {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        text: [modelData.name, modelData.ip].filter(t => t).join("  ·  ")
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.75
                        elide: Text.ElideRight
                    }
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
