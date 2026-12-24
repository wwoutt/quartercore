// Virtual desktops: one button per desktop, the current one lit; a tap switches
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: qsTr("Virtual desktops can be switched on KDE Plasma, or with wmctrl on X11")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    Grid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        readonly property int count: (info.desktops || []).length
        columns: Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / 1.6))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 8
        Repeater {
            model: info.desktops || []
            delegate: Rectangle {
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount
                radius: 10
                color: modelData.current ? card.accent : touch.pressed ? "#243040" : "#18202a"
                border.color: modelData.current ? card.accent : "#2a3442"
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 12
                    Label {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: index + 1
                        color: modelData.current ? "#07090c" : card.textColor
                        font.pixelSize: card.unit * 1.8
                        font.bold: true
                    }
                    Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        textFormat: Text.PlainText
                        text: modelData.name
                        color: modelData.current ? "#07090c" : card.subTextColor
                        font.pixelSize: card.unit * 0.75
                        elide: Text.ElideRight
                    }
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    onClicked: if (!modelData.current) edge.switchDesktop(modelData.id)
                }
            }
        }
    }
}
