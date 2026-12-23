// Logins: logins, sudo use and failed attempts of the last hours, from the system log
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
        text: info.reason === "loading" ? "" : qsTr("The system log can't be read (no journalctl)")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: [{ "label": qsTr("Logins"), "value": info.login || 0, "bad": false },
                        { "label": qsTr("sudo"), "value": info.sudo || 0, "bad": false },
                        { "label": qsTr("Failed"), "value": info.failed || 0, "bad": (info.failed || 0) > 0 }]
                delegate: Rectangle {
                    Layout.fillWidth: true
                    height: card.unit * 3.2
                    radius: 8
                    color: modelData.bad ? "#7f1d1d" : "#18202a"
                    border.color: modelData.bad ? "#f87171" : "#2a3442"
                    Column {
                        anchors.centerIn: parent
                        Label {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: modelData.value
                            color: modelData.bad ? "#fecaca" : card.accent
                            font.pixelSize: card.unit * 1.4
                            font.bold: true
                        }
                        Label {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: modelData.label
                            color: card.subTextColor
                            font.pixelSize: card.unit * 0.75
                        }
                    }
                }
            }
        }
        Label {
            text: qsTr("last %1 h").arg(info.hours || 24)
            color: card.subTextColor
            font.pixelSize: card.unit * 0.75
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 3
            model: info.latest || []
            delegate: Label {
                width: ListView.view.width
                // Plain text: these lines come from the system log
                textFormat: Text.PlainText
                text: modelData.time + "  " + modelData.source + ": " + modelData.message
                color: modelData.kind === "failed" ? "#fca5a5" : card.subTextColor
                font.pixelSize: card.unit * 0.72
                elide: Text.ElideRight
                maximumLineCount: 1
            }
        }
    }
}
