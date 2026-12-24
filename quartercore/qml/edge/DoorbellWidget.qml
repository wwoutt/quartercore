// Doorbell: when it rings the camera image fills the widget for a while; otherwise the last ring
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
        text: info.reason === "noHomeAssistant" ? qsTr("Set the Home Assistant address and token in the settings")
            : qsTr("Set the doorbell and camera of Home Assistant in the settings of the widget")
        color: card.subTextColor
        font.pixelSize: card.unit
    }

    Image {
        id: picture
        visible: !!info.available && !!info.image
        anchors.fill: parent
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        cache: false
        opacity: info.ringing ? 1 : 0.45
        source: info.image ? "image://snapshot/" + info.image + "?" + info.stamp : ""
    }

    Rectangle {
        visible: !!info.ringing
        anchors.fill: parent
        color: "transparent"
        border.color: card.accent
        border.width: 4
        radius: 8
        SequentialAnimation on opacity {
            running: !!info.ringing
            loops: Animation.Infinite
            NumberAnimation { to: 0.3; duration: 600 }
            NumberAnimation { to: 1; duration: 600 }
        }
    }

    Label {
        visible: !!info.available
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 6
        text: info.ringing ? "🔔 " + qsTr("Someone is at the door")
            : info.rangAt ? qsTr("Last ring at %1").arg(new Date(info.rangAt * 1000).toLocaleString(Qt.locale(), "d MMM HH:mm"))
            : qsTr("No ring since the kiosk started")
        color: info.ringing ? card.accent : card.textColor
        style: Text.Outline
        styleColor: "black"
        font.pixelSize: card.unit * (info.ringing ? 1.3 : 0.85)
        font.bold: !!info.ringing
    }
}
