// Twitch: which of your channels are live; a tap opens the stream
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available || (info.live || []).length === 0
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "loading" ? ""
            : info.reason === "noClient" ? qsTr("Register an app at dev.twitch.tv/console and put its client ID and secret in the widget's settings")
            : info.reason === "noChannels" ? qsTr("Put the channels to follow in the widget's settings")
            : info.reason === "badClient" ? qsTr("Twitch doesn't accept this client ID or secret")
            : info.reason === "network" ? qsTr("Twitch can't be reached")
            : qsTr("None of your %1 channels is live").arg(info.channels || 0)
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available && (info.live || []).length > 0
        anchors.fill: parent
        clip: true
        spacing: 6
        model: info.live || []
        delegate: Rectangle {
            width: ListView.view.width
            height: column.implicitHeight + 10
            radius: 8
            color: touch.pressed ? "#243040" : "#18202a"
            Column {
                id: column
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                anchors.margins: 8
                RowLayout {
                    width: parent.width
                    Rectangle { width: 9; height: 9; radius: 5; color: "#ef4444" }
                    Label {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        text: modelData.name
                        color: card.textColor
                        font.pixelSize: card.unit * 0.95
                        font.bold: true
                        elide: Text.ElideRight
                    }
                    Label {
                        text: qsTr("%1 viewers").arg(modelData.viewers)
                        color: card.accent
                        font.pixelSize: card.unit * 0.75
                    }
                }
                Label {
                    width: parent.width
                    textFormat: Text.PlainText
                    text: modelData.game ? modelData.game + " · " + modelData.title : modelData.title
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.75
                    elide: Text.ElideRight
                }
            }
            MouseArea {
                id: touch
                anchors.fill: parent
                onClicked: edge.openTwitch(modelData.login)
            }
        }
    }
}
