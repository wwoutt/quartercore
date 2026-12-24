// Volume per audio device: a slider and a mute button for every output (and microphone)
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
        text: qsTr("Volume needs pactl (PipeWire or PulseAudio)")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: 6
        model: info.devices || []
        delegate: VolumeRow {
            width: ListView.view.width
            unit: card.unit
            accent: card.accent
            textColor: card.textColor
            subTextColor: card.subTextColor
            icon: modelData.kind === "input" ? "🎙" : modelData.headset ? "🎧" : "🔊"
            name: modelData.description
            note: modelData.default ? qsTr("default") : ""
            volume: modelData.volume
            mute: modelData.mute
            onVolumeSet: v => edge.setVolume(modelData.kind, modelData.name, v)
            onMuteToggled: edge.toggleMute(modelData.kind, modelData.name)
        }
    }
}
