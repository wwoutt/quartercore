// Volume per program: a slider and a mute button for every program that plays sound
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    Label {
        visible: !info.available || (info.streams || []).length === 0
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: !info.available ? qsTr("Volume needs pactl (PipeWire or PulseAudio)") : qsTr("No program plays sound")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 6
        model: info.streams || []
        delegate: VolumeRow {
            width: ListView.view.width
            unit: card.unit
            accent: card.accent
            textColor: card.textColor
            subTextColor: card.subTextColor
            iconSource: modelData.icon ? "image://appicon/" + modelData.icon : ""
            icon: "🎵"
            name: modelData.app
            note: modelData.corked ? qsTr("paused") : ""
            volume: modelData.volume
            mute: modelData.mute
            onVolumeSet: v => edge.setVolume("stream", modelData.name, v)
            onMuteToggled: edge.toggleMute("stream", modelData.name)
        }
    }
}
