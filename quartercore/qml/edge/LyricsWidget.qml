// Lyrics of the song that plays now (LRCLIB): the current line lit and kept in the middle
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// The position comes from the media player once a second; in between it runs on here, so the
// lines change on time.

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    property real position: 0
    readonly property var synced: info.synced || []
    readonly property int current: {
        let found = -1
        for (let i = 0; i < synced.length; i++) {
            if (synced[i].time <= position + 0.3)
                found = i
            else
                break
        }
        return found
    }

    function follow() {
        position = (info.position || 0) + (info.playing ? (Date.now() / 1000 - (info.at || Date.now() / 1000)) : 0)
    }
    Connections {
        target: card
        function onInfoChanged() { card.follow() }
    }
    Timer {
        interval: 200
        repeat: true
        running: !!info.available && !!info.playing && card.synced.length > 0
        onTriggered: card.follow()
    }
    onCurrentChanged: if (current >= 0) list.positionViewAtIndex(current, ListView.Center)

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: info.reason === "nothing" ? qsTr("Nothing plays")
            : info.reason === "offline" ? qsTr("Lyrics can't be fetched now (no internet?)")
            : info.reason === "instrumental" ? qsTr("Instrumental")
            : info.reason === "notFound" ? qsTr("No lyrics found for this song")
            : ""
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ListView {
        id: list
        visible: !!info.available
        anchors.fill: parent
        clip: true
        spacing: card.unit * 0.3
        highlightRangeMode: ListView.ApplyRange
        preferredHighlightBegin: height / 2 - card.unit
        preferredHighlightEnd: height / 2 + card.unit
        model: card.synced.length > 0 ? card.synced : (info.plain || [])
        delegate: Label {
            width: ListView.view.width
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            textFormat: Text.PlainText
            text: (typeof modelData === "string" ? modelData : modelData.text) || "♪"
            readonly property bool now: index === card.current
            color: now ? card.accent : card.synced.length > 0 && index < card.current ? card.subTextColor : card.textColor
            opacity: card.synced.length === 0 || now ? 1 : 0.7
            font.pixelSize: card.unit * (now ? 1.25 : 1)
            font.bold: now
        }
    }
}
