// What is connected to the LED ports, which OpenLinkHub can't see by itself
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Frame {
    id: ports
    property var controller
    readonly property var device: backend.active
    visible: (ports.device.hubs || []).length + (ports.device.ledPorts || []).length > 0
    Layout.fillWidth: true
    GridLayout {
        anchors.fill: parent
        columns: 3
        columnSpacing: 16
        rowSpacing: 10
        Label { text: qsTr("Connected lighting"); font.bold: true; Layout.columnSpan: 3 }
        Label {
            text: qsTr("These ports can't tell what is connected, so choose it here.")
            opacity: 0.6
            Layout.columnSpan: 3
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Repeater {
            model: (ports.device.hubs || []).length
            delegate: RowLayout {
                id: hub
                required property int index
                readonly property var row: (ports.device.hubs || [])[index] || {}
                Layout.columnSpan: 3
                Layout.fillWidth: true
                spacing: 16
                Label {
                    Layout.preferredWidth: 140
                    text: (ports.device.hubs || []).length > 1 ? qsTr("LED port %1").arg((hub.row.port || 0) + 1) : qsTr("RGB hub")
                }
                Choice {
                    objectName: "hubType" + hub.index
                    options: ports.device.ledTypes || []
                    current: hub.row.type || 0
                    onChosen: value => ports.controller.setHubType(hub.row.port, value)
                }
                Label { text: qsTr("Amount") }
                ComboBox {
                    objectName: "hubAmount" + hub.index
                    enabled: !!hub.row.type
                    model: ports.device.ledAmounts || []
                    currentIndex: (ports.device.ledAmounts || []).indexOf(hub.row.amount)
                    onActivated: index => ports.controller.setHubAmount(hub.row.port, ports.device.ledAmounts[index])
                }
            }
        }
        Repeater {
            model: (ports.device.ledPorts || []).length
            delegate: RowLayout {
                id: port
                required property int index
                readonly property var row: (ports.device.ledPorts || [])[index] || {}
                Layout.columnSpan: 3
                Layout.fillWidth: true
                spacing: 16
                Label { Layout.preferredWidth: 140; text: port.row.name || "" }
                Choice {
                    options: ports.device.ledTypes || []
                    current: port.row.type || 0
                    onChosen: value => ports.controller.setLedPort(port.row.port, value)
                }
            }
        }
    }
}
