// Discord: the voice channel you're in, who's there, and buttons to mute and deafen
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
        text: info.reason === "noClient" ? qsTr("Make an app at discord.com/developers and put its client ID and secret in the widget's settings")
            : info.reason === "notRunning" ? qsTr("Discord isn't running")
            : info.reason === "badClient" ? qsTr("Discord doesn't know this client ID")
            : info.reason === "badSecret" ? qsTr("Discord doesn't accept this client secret")
            : info.reason === "denied" ? qsTr("Allow Quartercore in the window Discord shows")
            : info.reason === "network" ? qsTr("Discord can't be reached") : ""
        color: card.subTextColor
        font.pixelSize: card.unit * 0.95
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: info.inChannel ? "🔊 " + info.channel : qsTr("Not in a voice channel")
            color: info.inChannel ? card.textColor : card.subTextColor
            font.pixelSize: card.unit * 1.1
            font.bold: !!info.inChannel
            elide: Text.ElideRight
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: info.people || []
            delegate: Label {
                width: ListView.view.width
                textFormat: Text.PlainText
                text: modelData.name + (modelData.deaf ? "  🔇" : modelData.muted ? "  🎙̸" : "")
                color: card.textColor
                font.pixelSize: card.unit * 0.85
                elide: Text.ElideRight
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: card.unit * 2.6
            spacing: 8
            Repeater {
                model: [{ "kind": "mute", "on": !!info.mute }, { "kind": "deaf", "on": !!info.deaf }]
                delegate: Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 10
                    color: modelData.on ? "#7f1d1d" : touch.pressed ? "#243040" : "#18202a"
                    border.color: modelData.on ? "#f87171" : card.accent
                    Label {
                        anchors.centerIn: parent
                        text: modelData.kind === "mute" ? (modelData.on ? qsTr("Unmute") : qsTr("Mute"))
                                                        : (modelData.on ? qsTr("Undeafen") : qsTr("Deafen"))
                        color: card.textColor
                        font.pixelSize: card.unit * 0.9
                        font.bold: true
                    }
                    MouseArea {
                        id: touch
                        anchors.fill: parent
                        onClicked: modelData.kind === "mute" ? edge.setDiscordVoice(!info.mute, !!info.deaf)
                                                             : edge.setDiscordVoice(!!info.mute, !info.deaf)
                    }
                }
            }
        }
    }
}
