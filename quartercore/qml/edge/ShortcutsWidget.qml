// Shortcut buttons: key combinations, KDE shortcuts, commands and links, one tap each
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
        text: qsTr("Add buttons in the widget's settings, e.g. Terminal=run:konsole")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    Grid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        readonly property int count: (info.buttons || []).length
        columns: card.settings.columns > 0 ? Math.min(Math.max(1, count), card.settings.columns)
                                            : Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / 1.8))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 8
        Repeater {
            model: info.buttons || []
            delegate: Rectangle {
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: Math.min(card.unit * 4, (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount)
                radius: 10
                opacity: modelData.works ? 1 : 0.45
                color: touch.pressed ? card.accent : "#18202a"
                border.color: "#2a3442"
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 12
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        textFormat: Text.PlainText
                        text: modelData.label
                        color: touch.pressed ? "#07090c" : card.textColor
                        font.pixelSize: card.unit * 0.95
                        font.bold: true
                        elide: Text.ElideRight
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        visible: !modelData.works || modelData.kind === "keys"
                        textFormat: Text.PlainText
                        text: modelData.kind === "bad" ? qsTr("unknown key")
                            : !modelData.works ? qsTr("needs ydotoold")
                            : modelData.target
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.6
                        elide: Text.ElideRight
                    }
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    enabled: modelData.works
                    onClicked: edge.pressShortcut(card.widget.key, index)
                }
            }
        }
    }
}
