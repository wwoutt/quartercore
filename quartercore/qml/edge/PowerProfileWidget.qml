// Power profile: power saver, balanced or performance (power-profiles-daemon), one tap to switch
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    function profileName(p) {
        return p === "power-saver" ? qsTr("Power saver") : p === "balanced" ? qsTr("Balanced")
            : p === "performance" ? qsTr("Performance") : p
    }

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "loading" ? "" : qsTr("Power profiles need power-profiles-daemon (or tuned-ppd)")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    RowLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 8
        Repeater {
            model: info.profiles || []
            delegate: Rectangle {
                readonly property bool active: modelData === info.active
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 10
                color: active ? card.accent : touch.pressed ? "#243040" : "#18202a"
                border.color: active ? card.accent : "#2a3442"
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 10
                    Label {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: modelData === "power-saver" ? "🍃" : modelData === "balanced" ? "⚖" : "🚀"
                        font.pixelSize: card.unit * 1.6
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        // Long words (Dutch "Energiebesparing") shrink to fit the button
                        fontSizeMode: Text.HorizontalFit
                        minimumPixelSize: 9
                        text: card.profileName(modelData)
                        color: parent.parent.active ? "#07090c" : card.textColor
                        font.pixelSize: card.unit * 0.85
                        font.bold: parent.parent.active
                    }
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    onClicked: if (!parent.active) edge.setPowerProfile(modelData)
                }
            }
        }
    }
}
