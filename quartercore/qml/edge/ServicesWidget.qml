// Services: green when a chosen systemd service runs, red when it failed or stopped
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
        text: info.reason === "noServices" ? qsTr("Choose the services in the widget's settings")
            : info.reason === "loading" ? "" : qsTr("Services need systemd")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    Flow {
        id: flow
        visible: !!info.available
        anchors.fill: parent
        spacing: 8
        Repeater {
            model: info.services || []
            delegate: Rectangle {
                readonly property color tint: modelData.level === "ok" ? card.accent
                    : modelData.level === "busy" ? "#fbbf24" : "#f87171"
                width: Math.max(flow.width / 2 - 4, 120)
                height: card.unit * 3
                radius: 8
                color: modelData.level === "ok" ? "#18202a" : modelData.level === "busy" ? "#713f12" : "#7f1d1d"
                border.color: tint
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 8
                    Rectangle { width: 12; height: 12; radius: 6; color: parent.parent.tint }
                    Column {
                        Layout.fillWidth: true
                        Label {
                            width: parent.width
                            text: modelData.name + (modelData.user ? " " + qsTr("(user)") : "")
                            color: card.textColor
                            font.pixelSize: card.unit * 0.9
                            font.bold: true
                            elide: Text.ElideRight
                        }
                        Label {
                            width: parent.width
                            text: modelData.state === "missing" ? qsTr("not installed") : modelData.state
                            color: card.subTextColor
                            font.pixelSize: card.unit * 0.75
                        }
                    }
                }
            }
        }
    }
}
