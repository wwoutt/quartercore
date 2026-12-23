// Notepad: a quick scratch pad, saved by itself a second after typing
// Author: wwoutt (2026-12-23), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    // Text from Quartercore only while not typing, so the cursor never jumps
    onInfoChanged: if (!area.activeFocus && info.text !== undefined && area.text !== info.text) area.text = info.text

    Timer {
        id: saver
        interval: 1000
        onTriggered: edge.saveNote(card.widget.key, area.text)
    }

    ScrollView {
        anchors.fill: parent
        TextArea {
            id: area
            wrapMode: TextEdit.Wrap
            textFormat: TextEdit.PlainText
            placeholderText: qsTr("Type a note…")
            placeholderTextColor: card.subTextColor
            color: card.textColor
            selectionColor: card.accent
            font.pixelSize: card.unit * 0.95
            background: Rectangle { radius: 6; color: "#11161d"; border.color: area.activeFocus ? card.accent : "#2a3442" }
            onTextChanged: if (activeFocus) saver.restart()
            onActiveFocusChanged: if (!activeFocus) edge.saveNote(card.widget.key, text)
        }
    }
}
