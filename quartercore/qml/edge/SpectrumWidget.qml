// Music spectrum: bars that move with what the computer plays (20 frames a second)
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: info.available === false
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: qsTr("The spectrum needs parec or pw-record (PipeWire or PulseAudio)")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    Row {
        id: bars
        visible: !!info.available
        anchors.fill: parent
        readonly property var values: edge.spectrum
        readonly property int count: Math.max(1, values.length || (settings.bars || 32))
        spacing: Math.max(2, width / count * 0.2)
        Repeater {
            model: bars.count
            delegate: Item {
                width: (bars.width - bars.spacing * (bars.count - 1)) / bars.count
                height: bars.height
                Rectangle {
                    anchors.bottom: parent.bottom
                    width: parent.width
                    radius: Math.min(4, width / 2)
                    height: Math.max(3, parent.height * (bars.values[index] || 0))
                    color: card.accent
                    opacity: 0.55 + 0.45 * (bars.values[index] || 0)
                    Behavior on height { NumberAnimation { duration: 60 } }
                }
            }
        }
    }
}
