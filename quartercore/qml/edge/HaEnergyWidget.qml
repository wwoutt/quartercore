// Energy: solar, grid and home use now (with battery when there is one), and today's totals
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    function power(w) {
        if (w === null || w === undefined) return "–"
        const a = Math.abs(w)
        return a >= 1000 ? Number(a / 1000).toLocaleString(Qt.locale(), "f", a >= 10000 ? 1 : 2) + " kW"
                         : Math.round(a) + " W"
    }
    function energy(k) { return k === null || k === undefined ? "–" : Number(k).toLocaleString(Qt.locale(), "f", 1) + " kWh" }

    HaNotice {
        info: card.info
        unit: card.unit
        notSetText: qsTr("Choose the power sensors in the settings of the widget")
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 8
            Repeater {
                model: [
                    {icon: "☀", label: qsTr("Solar"), value: info.solar, color: "#facc15", show: info.solar !== null && info.solar !== undefined},
                    {icon: info.exporting ? "⬆" : "⬇", label: info.exporting ? qsTr("To the grid") : qsTr("From the grid"),
                     value: info.grid, color: info.exporting ? "#4ade80" : "#f87171", show: info.grid !== null && info.grid !== undefined},
                    {icon: "🔋", label: qsTr("Battery"), value: info.battery, color: "#38bdf8", show: info.battery !== null && info.battery !== undefined},
                    {icon: "🏠", label: qsTr("Home"), value: info.home, color: card.textColor, show: info.home !== null && info.home !== undefined}
                ].filter(m => m.show)
                delegate: Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 10
                    color: "#18202a"
                    border.color: "#2a3442"
                    ColumnLayout {
                        anchors.centerIn: parent
                        width: parent.width - 8
                        spacing: 0
                        Label {
                            Layout.alignment: Qt.AlignHCenter
                            text: modelData.icon
                            color: modelData.color
                            font.pixelSize: card.unit * 1.3
                        }
                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: card.power(modelData.value)
                            color: modelData.color
                            font.pixelSize: card.unit * 1.3
                            font.bold: true
                            fontSizeMode: Text.HorizontalFit
                            minimumPixelSize: card.unit * 0.7
                        }
                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: modelData.label
                            color: card.subTextColor
                            font.pixelSize: card.unit * 0.65
                            elide: Text.ElideRight
                        }
                    }
                }
            }
        }

        Label {
            readonly property var t: info.today || {}
            visible: t.solar !== null && t.solar !== undefined || t.imported !== null && t.imported !== undefined
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: [t.solar !== null && t.solar !== undefined ? qsTr("Today ☀ %1").arg(card.energy(t.solar)) : "",
                   t.imported !== null && t.imported !== undefined ? "⬇ " + card.energy(t.imported) : "",
                   t.exported !== null && t.exported !== undefined ? "⬆ " + card.energy(t.exported) : "",
                   info.selfUse !== null && info.selfUse !== undefined ? qsTr("%1 % used yourself").arg(Math.round(info.selfUse * 100)) : ""]
                  .filter(x => x).join("   ")
            color: card.subTextColor
            font.pixelSize: card.unit * 0.75
            elide: Text.ElideRight
        }
    }
}
