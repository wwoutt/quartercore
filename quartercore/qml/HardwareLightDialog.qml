// The settings of the light an LT100 shows by itself: colours, speed and direction
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Dialog {
    id: dialog
    property var speeds: []
    property var light: ({})
    // The edited values; a copy, so the reload every two seconds doesn't undo them
    property var work: ({})

    function edit(row) {
        light = row
        work = { start: row.start, end: row.end, alternate: row.alternate, direction: row.direction, speed: row.speed }
        open()
    }
    function set(key, value) { work = Object.assign({}, work, { [key]: value }) }
    function hex(c) {
        const h = v => ("0" + Math.round(v * 255).toString(16)).slice(-2)
        return "#" + h(c.r) + h(c.g) + h(c.b)
    }

    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    title: light.name || ""
    standardButtons: Dialog.Save | Dialog.Cancel
    onAccepted: lightDevice.setHardwareOptions(light.value, work)

    GridLayout {
        columns: 2
        columnSpacing: 12
        rowSpacing: 10
        Label { visible: dialog.light.colors > 0; text: dialog.light.colors > 1 ? qsTr("First colour") : qsTr("Colour") }
        ColorButton {
            visible: dialog.light.colors > 0
            value: dialog.work.start || "black"
            onPicked: c => dialog.set("start", dialog.hex(c))
        }
        Label { visible: dialog.light.colors > 1; text: qsTr("Last colour") }
        ColorButton {
            visible: dialog.light.colors > 1
            value: dialog.work.end || "black"
            onPicked: c => dialog.set("end", dialog.hex(c))
        }
        Switch {
            objectName: "alternate"
            visible: !!dialog.light.canAlternate
            Layout.columnSpan: 2
            text: qsTr("Alternate between these colours")
            checked: !!dialog.work.alternate
            onToggled: dialog.set("alternate", checked)
        }
        Label { visible: !!dialog.light.hasSpeed; text: qsTr("Speed") }
        Choice {
            visible: !!dialog.light.hasSpeed
            options: dialog.speeds
            current: dialog.work.speed || 0
            onChosen: value => dialog.set("speed", value)
        }
        Label { visible: !!dialog.light.hasDirection; text: qsTr("Direction") }
        Choice {
            visible: !!dialog.light.hasDirection
            options: [{ value: 0, name: qsTr("Left") }, { value: 1, name: qsTr("Right") }]
            current: dialog.work.direction || 0
            onChosen: value => dialog.set("direction", value)
        }
        Label {
            visible: !dialog.light.colors && !dialog.light.hasSpeed && !dialog.light.hasDirection
            Layout.columnSpan: 2
            text: qsTr("This light has no settings.")
        }
    }
}
