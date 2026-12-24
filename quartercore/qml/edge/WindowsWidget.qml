// Window switcher: open windows as buttons; a tap brings one forward, a tap on the active one minimizes it
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available || (info.windows || []).length === 0
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "loading" ? ""
            : info.reason === "noWindowManager" ? qsTr("Windows can be listed on KDE Plasma, or with wmctrl on X11")
            : qsTr("No open windows")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 4
        model: info.windows || []
        delegate: Rectangle {
            width: ListView.view.width
            height: card.unit * 2.2
            radius: 8
            color: touch.pressed ? card.accent : modelData.active ? Qt.darker(card.accent, 2.4) : "#18202a"
            border.color: modelData.active ? card.accent : "#2a3442"
            opacity: modelData.minimized ? 0.6 : 1
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 8
                anchors.rightMargin: 8
                spacing: 8
                Image {
                    Layout.preferredWidth: card.unit * 1.4
                    Layout.preferredHeight: card.unit * 1.4
                    sourceSize: Qt.size(64, 64)
                    source: "image://appicon/" + (modelData.icon || "application-x-executable")
                    fillMode: Image.PreserveAspectFit
                }
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: modelData.title
                    color: touch.pressed ? "#07090c" : card.textColor
                    font.pixelSize: card.unit * 0.85
                    font.bold: modelData.active
                    elide: Text.ElideRight
                }
            }
            MouseArea {
                id: touch
                anchors.fill: parent
                onClicked: edge.activateWindow(modelData.id)
            }
        }
    }
}
