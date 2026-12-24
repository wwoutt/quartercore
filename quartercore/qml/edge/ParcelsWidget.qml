// Parcels: what is on its way, from the parcel sensors of Home Assistant
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    title: (settings.headerText || "") + (info.available ? "  " + info.count : "")

    HaNotice {
        info: card.info
        unit: card.unit
        notSetText: qsTr("Add a parcel integration to Home Assistant (PostNL, DHL, 17TRACK, Parcel …) and choose its sensors in the settings of the widget")
    }

    Label {
        visible: !!info.available && (info.parcels || []).length === 0
        anchors.centerIn: parent
        text: qsTr("No parcels on the way")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 6
        model: info.parcels || []
        delegate: Rectangle {
            width: ListView.view.width
            height: card.unit * 2.8
            radius: 10
            color: "#18202a"
            border.color: "#2a3442"
            RowLayout {
                anchors.fill: parent
                anchors.margins: 10
                spacing: 10
                Label { text: "📦"; font.pixelSize: card.unit * 1.2 }
                Column {
                    Layout.fillWidth: true
                    Label {
                        width: parent.width
                        textFormat: Text.PlainText
                        text: modelData.count !== undefined ? qsTr("%1: %2").arg(modelData.name).arg(modelData.count)
                                                            : modelData.name
                        color: card.textColor
                        font.pixelSize: card.unit * 0.85
                        font.bold: true
                        elide: Text.ElideRight
                    }
                    Label {
                        width: parent.width
                        visible: text !== ""
                        textFormat: Text.PlainText
                        text: [modelData.status, modelData.when].filter(t => t).join("  ·  ")
                        color: card.subTextColor
                        font.pixelSize: card.unit * 0.7
                        elide: Text.ElideRight
                    }
                }
            }
        }
    }
}
