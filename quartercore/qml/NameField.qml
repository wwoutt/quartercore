// Name and own label of a fan or light
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: field
    property var controller
    property var row: ({})
    property int light: 0
    property bool editable: true
    Layout.preferredWidth: 220
    Layout.maximumWidth: 220
    spacing: 2
    TextField {
        id: input
        visible: field.editable
        Layout.fillWidth: true
        placeholderText: field.row.name || ""
        font.bold: true
        // Keep what the user types while editing
        Binding on text { when: !input.activeFocus; value: field.row.label || "" }
        onEditingFinished: {
            if (text.trim() !== "" && text.trim() !== field.row.label)
                field.controller.setLabel(field.row.channelId, field.light, text)
        }
    }
    Label {
        visible: !field.editable || !!field.row.label || !!field.row.detail
        // Without a label the field above shows the name already
        text: [field.row.label || !field.editable ? field.row.name : "", field.row.detail].filter(t => t).join(" · ")
        font.bold: !field.editable
        opacity: field.editable ? 0.6 : 1
        elide: Text.ElideRight
        Layout.fillWidth: true
    }
}
