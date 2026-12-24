// VPN and Tailscale: whether a VPN is on, Tailscale's state and peers; NetworkManager VPNs switch on a tap
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    readonly property var tailscale: info.tailscale || null

    function tailscaleText(state) {
        return state === "Running" ? qsTr("Connected")
            : state === "NeedsLogin" ? qsTr("Needs a login")
            : state === "Stopped" ? qsTr("Off")
            : state === "Starting" ? qsTr("Starting…")
            : qsTr("Not running")
    }

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: qsTr("No VPN found (Tailscale or a NetworkManager VPN)")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6

        Label {
            Layout.fillWidth: true
            text: info.secure ? "🔒 " + qsTr("VPN on") : "🔓 " + qsTr("No VPN on")
            color: info.secure ? card.accent : card.subTextColor
            font.pixelSize: card.unit * 1.2
            font.bold: true
        }

        RowLayout {
            visible: !!card.tailscale
            Layout.fillWidth: true
            spacing: 8
            Rectangle {
                Layout.preferredWidth: card.unit * 0.6
                Layout.preferredHeight: card.unit * 0.6
                radius: width / 2
                color: card.tailscale && card.tailscale.state === "Running" ? card.accent : "#4b5563"
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: "Tailscale: " + card.tailscaleText(card.tailscale ? card.tailscale.state : "")
                    color: card.textColor
                    font.pixelSize: card.unit * 0.85
                    elide: Text.ElideRight
                }
                Label {
                    visible: !!(card.tailscale && card.tailscale.state === "Running")
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: card.tailscale ? [qsTr("%1 of %2 devices online").arg(card.tailscale.online).arg(card.tailscale.peers),
                                            card.tailscale.ip,
                                            card.tailscale.exitNode ? qsTr("exit node %1").arg(card.tailscale.exitNode) : ""]
                                           .filter(t => t).join("  ·  ") : ""
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.7
                    elide: Text.ElideRight
                }
            }
        }

        Repeater {
            model: info.connections || []
            delegate: Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: card.unit * 2
                radius: 8
                color: touch.pressed ? "#243040" : modelData.active ? Qt.darker(card.accent, 2.6) : "#18202a"
                border.color: modelData.active ? card.accent : "#2a3442"
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 8
                    anchors.rightMargin: 8
                    Label {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        text: modelData.name
                        color: card.textColor
                        font.pixelSize: card.unit * 0.8
                        elide: Text.ElideRight
                    }
                    Label {
                        text: modelData.active ? qsTr("On") : qsTr("Off")
                        color: modelData.active ? card.accent : card.subTextColor
                        font.pixelSize: card.unit * 0.75
                        font.bold: true
                    }
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    onClicked: edge.toggleVpn(modelData.uuid, modelData.active)
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
