// Air and pollen: the European air quality index with fine dust, ozone and NO2, and the pollen of now
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    readonly property var levelColors: ({good: "#4ade80", fair: "#a3e635", moderate: "#facc15", poor: "#fb923c",
                                         veryPoor: "#f87171", extremelyPoor: "#c084fc"})
    function levelText(l) {
        return l === "good" ? qsTr("Good") : l === "fair" ? qsTr("Fair") : l === "moderate" ? qsTr("Moderate")
             : l === "poor" ? qsTr("Poor") : l === "veryPoor" ? qsTr("Very poor") : l === "extremelyPoor" ? qsTr("Extremely poor") : ""
    }
    function pollenName(p) {
        return {alder: qsTr("Alder"), birch: qsTr("Birch"), grass: qsTr("Grass"), mugwort: qsTr("Mugwort"),
                olive: qsTr("Olive"), ragweed: qsTr("Ragweed")}[p] || p
    }
    function pollenText(l) {
        return l === "none" ? qsTr("none") : l === "low" ? qsTr("low") : l === "moderate" ? qsTr("moderate") : qsTr("high")
    }
    function figure(v) { return v === null || v === undefined ? "–" : Math.round(v) }

    Label {
        visible: !info.available && info.reason !== "loading"
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "offline" ? qsTr("The air quality can't be reached") : qsTr("Set a place in the settings of the widget")
        color: info.reason === "offline" ? "#f87171" : card.subTextColor
        font.pixelSize: card.unit
    }

    RowLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 14
        ColumnLayout {
            Layout.preferredWidth: parent.width * 0.42
            Layout.fillHeight: true
            spacing: 2
            Label {
                text: card.figure(info.aqi)
                color: card.levelColors[info.level] || card.textColor
                font.pixelSize: card.unit * 3
                font.bold: true
            }
            Label {
                text: card.levelText(info.level)
                color: card.levelColors[info.level] || card.textColor
                font.pixelSize: card.unit * 0.95
                font.bold: true
            }
            Label {
                Layout.fillWidth: true
                text: qsTr("PM2.5 %1 · PM10 %2 · O₃ %3 · NO₂ %4 µg/m³").arg(card.figure(info.pm25)).arg(card.figure(info.pm10))
                      .arg(card.figure(info.ozone)).arg(card.figure(info.no2))
                color: card.subTextColor
                font.pixelSize: card.unit * 0.6
                wrapMode: Text.WordWrap
            }
            Item { Layout.fillHeight: true }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 4
            Label {
                text: qsTr("Pollen")
                color: card.subTextColor
                font.pixelSize: card.unit * 0.75
                font.bold: true
            }
            Label {
                visible: !info.hasPollen
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("No pollen forecast here (only in Europe)")
                color: card.subTextColor
                font.pixelSize: card.unit * 0.7
            }
            Repeater {
                model: info.pollen || []
                delegate: RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Label { Layout.fillWidth: true; text: card.pollenName(modelData.name); color: card.textColor; font.pixelSize: card.unit * 0.8 }
                    Label {
                        text: card.pollenText(modelData.level)
                        color: modelData.level === "high" ? "#f87171" : modelData.level === "moderate" ? "#facc15"
                             : modelData.level === "low" ? "#4ade80" : card.subTextColor
                        font.pixelSize: card.unit * 0.8
                        font.bold: modelData.level === "high"
                    }
                }
            }
            Item { Layout.fillHeight: true }
            Label {
                Layout.alignment: Qt.AlignRight
                text: "Open-Meteo"
                color: card.subTextColor
                font.pixelSize: card.unit * 0.5
            }
        }
    }
}
