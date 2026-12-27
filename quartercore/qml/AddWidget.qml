// Choosing a widget to add: a list with a search field
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Popup {
    id: popup
    objectName: "addWidget"
    width: 340
    height: Math.min(460, parent ? parent.height : 460)
    modal: true
    padding: 10

    readonly property var found: edgeEditor.available.filter(
        w => w.name.toLowerCase().indexOf(search.text.trim().toLowerCase()) >= 0)

    function choose(widget) {
        close()
        if (widget.custom) edgeEditor.addCustom(widget.custom)
        else edgeEditor.add(widget.id)
    }
    onOpened: { search.text = ""; search.forceActiveFocus() }

    contentItem: ColumnLayout {
        spacing: 8
        TextField {
            id: search
            Layout.fillWidth: true
            placeholderText: qsTr("Search a widget")
            onAccepted: if (popup.found.length > 0) popup.choose(popup.found[0])
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: popup.found
            ScrollBar.vertical: ScrollBar {}
            delegate: ItemDelegate {
                required property var modelData
                width: ListView.view.width
                text: modelData.name + (modelData.count > 0 ? "  (" + modelData.count + ")" : "")
                onClicked: popup.choose(modelData)
            }
        }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.6
            font.pixelSize: 12
            text: qsTr("The number shows how many of it you have already. You can add a widget again, for example the weather in a second city.")
        }
    }
}
