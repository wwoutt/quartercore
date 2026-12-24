// Speed test: latency, download and upload on a tap (Cloudflare's speed test); the last result stays
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    readonly property bool busy: ["latency", "download", "upload"].indexOf(info.phase) >= 0

    function figure(value) { return value === undefined || value === null ? "–" : Number(value).toLocaleString(Qt.locale(), "f", value >= 100 ? 0 : 1) }

    ColumnLayout {
        anchors.fill: parent
        spacing: 6

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 10
            Repeater {
                model: [
                    {label: qsTr("Download"), value: info.download, unit: "Mbit/s", active: info.phase === "download"},
                    {label: qsTr("Upload"), value: info.upload, unit: "Mbit/s", active: info.phase === "upload"},
                    {label: qsTr("Latency"), value: info.latency, unit: "ms", active: info.phase === "latency"}
                ]
                delegate: ColumnLayout {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    spacing: 0
                    Label {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData.label
                        color: modelData.active ? card.accent : card.subTextColor
                        font.pixelSize: card.unit * 0.75
                    }
                    Label {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        text: card.figure(modelData.value)
                        color: card.textColor
                        font.pixelSize: card.unit * (index < 2 ? 2 : 1.5)
                        font.bold: true
                        fontSizeMode: Text.HorizontalFit
                        minimumPixelSize: card.unit
                    }
                    Label {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData.unit
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.65
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 4
            radius: 2
            color: "#232b36"
            visible: card.busy
            Rectangle { width: parent.width * (info.progress || 0); height: parent.height; radius: 2; color: card.accent }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: card.unit * 2.2
            radius: 10
            color: card.busy ? "#18202a" : touch.pressed ? Qt.darker(card.accent, 1.3) : card.accent
            Label {
                anchors.centerIn: parent
                text: card.busy ? qsTr("Testing…")
                    : info.phase === "error" ? qsTr("Failed: try again")
                    : info.at ? qsTr("Test again (last %1)").arg(new Date(info.at * 1000).toLocaleTimeString(Qt.locale(), "HH:mm"))
                    : qsTr("Start the speed test")
                color: card.busy ? card.subTextColor : "#07090c"
                font.pixelSize: card.unit * 0.85
                font.bold: true
            }
            MouseArea {
                id: touch
                anchors.fill: parent
                enabled: !card.busy
                onClicked: edge.startSpeedTest()
            }
        }
    }
}
