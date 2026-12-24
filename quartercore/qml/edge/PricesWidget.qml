// Prices: crypto (CoinGecko) and stocks (Yahoo Finance) with today's change; only to look at
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: settings.headerText || ""

    function money(v, c) {
        const digits = v >= 1000 ? 0 : v >= 1 ? 2 : 4
        const sign = {EUR: "€ ", USD: "$ ", GBP: "£ ", JPY: "¥ "}[c]
        return (sign || "") + Number(v).toLocaleString(Qt.locale(), "f", digits) + (sign ? "" : " " + c)
    }

    Label {
        visible: !info.available && info.reason !== "loading"
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "offline" ? qsTr("The prices can't be reached")
            : info.reason === "unknownNames" ? qsTr("None of these names were found; check them in the settings")
            : qsTr("Fill in coins or stock symbols in the settings of the widget")
        color: info.reason === "offline" ? "#f87171" : card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 4
        Repeater {
            model: info.prices || []
            delegate: RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.maximumHeight: card.unit * 2.6
                spacing: 10
                Label {
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: modelData.name
                    color: card.textColor
                    font.pixelSize: card.unit * 0.9
                    font.bold: true
                    elide: Text.ElideRight
                }
                Label {
                    text: card.money(modelData.price, modelData.currency)
                    color: card.textColor
                    font.pixelSize: card.unit * 1.05
                    font.bold: true
                }
                Label {
                    Layout.preferredWidth: card.unit * 4.2
                    horizontalAlignment: Text.AlignRight
                    text: modelData.change === null || modelData.change === undefined ? ""
                        : (modelData.change >= 0 ? "▲ " : "▼ ") + Number(Math.abs(modelData.change)).toLocaleString(Qt.locale(), "f", 1) + " %"
                    color: modelData.change >= 0 ? "#4ade80" : "#f87171"
                    font.pixelSize: card.unit * 0.8
                }
            }
        }
        Label {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignRight
            text: (info.stale ? qsTr("offline, ") : "") + qsTr("updated %1").arg(Qt.formatTime(new Date((info.at || 0) * 1000), "HH:mm"))
            color: info.stale ? "#f87171" : card.subTextColor
            font.pixelSize: card.unit * 0.55
        }
    }
}
