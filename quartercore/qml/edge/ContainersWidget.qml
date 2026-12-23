// Containers: the user's podman (or docker) containers, running ones first
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available || (info.count || 0) === 0
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "loading" ? "" : !info.available ? qsTr("No podman or docker found")
            : qsTr("No containers")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available && (info.count || 0) > 0
        anchors.fill: parent
        spacing: 4
        Label {
            text: qsTr("%1 of %2 running").arg(info.running || 0).arg(info.count || 0)
            color: card.accent
            font.pixelSize: card.unit * 1.3
            font.bold: true
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 4
            model: info.containers || []
            delegate: RowLayout {
                width: ListView.view.width
                spacing: 8
                Rectangle {
                    width: 10; height: 10; radius: 5
                    color: modelData.level === "ok" ? card.accent : modelData.level === "fail" ? "#f87171" : "#6b7280"
                }
                Column {
                    Layout.fillWidth: true
                    Label {
                        width: parent.width
                        text: modelData.name
                        color: card.textColor
                        font.pixelSize: card.unit * 0.9
                        elide: Text.ElideRight
                    }
                    Label {
                        width: parent.width
                        text: modelData.image + " · " + modelData.status
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.7
                        elide: Text.ElideRight
                    }
                }
            }
        }
    }
}
