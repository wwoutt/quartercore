// The options of one light of a cooler or memory module: own colours, temperature sensor, number of LEDs
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Dialog {
    id: dialog
    property var controller
    property var probes: []
    property var light: ({})
    // The edited values; a copy, so the reload every two seconds doesn't undo them
    property var work: ({})

    function edit(row) {
        light = row
        const part = p => ({ color: p.color, temperature: p.temperature })
        work = { ownColors: row.ownColors, start: part(row.start), middle: part(row.middle), end: part(row.end),
                 speed: row.speed, probe: row.probe, minTemp: row.minTemp, maxTemp: row.maxTemp,
                 ownLeds: row.ownLeds, leds: row.leds }
        open()
    }
    function set(key, value) { work = Object.assign({}, work, { [key]: value }) }
    function setPart(part, key, value) { set(part, Object.assign({}, work[part], { [key]: value })) }
    function hex(c) {
        const h = v => ("0" + Math.round(v * 255).toString(16)).slice(-2)
        return "#" + h(c.r) + h(c.g) + h(c.b)
    }

    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    title: light.label || light.name || ""
    standardButtons: Dialog.Save | Dialog.Cancel
    onAccepted: controller.setLightOptions(light.channelId, work)

    ColumnLayout {
        spacing: 10

        Switch {
            visible: !!dialog.light.hasColors
            text: qsTr("Own colours for this light")
            checked: !!dialog.work.ownColors
            onToggled: dialog.set("ownColors", checked)
        }
        GridLayout {
            visible: !!dialog.light.hasColors
            enabled: !!dialog.work.ownColors
            columns: 3
            columnSpacing: 12
            Repeater {
                model: [{ key: "start", name: qsTr("First colour") }, { key: "middle", name: qsTr("Middle colour") },
                        { key: "end", name: qsTr("Last colour") }]
                delegate: RowLayout {
                    id: row
                    required property var modelData
                    readonly property var part: dialog.work[modelData.key] || {}
                    Layout.columnSpan: 3
                    spacing: 12
                    Label { text: row.modelData.name; Layout.preferredWidth: 130 }
                    ColorButton {
                        value: row.part.color || "black"
                        onPicked: value => dialog.setPart(row.modelData.key, "color", dialog.hex(value))
                    }
                    Label { text: qsTr("from") }
                    SpinBox {
                        from: 0; to: 105
                        editable: true
                        value: Math.round(row.part.temperature || 0)
                        onValueModified: dialog.setPart(row.modelData.key, "temperature", value)
                    }
                    Label { text: "°C" }
                }
            }
            Label { text: qsTr("Time per round") }
            Slider {
                Layout.fillWidth: true
                from: 1; to: 2
                value: dialog.work.speed || 1
                onMoved: dialog.set("speed", Math.round(value * 10) / 10)
            }
            Label { text: Number(dialog.work.speed || 1).toFixed(1); Layout.preferredWidth: 30 }
        }
        Label {
            visible: !!dialog.light.hasColors
            text: qsTr("The temperatures only count for effects that follow a temperature.")
            opacity: 0.6
            font.pixelSize: 12
        }

        GridLayout {
            visible: !!dialog.light.hasProbe && dialog.probes.length > 0
            columns: 2
            columnSpacing: 12
            Label { text: qsTr("Temperature sensor") }
            ComboBox {
                Layout.fillWidth: true
                // OpenLinkHub can't take a sensor away again
                displayText: currentIndex < 0 ? qsTr("None") : currentText
                model: dialog.probes.map(p => p.name)
                currentIndex: dialog.probes.findIndex(p => p.value === dialog.work.probe)
                onActivated: index => dialog.set("probe", dialog.probes[index].value)
            }
            Label { text: qsTr("Lowest and highest") }
            RowLayout {
                enabled: !!dialog.work.probe
                SpinBox {
                    from: 0; to: 100; editable: true
                    value: Math.round(dialog.work.minTemp || 0)
                    onValueModified: dialog.set("minTemp", value)
                }
                SpinBox {
                    from: 0; to: 100; editable: true
                    value: Math.round(dialog.work.maxTemp || 0)
                    onValueModified: dialog.set("maxTemp", value)
                }
                Label { text: "°C" }
            }
        }

        RowLayout {
            visible: !!dialog.light.hasLeds
            spacing: 12
            Switch {
                text: qsTr("Own number of LEDs")
                checked: !!dialog.work.ownLeds
                onToggled: dialog.set("ownLeds", checked)
            }
            SpinBox {
                objectName: "leds"
                enabled: !!dialog.work.ownLeds
                from: 0; to: 50; editable: true
                value: dialog.work.leds || 0
                onValueModified: dialog.set("leds", value)
            }
        }
    }
}
