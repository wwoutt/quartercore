// Clipboard history: what you copied last; a tap puts an entry back on the clipboard
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: (info.items || []).length === 0
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.source === "klipper" ? qsTr("The clipboard history is empty")
            : qsTr("Nothing copied yet. Without KDE's clipboard history only text copied while Quartercore has focus shows here.")
        color: card.subTextColor
        font.pixelSize: card.unit * 0.9
    }

    ListView {
        anchors.fill: parent
        clip: true
        spacing: 4
        model: info.items || []
        delegate: Rectangle {
            width: ListView.view.width
            height: label.implicitHeight + 10
            radius: 6
            color: touch.pressed ? card.accent : index === 0 ? "#1d2633" : "#151b23"
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 8
                anchors.rightMargin: 8
                Label {
                    id: label
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: modelData.text
                    color: touch.pressed ? "#07090c" : card.textColor
                    font.pixelSize: card.unit * 0.8
                    elide: Text.ElideRight
                    maximumLineCount: 1
                }
                Label {
                    visible: modelData.lines > 1
                    text: qsTr("%1 lines").arg(modelData.lines)
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.65
                }
            }
            MouseArea {
                id: touch
                anchors.fill: parent
                onClicked: edge.copyClip(modelData.index)
            }
        }
    }
}
