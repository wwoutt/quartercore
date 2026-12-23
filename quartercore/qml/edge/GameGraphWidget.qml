// FPS (widget 51) or frame times (widget 52) of the running game, from MangoHud's log
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

EdgeCard {
    id: card
    property bool frametimes: false
    title: settings.headerText || ""

    Label {
        visible: !info.available || !info.playing
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: !info.available
              ? qsTr("Turn on MangoHud's log: put output_folder=~/mangologs, autostart_log=1 and log_interval=100 in ~/.config/MangoHud/MangoHud.conf")
              : qsTr("No game with MangoHud is running")
        color: card.subTextColor
        font.pixelSize: card.unit * 0.9
    }

    ColumnLayout {
        visible: !!info.available && !!info.playing
        anchors.fill: parent
        spacing: 4
        RowLayout {
            Layout.fillWidth: true
            Label {
                text: card.frametimes ? (info.frametime || "") : (info.fps || "") + " FPS"
                color: card.accent
                font.pixelSize: card.unit * 2
                font.bold: true
            }
            Label {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignRight
                elide: Text.ElideRight
                text: card.frametimes
                      ? qsTr("avg %1 · worst %2 · %3 spikes").arg(info.average || "").arg(info.worst || "").arg(info.spikes || 0)
                      : qsTr("avg %1 · 1 % low %2").arg(info.average || "").arg(info.low || "")
                color: card.subTextColor
                font.pixelSize: card.unit * 0.8
            }
        }
        Label {
            Layout.fillWidth: true
            text: info.game || ""
            color: card.subTextColor
            font.pixelSize: card.unit * 0.8
            elide: Text.ElideRight
        }
        MiniGraph {
            Layout.fillWidth: true
            Layout.fillHeight: true
            values: info.history || []
            color: card.accent
            slots: (info.history || []).length || 60
        }
    }
}
