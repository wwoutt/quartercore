// Tasks: an own list or a Home Assistant to-do list; tap to tick off, hold to remove, type to add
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
        text: info.reason === "noHa" ? qsTr("Set the Home Assistant address and token in the settings")
            : info.reason === "haError" ? qsTr("Home Assistant doesn't give this to-do list") : ""
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 2
            model: info.tasks || []
            delegate: Rectangle {
                width: ListView.view.width
                height: row.implicitHeight + 8
                radius: 6
                color: touch.pressed ? "#243040" : "transparent"
                RowLayout {
                    id: row
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.margins: 4
                    spacing: 8
                    Rectangle {
                        width: card.unit * 1.1; height: width; radius: 4
                        color: modelData.done ? card.accent : "transparent"
                        border.color: card.accent
                        border.width: 2
                        Label {
                            anchors.centerIn: parent
                            visible: modelData.done
                            text: "✓"
                            color: "#07090c"
                            font.pixelSize: card.unit * 0.8
                            font.bold: true
                        }
                    }
                    Label {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        text: modelData.summary
                        color: modelData.done ? card.subTextColor : card.textColor
                        font.pixelSize: card.unit * 0.95
                        font.strikeout: modelData.done
                        elide: Text.ElideRight
                    }
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    onClicked: edge.toggleTask(card.widget.key, modelData.uid, modelData.done)
                    onPressAndHold: edge.removeTask(card.widget.key, modelData.uid)
                }
            }
        }
        Label {
            visible: (info.tasks || []).length === 0
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: qsTr("No tasks. Type one below; tap to tick off, hold to remove.")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.85
        }
        TextField {
            id: entry
            Layout.fillWidth: true
            placeholderText: qsTr("New task…")
            placeholderTextColor: card.subTextColor
            color: card.textColor
            font.pixelSize: card.unit * 0.9
            background: Rectangle { radius: 6; color: "#18202a"; border.color: entry.activeFocus ? card.accent : "#2a3442" }
            onAccepted: {
                edge.addTask(card.widget.key, text)
                text = ""
            }
        }
    }
}
