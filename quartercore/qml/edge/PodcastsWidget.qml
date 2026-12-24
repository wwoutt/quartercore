// Podcasts: the newest episodes of your feeds with how far you got; a tap plays or pauses, resuming where you were
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    function clock(seconds) {
        seconds = Math.max(0, Math.round(seconds || 0))
        const h = Math.floor(seconds / 3600), m = Math.floor(seconds % 3600 / 60), s = seconds % 60
        return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(s).padStart(2, "0")
    }

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "noFeeds" ? qsTr("Add podcast feeds (RSS links) in the settings of the widget")
            : info.reason === "noPlayer" ? qsTr("Podcasts need Qt Multimedia (part of PySide6)")
            : info.reason === "offline" ? qsTr("The feeds can't be fetched now (no internet?)")
            : ""
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 6
        model: info.episodes || []
        delegate: Rectangle {
            width: ListView.view.width
            height: column.implicitHeight + 12
            radius: 8
            color: touch.pressed ? "#243040" : modelData.current ? Qt.darker(card.accent, 2.6) : "#18202a"
            border.color: modelData.current ? card.accent : "#2a3442"
            ColumnLayout {
                id: column
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                anchors.margins: 8
                spacing: 3
                RowLayout {
                    Layout.fillWidth: true
                    Label {
                        text: modelData.playing ? (info.buffering ? "⏳" : "⏸") : modelData.done ? "✓" : "▶"
                        color: modelData.done && !modelData.current ? card.subTextColor : card.accent
                        font.pixelSize: card.unit
                    }
                    Label {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        text: modelData.title
                        color: modelData.done && !modelData.current ? card.subTextColor : card.textColor
                        font.pixelSize: card.unit * 0.8
                        font.bold: modelData.current
                        elide: Text.ElideRight
                    }
                    Label {
                        text: modelData.duration ? (modelData.position > 0 && !modelData.done
                              ? qsTr("%1 left").arg(card.clock(modelData.duration - modelData.position))
                              : card.clock(modelData.duration)) : ""
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.7
                    }
                }
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: modelData.show
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.65
                    elide: Text.ElideRight
                }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 4
                    radius: 2
                    color: "#232b36"
                    visible: modelData.progress > 0
                    Rectangle { width: parent.width * modelData.progress; height: parent.height; radius: 2; color: card.accent }
                }
                RowLayout {
                    visible: modelData.current
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: [[-15, "⟲ 15"], [30, "30 ⟳"]]
                        delegate: Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: card.unit * 1.8
                            radius: 6
                            color: seek.pressed ? card.accent : "#232b36"
                            Label { anchors.centerIn: parent; text: modelData[1]; color: card.textColor; font.pixelSize: card.unit * 0.8 }
                            MouseArea { id: seek; anchors.fill: parent; onClicked: edge.seekStream(modelData[0]) }
                        }
                    }
                }
            }
            MouseArea {
                id: touch
                anchors.fill: parent
                z: -1
                onClicked: edge.playStream("podcast", modelData.url)
            }
        }
    }
}
