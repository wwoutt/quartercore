// One volume line: icon, name, mute button and a touch slider; used by the volume widgets
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: row
    property real unit: 14
    property color accent: "#38bdf8"
    property color textColor: "#e6e6e6"
    property color subTextColor: "#a1a1a1"
    property string icon: ""
    property string iconSource: ""
    property string name: ""
    property string note: ""
    property int volume: 0
    property bool mute: false
    signal volumeSet(int value)
    signal muteToggled()
    spacing: 0

    RowLayout {
        Layout.fillWidth: true
        spacing: 6
        Image {
            visible: row.iconSource !== ""
            Layout.preferredWidth: row.unit * 1.1
            Layout.preferredHeight: row.unit * 1.1
            sourceSize: Qt.size(48, 48)
            source: row.iconSource
            fillMode: Image.PreserveAspectFit
        }
        Label {
            visible: row.iconSource === "" && row.icon !== ""
            text: row.icon
            font.pixelSize: row.unit * 0.9
        }
        Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            text: row.name + (row.note ? "  · " + row.note : "")
            color: row.textColor
            font.pixelSize: row.unit * 0.8
            elide: Text.ElideRight
        }
        Label {
            text: row.mute ? qsTr("muted") : row.volume + "%"
            color: row.mute ? "#f87171" : row.subTextColor
            font.pixelSize: row.unit * 0.75
        }
        Rectangle {
            Layout.preferredWidth: row.unit * 2
            Layout.preferredHeight: row.unit * 1.4
            radius: 6
            color: row.mute ? "#7f1d1d" : muteTouch.pressed ? "#243040" : "#18202a"
            border.color: "#2a3442"
            Label {
                anchors.centerIn: parent
                text: row.mute ? "🔇" : "🔈"
                font.pixelSize: row.unit * 0.8
            }
            MouseArea { id: muteTouch; anchors.fill: parent; onClicked: row.muteToggled() }
        }
    }
    TouchSlider {
        Layout.fillWidth: true
        implicitHeight: row.unit * 2
        color: row.mute ? "#6b7280" : row.accent
        value: row.volume
        // Only on release: a drag would send a change for every step
        onReleased: v => row.volumeSet(Math.round(v))
    }
}
