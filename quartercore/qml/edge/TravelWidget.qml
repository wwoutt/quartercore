// Travel time: minutes to work (or anywhere) by car, from Home Assistant with traffic or OSRM without
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available && info.reason !== "loading"
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: qsTr("Fill in a route (Name=from > to) or travel-time sensors of Home Assistant in the settings of the widget")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        Repeater {
            model: info.routes || []
            delegate: Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.maximumHeight: card.unit * 3.6
                radius: 10
                color: "#18202a"
                border.color: modelData.late ? "#f87171" : "#2a3442"
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 10
                    Label { text: "🚗"; font.pixelSize: card.unit * 1.2 }
                    Column {
                        Layout.fillWidth: true
                        Label {
                            width: parent.width
                            textFormat: Text.PlainText
                            text: modelData.name
                            color: card.textColor
                            font.pixelSize: card.unit * 0.9
                            font.bold: true
                            elide: Text.ElideRight
                        }
                        Label {
                            width: parent.width
                            textFormat: Text.PlainText
                            text: modelData.missing ? qsTr("Place not found or no route")
                                : [modelData.km !== null && modelData.km !== undefined ? modelData.km + " km" : "",
                                   modelData.route, modelData.traffic ? qsTr("with traffic") : qsTr("without traffic")]
                                  .filter(t => t).join("  ·  ")
                            color: modelData.missing ? "#f87171" : card.subTextColor
                            font.pixelSize: card.unit * 0.65
                            elide: Text.ElideRight
                        }
                    }
                    Label {
                        text: modelData.minutes === null || modelData.minutes === undefined ? "–"
                            : modelData.minutes >= 60 ? qsTr("%1 h %2 min").arg(Math.floor(modelData.minutes / 60)).arg(modelData.minutes % 60)
                            : qsTr("%1 min").arg(modelData.minutes)
                        color: modelData.late ? "#f87171" : card.accent
                        font.pixelSize: card.unit * 1.3
                        font.bold: true
                    }
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
