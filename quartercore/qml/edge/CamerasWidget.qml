// Cameras: the latest image of every Frigate or Home Assistant camera; a tap shows one big
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    property string big: ""

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "notSet" ? qsTr("Set a Frigate address or Home Assistant cameras in the settings of the widget")
            : info.reason === "offline" ? qsTr("The cameras can't be reached") : ""
        color: info.reason === "offline" ? "#f87171" : card.subTextColor
        font.pixelSize: card.unit
    }

    Grid {
        id: grid
        visible: !!info.available && card.big === ""
        anchors.fill: parent
        readonly property int count: (info.cameras || []).length
        columns: Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / 1.78))))
        readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
        spacing: 6
        Repeater {
            model: info.cameras || []
            delegate: Item {
                width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                height: (grid.height - grid.spacing * (grid.rowCount - 1)) / grid.rowCount
                Image {
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectFit
                    asynchronous: true
                    cache: false
                    source: "image://snapshot/" + modelData.id + "?" + info.stamp
                }
                Label {
                    anchors.left: parent.left
                    anchors.bottom: parent.bottom
                    anchors.margins: 4
                    textFormat: Text.PlainText
                    text: modelData.name
                    color: "white"
                    style: Text.Outline
                    styleColor: "black"
                    font.pixelSize: card.unit * 0.7
                }
                MouseArea { anchors.fill: parent; onClicked: card.big = modelData.id }
            }
        }
    }

    Image {
        visible: card.big !== ""
        anchors.fill: parent
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        cache: false
        source: card.big ? "image://snapshot/" + card.big + "?" + info.stamp : ""
        MouseArea { anchors.fill: parent; onClicked: card.big = "" }
    }
}
