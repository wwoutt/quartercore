// Of the day: a quote or a word with its meaning, the same all day, a new one tomorrow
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
        textFormat: Text.PlainText
        text: info.reason === "emptyFile" ? qsTr("%1 has no lines").arg(info.file || "")
            : info.reason === "noFile" ? qsTr("%1 can't be read").arg(info.file || "") : ""
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    ColumnLayout {
        visible: !!info.available
        anchors.fill: parent
        spacing: 6
        Item { Layout.fillHeight: true }
        Label {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.maximumHeight: parent.height * 0.75
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            wrapMode: Text.WordWrap
            textFormat: Text.PlainText
            text: info.kind === "word" ? info.word : "“" + (info.text || "") + "”"
            color: info.kind === "word" ? card.accent : card.textColor
            font.pixelSize: card.unit * (info.kind === "word" ? 2.4 : 1.5)
            font.italic: info.kind !== "word"
            font.bold: info.kind === "word"
            fontSizeMode: Text.Fit
            minimumPixelSize: card.unit * 0.8
        }
        Label {
            Layout.fillWidth: true
            visible: text !== ""
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            textFormat: Text.PlainText
            text: info.kind === "word" ? (info.meaning || "") : (info.author ? "— " + info.author : "")
            color: info.kind === "word" ? card.textColor : card.accent
            font.pixelSize: card.unit * 0.85
        }
        Item { Layout.fillHeight: true }
    }
}
