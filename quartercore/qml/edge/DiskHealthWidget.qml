// Disk health: SMART of every drive (through UDisks2), worst first
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    function reasonText(d) {
        switch (d.reason) {
        case "failing": return qsTr("SMART says this drive is failing")
        case "criticalWarning": return qsTr("The drive gives a critical warning")
        case "noSpare": return qsTr("Spare blocks used up")
        case "badSectors": return qsTr("%1 reallocated sectors").arg(d.count)
        case "mediaErrors": return qsTr("%1 media errors").arg(d.count)
        case "wornOut": return qsTr("%1 % of its life used").arg(d.count)
        }
        return ""
    }
    function detailText(d) {
        var parts = []
        if (d.temperature) parts.push(d.temperature)
        if (d.hours !== undefined && d.hours !== null) parts.push(qsTr("%1 h on").arg(d.hours))
        if (d.worn !== undefined && d.worn !== null) parts.push(qsTr("%1 % worn").arg(d.worn))
        if (d.level === "none") parts.push(qsTr("no SMART"))
        return parts.join(" · ")
    }

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "loading" ? "" : qsTr("Disk health needs UDisks2 (udisksd)")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 6
        model: info.drives || []
        delegate: Rectangle {
            width: ListView.view.width
            height: column.implicitHeight + 12
            radius: 8
            color: modelData.level === "fail" ? "#7f1d1d" : modelData.level === "warn" ? "#713f12" : "#18202a"
            border.color: modelData.level === "fail" ? "#f87171" : modelData.level === "warn" ? "#fbbf24" : "#2a3442"
            ColumnLayout {
                id: column
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                anchors.margins: 10
                spacing: 2
                RowLayout {
                    Layout.fillWidth: true
                    Label {
                        text: modelData.model
                        color: card.textColor
                        font.pixelSize: card.unit * 0.95
                        font.bold: true
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                    Label {
                        text: modelData.level === "fail" ? qsTr("Failing") : modelData.level === "warn" ? qsTr("Watch")
                            : modelData.level === "ok" ? qsTr("Healthy") : ""
                        color: modelData.level === "ok" ? card.accent : "#ffffff"
                        font.pixelSize: card.unit * 0.95
                        font.bold: true
                    }
                }
                Label {
                    visible: text !== ""
                    text: card.reasonText(modelData)
                    color: "#fde68a"
                    font.pixelSize: card.unit * 0.8
                }
                Label {
                    text: card.detailText(modelData)
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.75
                }
            }
        }
    }
}
