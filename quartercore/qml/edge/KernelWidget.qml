// Kernel and drivers: the running kernel, the driver of every graphics card and whether a restart is needed
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        Label {
            Layout.fillWidth: true
            text: info.kernel || ""
            color: card.accent
            font.pixelSize: card.unit * 1.2
            font.bold: true
            elide: Text.ElideRight
        }
        Repeater {
            model: info.gpus || []
            delegate: ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                RowLayout {
                    Layout.fillWidth: true
                    Rectangle { width: 10; height: 10; radius: 5; color: modelData.ok ? card.accent : "#f87171" }
                    Label { text: modelData.name; color: card.textColor; font.pixelSize: card.unit; font.bold: true }
                    Label {
                        text: modelData.driver + (modelData.version ? " " + modelData.version : "")
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.9
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                }
                Label {
                    visible: !!modelData.newer
                    text: qsTr("Version %1 is installed: restart to use it").arg(modelData.newer)
                    color: "#fbbf24"
                    font.pixelSize: card.unit * 0.8
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
