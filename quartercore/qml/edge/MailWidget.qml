// Unread mail: the count and the newest senders and subjects (IMAP, nothing marked read)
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
        text: info.reason === "loading" ? ""
            : info.reason === "noAccount" ? qsTr("Put the IMAP server, user name and password in the widget's settings")
            : info.reason === "login" ? qsTr("The mail server refused the user name or password (many need an app password)")
            : info.reason === "folder" ? qsTr("This folder doesn't exist")
            : qsTr("The mail server can't be reached")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 4
        RowLayout {
            Label {
                text: "✉"
                color: card.accent
                font.pixelSize: card.unit * 1.8
            }
            Label {
                text: info.unread === 0 ? qsTr("No unread mail") : qsTr("%1 unread").arg(info.unread || 0)
                color: info.unread ? card.textColor : card.subTextColor
                font.pixelSize: card.unit * 1.4
                font.bold: !!info.unread
            }
        }
        Repeater {
            model: info.mails || []
            delegate: ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                RowLayout {
                    Layout.fillWidth: true
                    Label {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        text: modelData.from
                        color: card.textColor
                        font.pixelSize: card.unit * 0.85
                        font.bold: true
                        elide: Text.ElideRight
                    }
                    Label {
                        text: modelData.time
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.7
                    }
                }
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: modelData.subject
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.75
                    elide: Text.ElideRight
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
