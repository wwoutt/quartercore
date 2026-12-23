// Recording: start or stop recording and save the replay, in OBS (obs-websocket) or gpu-screen-recorder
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
        text: info.reason === "password"
              ? qsTr("OBS asks for a password: put the WebSocket password in the widget's settings")
              : qsTr("Start OBS (with Tools → WebSocket Server Settings on) or gpu-screen-recorder with a replay")
        color: card.subTextColor
        font.pixelSize: card.unit * 0.95
    }

    RowLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 10
        Rectangle {
            visible: info.tool === "obs"
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: 12
            color: info.recording ? "#7f1d1d" : recordTouch.pressed ? "#243040" : "#18202a"
            border.color: card.accent
            border.width: 3
            Column {
                anchors.centerIn: parent
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: card.unit * 2; height: width
                    radius: info.recording ? 4 : width / 2
                    color: card.accent
                }
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: info.recording ? qsTr("Stop recording") : qsTr("Record")
                    color: card.textColor
                    font.pixelSize: card.unit
                    font.bold: true
                }
            }
            MouseArea { id: recordTouch; anchors.fill: parent; onClicked: edge.toggleRecording() }
        }
        Rectangle {
            visible: !!info.replay
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: 12
            color: replayTouch.pressed ? card.accent : "#18202a"
            border.color: "#2a3442"
            Column {
                anchors.centerIn: parent
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "⟲"
                    color: card.textColor
                    font.pixelSize: card.unit * 2
                }
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: qsTr("Save replay")
                    color: card.textColor
                    font.pixelSize: card.unit
                    font.bold: true
                }
            }
            MouseArea { id: replayTouch; anchors.fill: parent; onClicked: edge.saveReplay() }
        }
        Label {
            visible: info.tool === "obs" && !info.replay
            Layout.preferredWidth: parent.width / 3
            wrapMode: Text.WordWrap
            text: qsTr("Start the replay buffer in OBS for a replay button")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.75
        }
    }
}
