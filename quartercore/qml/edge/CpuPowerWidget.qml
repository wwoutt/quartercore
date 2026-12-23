// CPU power: watts of the processor (RAPL), its parts and a graph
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
        text: info.reason === "noAccess"
              ? qsTr("Only root may read the CPU power. Run tools/allow-cpu-power.sh once with sudo to allow it (see the README).")
              : qsTr("This processor doesn't report its power (no RAPL)")
        color: card.subTextColor
        font.pixelSize: card.unit * 0.95
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 4
        RowLayout {
            Layout.fillWidth: true
            Label {
                text: info.watts || ""
                color: card.accent
                font.pixelSize: card.unit * 2.4
                font.bold: true
            }
            Item { Layout.fillWidth: true }
            Column {
                Repeater {
                    model: info.parts || []
                    delegate: Label {
                        anchors.right: parent.right
                        text: card.partName(modelData.name) + "  " + modelData.watts
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.8
                    }
                }
            }
        }
        MiniGraph {
            Layout.fillWidth: true
            Layout.fillHeight: true
            values: info.history || []
            color: card.accent
            slots: card.settings.historySeconds || 60
        }
    }
    function partName(name) {
        return name === "Cores" ? qsTr("Cores") : name === "Graphics" ? qsTr("Graphics")
            : name === "Memory" ? qsTr("Memory") : name === "Platform" ? qsTr("Platform") : name
    }
}
