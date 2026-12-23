// Fan curve: the curve of a temperature profile with a dot at the current temperature
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "noOpenLinkHub" ? qsTr("Temperature profiles need OpenLinkHub")
            : info.reason === "noCurve" ? qsTr("The profile %1 has no curve (linear or fixed speed)").arg(info.profile || "")
            : qsTr("Choose a temperature profile in the widget settings")
        color: card.subTextColor
        font.pixelSize: card.unit * 1.1
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 4

        RowLayout {
            Layout.fillWidth: true
            Label {
                text: info.speed || "–"
                color: card.accent
                font.pixelSize: card.unit * 2.2
                font.bold: true
            }
            Column {
                Layout.fillWidth: true
                Label {
                    width: parent.width
                    text: (info.profile || "") + " · " + (info.curve === "pump" ? qsTr("Pump") : qsTr("Fans"))
                    color: card.textColor
                    font.pixelSize: card.unit
                    elide: Text.ElideRight
                }
                Label {
                    width: parent.width
                    text: (info.sensor || "") + " " + (info.temperature || "–")
                    color: card.subTextColor
                    font.pixelSize: card.unit * 0.9
                    elide: Text.ElideRight
                }
            }
        }

        // The graph: temperature to the right, speed up
        Item {
            id: graph
            Layout.fillWidth: true
            Layout.fillHeight: true
            readonly property real pad: card.unit * 0.5

            // Grid at 25, 50 and 75 %
            Repeater {
                model: 3
                Rectangle {
                    x: graph.pad
                    width: graph.width - 2 * graph.pad
                    y: graph.pad + (graph.height - 2 * graph.pad) * (index + 1) / 4
                    height: 1
                    color: "#232b36"
                }
            }

            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: card.accent
                    strokeWidth: Math.max(2, card.unit * 0.2)
                    fillColor: "transparent"
                    joinStyle: ShapePath.RoundJoin
                    capStyle: ShapePath.RoundCap
                    PathPolyline {
                        path: (info.points || []).map(p => Qt.point(
                            graph.pad + p.x * (graph.width - 2 * graph.pad),
                            graph.height - graph.pad - p.y * (graph.height - 2 * graph.pad)))
                    }
                }
            }

            Rectangle {
                visible: !!info.dot
                readonly property real size: Math.max(10, card.unit * 0.9)
                width: size
                height: size
                radius: size / 2
                color: card.textColor
                border.color: card.accent
                border.width: 3
                x: graph.pad + (info.dot ? info.dot.x : 0) * (graph.width - 2 * graph.pad) - size / 2
                y: graph.height - graph.pad - (info.dot ? info.dot.y : 0) * (graph.height - 2 * graph.pad) - size / 2
            }

            Label {
                anchors.left: parent.left
                anchors.bottom: parent.bottom
                text: "0 °C"
                color: card.subTextColor
                font.pixelSize: card.unit * 0.7
            }
            Label {
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                text: (info.top || 100) + " °C"
                color: card.subTextColor
                font.pixelSize: card.unit * 0.7
            }
        }
    }
}
