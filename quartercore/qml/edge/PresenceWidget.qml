// Who is home: the people of Home Assistant with their picture, home ones lit, others with their zone
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: (settings.headerText || "") + (info.available ? "  " + qsTr("%1 of %2").arg(info.home).arg((info.people || []).length) : "")

    HaNotice { info: card.info; unit: card.unit }

    Flow {
        id: flow
        visible: !!info.available
        anchors.fill: parent
        spacing: 10
        readonly property real side: Math.max(card.unit * 3, Math.min(height - card.unit * 2.4, card.unit * 5))
        Repeater {
            model: info.people || []
            delegate: Column {
                width: flow.side + 16
                spacing: 2
                Item {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: flow.side
                    height: flow.side
                    Rectangle {
                        anchors.fill: parent
                        radius: width / 2
                        color: "#232b36"
                        border.color: modelData.home ? card.accent : "#4b5563"
                        border.width: 3
                        Label {
                            anchors.centerIn: parent
                            visible: !modelData.picture || !!card.settings.hidePictures
                            text: modelData.initial
                            color: card.textColor
                            font.pixelSize: flow.side * 0.4
                            font.bold: true
                        }
                    }
                    Image {
                        visible: !!modelData.picture && !card.settings.hidePictures
                        anchors.fill: parent
                        anchors.margins: 4
                        source: modelData.picture ? "image://snapshot/" + modelData.picture : ""
                        sourceSize: Qt.size(160, 160)
                        fillMode: Image.PreserveAspectCrop
                        opacity: modelData.home ? 1 : 0.45
                    }
                }
                Label {
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    textFormat: Text.PlainText
                    text: modelData.name
                    color: modelData.home ? card.textColor : card.subTextColor
                    font.pixelSize: card.unit * 0.8
                    font.bold: modelData.home
                    elide: Text.ElideRight
                }
                Label {
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    textFormat: Text.PlainText
                    text: modelData.home ? qsTr("home") : (modelData.where || qsTr("away"))
                    color: modelData.home ? card.accent : card.subTextColor
                    font.pixelSize: card.unit * 0.65
                    elide: Text.ElideRight
                }
            }
        }
    }
}
