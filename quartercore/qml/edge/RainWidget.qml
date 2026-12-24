// Rain: the next two hours (Open-Meteo, anywhere) with the Buienradar map in the Netherlands and Belgium
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    function at(t) { return Qt.formatTime(new Date(t * 1000), "HH:mm") }

    Label {
        visible: !info.available && info.reason !== "loading"
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: qsTr("The rain forecast can't be reached")
        color: "#f87171"
        font.pixelSize: card.unit
    }

    RowLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 12

        Item {
            visible: !!info.image
            Layout.fillHeight: true
            Layout.preferredWidth: height * 500 / 512
            Image {
                id: map
                anchors.fill: parent
                source: info.image ? "image://snapshot/" + info.image : ""
                sourceSize: Qt.size(500, 512)
                fillMode: Image.PreserveAspectFit
                cache: false
            }
            Label {
                anchors { right: parent.right; bottom: parent.bottom; margins: 4 }
                text: "Buienradar"
                color: "#ffffff"
                style: Text.Outline
                styleColor: "#000000"
                font.pixelSize: card.unit * 0.55
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 6
            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: info.summary === "dry" ? qsTr("Dry for the next two hours")
                    : info.summary === "rainFrom" ? qsTr("Rain from %1").arg(card.at(info.at))
                    : info.summary === "rainUntil" ? qsTr("Rain until %1").arg(card.at(info.at))
                    : qsTr("Rain for the next two hours")
                color: info.summary === "dry" ? card.textColor : card.accent
                font.pixelSize: card.unit * 1.1
                font.bold: true
            }
            RowLayout {
                id: bars
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 4
                readonly property real scaleTop: Math.max(2, info.peak || 0)
                Repeater {
                    model: info.slots || []
                    delegate: ColumnLayout {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1                 // every bar the same width
                        Layout.fillHeight: true
                        spacing: 2
                        Item {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Rectangle {
                                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                                height: Math.max(2, parent.height * Math.min(1, modelData.mmPerHour / bars.scaleTop))
                                radius: 3
                                color: modelData.mmPerHour >= 0.1 ? card.accent : "#2a3442"
                            }
                        }
                        Label {
                            Layout.alignment: Qt.AlignHCenter
                            text: index % 2 === 0 ? card.at(modelData.time) : ""
                            color: card.subTextColor
                            font.pixelSize: card.unit * 0.55
                        }
                    }
                }
            }
            Label {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignRight
                text: qsTr("most %1 mm/h · Open-Meteo").arg(Number(info.peak || 0).toLocaleString(Qt.locale(), "f", 1))
                color: card.subTextColor
                font.pixelSize: card.unit * 0.55
            }
        }
    }
}
