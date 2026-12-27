// App launcher: your apps with their own icons; a tap starts one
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
        textFormat: Text.PlainText
        text: (info.missing || []).length > 0 ? qsTr("Not found: %1").arg(info.missing.join(", "))
                                               : qsTr("Put apps in the widget's settings, e.g. org.kde.konsole, firefox")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    Grid {
        id: grid
        visible: !!info.available
        anchors.fill: parent
        readonly property int count: (info.apps || []).length
        columns: card.settings.columns > 0 ? Math.min(Math.max(1, count), card.settings.columns)
                                            : Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height)))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 6
        Repeater {
            model: info.apps || []
            delegate: Rectangle {
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount
                radius: 10
                color: touch.pressed ? Qt.darker(card.accent, 1.6) : "transparent"
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 8
                    spacing: 4
                    Image {
                        anchors.horizontalCenter: parent.horizontalCenter
                        readonly property real side: Math.max(16, Math.min(card.unit * 3.2, parent.parent.height - card.unit * 1.8))
                        width: side
                        height: side
                        sourceSize: Qt.size(side * 2, side * 2)
                        source: modelData.icon ? "image://appicon/" + modelData.icon : "image://appicon/application-x-executable"
                        fillMode: Image.PreserveAspectFit
                        smooth: true
                    }
                    Label {
                        visible: !card.settings.hideNames
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        textFormat: Text.PlainText
                        text: modelData.name
                        color: card.textColor
                        font.pixelSize: card.unit * 0.75
                        elide: Text.ElideRight
                    }
                }
                MouseArea {
                    id: touch
                    anchors.fill: parent
                    onClicked: edge.launchApp(card.widget.key, modelData.id)
                }
            }
        }
    }
}
