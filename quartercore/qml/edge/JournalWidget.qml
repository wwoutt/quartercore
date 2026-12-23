// System log errors: how many errors the journal got lately, by program, and the newest ones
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
        spacing: 4
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: (info.count || 0) === 0 ? qsTr("No errors in the last %1 h").arg(info.hours || 1)
                : (info.count >= 500 ? qsTr("500+ errors") : qsTr("%1 errors").arg(info.count))
                  + " · " + qsTr("last %1 h").arg(info.hours || 1)
            color: (info.count || 0) === 0 ? "#4ade80" : card.accent
            font.pixelSize: card.unit * 1.3
            font.bold: true
        }
        Flow {
            Layout.fillWidth: true
            spacing: 6
            Repeater {
                model: info.sources || []
                delegate: Label {
                    textFormat: Text.PlainText
                    text: modelData.name + " " + modelData.count
                    color: card.textColor
                    font.pixelSize: card.unit * 0.8
                    background: Rectangle { color: "#18202a"; radius: 4 }
                    padding: 4
                }
            }
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 3
            model: info.latest || []
            delegate: Label {
                width: ListView.view.width
                // Plain text: log messages come from any program
                text: modelData.source + ": " + modelData.message
                textFormat: Text.PlainText
                color: card.subTextColor
                font.pixelSize: card.unit * 0.75
                elide: Text.ElideRight
                maximumLineCount: 1
            }
        }
    }
}
