// Internet radio: favourite stations as buttons, played by Quartercore itself; volume below
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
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
        text: info.reason === "noPlayer" ? qsTr("Radio needs Qt Multimedia (part of PySide6)")
            : qsTr("Add stations in the settings of the widget")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6

        Grid {
            id: grid
            Layout.fillWidth: true
            Layout.fillHeight: true
            readonly property int count: (info.stations || []).length
            columns: Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / 2.2))))
            readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
            spacing: 8
            Repeater {
                model: info.stations || []
                delegate: Rectangle {
                    width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                    height: Math.min(card.unit * 4, (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount)
                    radius: 10
                    color: modelData.playing ? card.accent : touch.pressed ? "#243040" : "#18202a"
                    border.color: modelData.ok ? (modelData.playing ? card.accent : "#2a3442") : "#7f1d1d"
                    Label {
                        anchors.fill: parent
                        anchors.margins: 6
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        wrapMode: Text.WordWrap
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                        text: (modelData.playing ? (info.buffering ? "⏳ " : "▶ ") : "") + modelData.name
                        color: modelData.playing ? "#07090c" : modelData.ok ? card.textColor : "#f87171"
                        font.pixelSize: card.unit * 0.85
                        font.bold: true
                    }
                    MouseArea {
                        id: touch
                        anchors.fill: parent
                        enabled: modelData.ok
                        onClicked: modelData.playing ? edge.stopStream() : edge.playStream("radio", modelData.url)
                    }
                }
            }
        }

        Label {
            visible: !!info.error
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            textFormat: Text.PlainText
            text: qsTr("Can't play: %1").arg(info.error || "")
            color: "#f87171"
            font.pixelSize: card.unit * 0.7
        }

        TouchSlider {
            Layout.fillWidth: true
            implicitHeight: card.unit * 2
            color: card.accent
            value: info.volume === undefined ? 80 : info.volume
            onReleased: v => edge.setStreamVolume(Math.round(v))
        }
    }
}
