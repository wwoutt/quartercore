// Sun and moon: sunrise, sunset and day length with the sun's arc, and the moon phase (calculated, no internet)
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes

EdgeCard {
    id: card
    title: settings.headerText || ""

    function at(t) { return t ? Qt.formatTime(new Date(t * 1000), "HH:mm") : "–" }
    function span(s) { return qsTr("%1 h %2 min").arg(Math.floor(s / 3600)).arg(Math.round(s % 3600 / 60)) }
    function phaseText(p) {
        return {new: qsTr("New moon"), waxingCrescent: qsTr("Waxing crescent"), firstQuarter: qsTr("First quarter"),
                waxingGibbous: qsTr("Waxing gibbous"), full: qsTr("Full moon"), waningGibbous: qsTr("Waning gibbous"),
                lastQuarter: qsTr("Last quarter"), waningCrescent: qsTr("Waning crescent")}[p] || ""
    }
    readonly property var moonInfo: info.moon || {}

    Label {
        visible: !info.available
        anchors.centerIn: parent
        text: qsTr("Set a place in the settings of the widget")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    RowLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 16

        ColumnLayout {
            visible: card.settings.show !== "moon"
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 4
            Item {
                id: arc
                Layout.fillWidth: true
                Layout.fillHeight: true
                readonly property real r: Math.max(10, Math.min(width / 2 - 8, height - 10))
                readonly property real cx: width / 2
                readonly property real cy: height - 4
                Shape {
                    anchors.fill: parent
                    ShapePath {
                        strokeColor: "#2a3442"
                        strokeWidth: 3
                        fillColor: "transparent"
                        strokeStyle: ShapePath.DashLine
                        startX: arc.cx - arc.r; startY: arc.cy
                        PathArc { x: arc.cx + arc.r; y: arc.cy; radiusX: arc.r; radiusY: arc.r }
                    }
                }
                Rectangle {
                    readonly property real angle: Math.PI * (1 - (info.progress || 0))
                    width: card.unit * 1.2; height: width; radius: width / 2
                    x: arc.cx + arc.r * Math.cos(angle) - width / 2
                    y: arc.cy - arc.r * Math.sin(angle) - height / 2
                    color: info.up ? "#fbbf24" : "#4b5563"
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Label { text: "↑ " + (info.riseText || "–"); color: card.textColor; font.pixelSize: card.unit * 0.95; font.bold: true }
                Item { Layout.fillWidth: true }
                Label { text: (info.setText || "–") + " ↓"; color: card.textColor; font.pixelSize: card.unit * 0.95; font.bold: true }
            }
            Label {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: info.polar === "day" ? qsTr("The sun doesn't set today")
                    : info.polar === "night" ? qsTr("The sun doesn't rise today")
                    : qsTr("%1 of daylight (%2 min %3)").arg(card.span(info.dayLength || 0))
                          .arg(Math.abs(Math.round((info.change || 0) / 60)))
                          .arg((info.change || 0) >= 0 ? qsTr("longer") : qsTr("shorter"))
                color: card.subTextColor
                font.pixelSize: card.unit * 0.65
                elide: Text.ElideRight
            }
        }

        ColumnLayout {
            visible: card.settings.show !== "sun"
            Layout.fillWidth: card.settings.show === "moon"
            Layout.preferredWidth: parent.width * 0.32
            Layout.fillHeight: true
            spacing: 4
            Item {
                id: disc
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: Math.min(parent.width, card.unit * 4)
                Layout.preferredHeight: Layout.preferredWidth
                // The lit part: a full disc, covered by a shifted dark disc (simple and readable)
                Rectangle { anchors.fill: parent; radius: width / 2; color: "#e5e7eb" }
                Rectangle {
                    readonly property real lit: card.moonInfo.lit || 0
                    width: parent.width; height: parent.height; radius: width / 2
                    color: card.color
                    x: (card.moonInfo.waxing ? -1 : 1) * parent.width * lit
                    visible: lit < 0.99
                }
                Rectangle { anchors.fill: parent; radius: width / 2; color: "transparent"; border.color: "#4b5563"; border.width: 2 }
                clip: true
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: card.phaseText(card.moonInfo.phase)
                color: card.textColor
                font.pixelSize: card.unit * 0.8
                font.bold: true
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: qsTr("%1 % lit").arg(Math.round((card.moonInfo.lit || 0) * 100))
                color: card.subTextColor
                font.pixelSize: card.unit * 0.65
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: card.moonInfo.phase === "full" ? qsTr("New moon %1").arg(Qt.formatDate(new Date(card.moonInfo.nextNew * 1000), "d MMM"))
                    : qsTr("Full moon %1").arg(Qt.formatDate(new Date((card.moonInfo.nextFull || 0) * 1000), "d MMM"))
                color: card.subTextColor
                font.pixelSize: card.unit * 0.65
            }
            Item { Layout.fillHeight: true }
        }
    }
}
