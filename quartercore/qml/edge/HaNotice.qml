// The "why is there nothing" line of the Home Assistant widgets 99-103
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

Label {
    property var info: ({})
    property string notSetText: ""
    property real unit: 14
    visible: !info.available && info.reason !== "loading"
    anchors.centerIn: parent
    width: parent.width
    horizontalAlignment: Text.AlignHCenter
    wrapMode: Text.WordWrap
    text: info.reason === "noHomeAssistant" ? qsTr("Set the Home Assistant address and token in the settings")
        : info.reason === "unavailable" ? qsTr("Home Assistant says this device is unavailable")
        : info.reason === "noRooms" ? qsTr("No rooms with lights found (give your lights an area in Home Assistant)")
        : info.reason === "noScenes" ? qsTr("No scenes found in Home Assistant")
        : info.reason === "noPeople" ? qsTr("No people found in Home Assistant")
        : notSetText
    color: "#a1a1a1"
    font.pixelSize: unit
}
