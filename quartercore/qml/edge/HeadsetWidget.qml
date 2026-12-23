// Headset: battery, sidetone and its level, and the headset's profiles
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
        text: info.reason === "noDevices" ? qsTr("No headset found")
            : info.reason === "loading" ? "" : qsTr("The headset needs OpenLinkHub")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: card.unit * 0.5

        RowLayout {
            Layout.fillWidth: true
            Label {
                text: info.product || ""
                color: card.textColor
                font.pixelSize: card.unit * 1.1
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Label {
                text: !info.connected ? qsTr("off") : info.battery >= 0 ? info.battery + " %" : ""
                color: info.connected && info.battery >= 0 && info.battery <= 20 ? "#f87171" : card.accent
                font.pixelSize: card.unit * 1.4
                font.bold: true
            }
        }

        // Sidetone: hear your own voice
        RowLayout {
            visible: !!info.hasSidetone
            Layout.fillWidth: true
            spacing: 12
            Rectangle {
                Layout.preferredWidth: sidetoneLabel.implicitWidth + 40
                Layout.preferredHeight: 48
                radius: 10
                color: info.sidetone ? card.accent : sidetoneTouch.pressed ? "#243040" : "#18202a"
                border.color: info.sidetone ? card.accent : "#2a3442"
                Label {
                    id: sidetoneLabel
                    anchors.centerIn: parent
                    text: qsTr("Sidetone")
                    color: info.sidetone ? "#07090c" : card.textColor
                    font.pixelSize: card.unit * 1.1
                    font.bold: !!info.sidetone
                }
                MouseArea {
                    id: sidetoneTouch
                    anchors.fill: parent
                    enabled: !!info.connected
                    onClicked: edge.setHeadsetSidetone(info.serial, !info.sidetone)
                }
            }
            TouchSlider {
                Layout.fillWidth: true
                enabled: !!info.sidetone && !!info.connected
                opacity: enabled ? 1 : 0.4
                color: card.accent
                value: info.sidetoneValue || 0
                onReleased: v => edge.setHeadsetSidetoneValue(info.serial, v)
            }
        }

        Flow {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 10
            Repeater {
                model: info.profiles || []
                delegate: Rectangle {
                    width: profileName.implicitWidth + 40
                    height: 48
                    radius: 10
                    color: modelData.active ? card.accent : profileTouch.pressed ? "#243040" : "#18202a"
                    border.color: modelData.active ? card.accent : "#2a3442"
                    Label {
                        id: profileName
                        anchors.centerIn: parent
                        text: modelData.name
                        color: modelData.active ? "#07090c" : card.textColor
                        font.pixelSize: card.unit
                        font.bold: modelData.active
                    }
                    MouseArea {
                        id: profileTouch
                        anchors.fill: parent
                        enabled: !!info.connected
                        onClicked: if (!modelData.active) edge.setHeadsetProfile(info.serial, modelData.name)
                    }
                }
            }
        }
    }
}
