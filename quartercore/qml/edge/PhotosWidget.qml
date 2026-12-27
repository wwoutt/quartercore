// Photos: a slideshow of a folder on this computer, fading from one photo to the next
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

EdgeCard {
    id: card
    title: settings.headerText || ""

    // The new photo loads into the hidden image, then the two swap and fade
    property bool showFirst: true
    property string current: info.photo || ""
    onCurrentChanged: {
        if (!current) return
        if (showFirst) second.source = current
        else first.source = current
        showFirst = !showFirst
    }

    Label {
        visible: !info.available
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        textFormat: Text.PlainText
        text: info.reason === "noPhotos" ? qsTr("No photos in %1").arg(info.folder || "")
            : info.reason === "noFolder" ? qsTr("The folder %1 doesn't exist; choose one in the settings").arg(info.folder || "")
            : ""
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    Item {
        visible: !!info.available
        anchors.fill: parent
        anchors.margins: -8
        Image {
            id: first
            anchors.fill: parent
            fillMode: card.settings.fill ? Image.PreserveAspectCrop : Image.PreserveAspectFit
            asynchronous: true
            autoTransform: true
            sourceSize: Qt.size(width, height)
            opacity: card.showFirst && status === Image.Ready ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 800 } }
        }
        Image {
            id: second
            anchors.fill: parent
            fillMode: card.settings.fill ? Image.PreserveAspectCrop : Image.PreserveAspectFit
            asynchronous: true
            autoTransform: true
            sourceSize: Qt.size(width, height)
            opacity: !card.showFirst && status === Image.Ready ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 800 } }
        }
        Label {
            visible: !!settings.showName
            anchors { left: parent.left; bottom: parent.bottom; margins: 8 }
            textFormat: Text.PlainText
            text: (info.name || "") + "  " + (info.number || 0) + "/" + (info.count || 0)
            color: "#ffffff"
            style: Text.Outline
            styleColor: "#000000"
            font.pixelSize: card.unit * 0.7
        }
    }
}
