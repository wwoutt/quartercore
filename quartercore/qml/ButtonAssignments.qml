// What the buttons of a headset or mouse do (taken out of HeadsetPage.qml)
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Frame {
    id: panel
    property var buttons: []
    property var types: []
    property var controller
    ColumnLayout {
        anchors.fill: parent
        spacing: 8
        Label { text: qsTr("Buttons"); font.bold: true }
        Repeater {
            model: panel.buttons
            delegate: RowLayout {
                id: button
                Layout.fillWidth: true
                spacing: 10
                // Edited copy of the assignment; reset when the saved data changes
                property var work: Object.assign({}, modelData)
                readonly property var values: panel.controller.buttonValues[String(work.type)] || []
                readonly property bool changed: JSON.stringify(work) !== JSON.stringify(modelData)
                function set(name, value) {
                    const copy = Object.assign({}, work)
                    copy[name] = value
                    work = copy
                }

                Label { text: modelData.name; font.bold: true; Layout.preferredWidth: 110 }
                CheckBox {
                    text: qsTr("Default action")
                    checked: !!button.work.enabled
                    onToggled: button.set("enabled", checked)
                }
                CheckBox {
                    text: qsTr("Hold")
                    enabled: !button.work.enabled
                    checked: !!button.work.pressAndHold
                    onToggled: button.set("pressAndHold", checked)
                    ToolTip.visible: hovered
                    ToolTip.text: qsTr("Keeps sending the action until the button is released.")
                }
                CheckBox {
                    text: qsTr("On release")
                    enabled: !button.work.enabled
                    checked: !!button.work.onRelease
                    onToggled: button.set("onRelease", checked)
                    ToolTip.visible: hovered
                    ToolTip.text: qsTr("Runs the action when the button is released instead of pressed.")
                }
                ComboBox {
                    enabled: !button.work.enabled
                    textRole: "label"
                    valueRole: "value"
                    model: panel.types.map(o => ({ value: o.value, label: qsTr(o.name) }))
                    currentIndex: panel.types.findIndex(o => o.value === button.work.type)
                    onActivated: {
                        const list = panel.controller.buttonValues[String(currentValue)] || []
                        button.work = Object.assign({}, button.work,
                                                    { type: currentValue, value: list.length > 0 ? list[0].value : 0 })
                    }
                }
                ComboBox {
                    Layout.fillWidth: true
                    visible: button.values.length > 0
                    enabled: !button.work.enabled
                    editable: button.values.length > 20
                    textRole: "name"
                    valueRole: "value"
                    model: button.values
                    currentIndex: button.values.findIndex(o => o.value === button.work.value)
                    onActivated: button.set("value", currentValue)
                    onAccepted: {
                        const i = find(editText, Qt.MatchContains)
                        if (i >= 0) { currentIndex = i; button.set("value", button.values[i].value) }
                    }
                }
                Item { Layout.fillWidth: true; visible: button.values.length === 0 }
                Button {
                    text: qsTr("Save")
                    icon.name: "document-save"
                    enabled: button.changed
                    highlighted: enabled
                    onClicked: panel.controller.setButton(modelData.keyId, button.work)
                }
            }
        }
    }
}
