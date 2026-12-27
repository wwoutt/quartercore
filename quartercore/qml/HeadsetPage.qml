// Headset: lighting, equalizer, sidetone, mic LED, sleep, buttons and profiles
// Author: wwoutt (2026-11-10), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// Tested on the HS80 MAX WIRELESS. Like the web interface, the settings are
// only shown while the headset is switched on.
// Modified by wwoutt, 2026-12-27: every headset, with only the settings it has

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Flickable {
    id: page
    contentHeight: content.implicitHeight + 32
    clip: true
    ScrollBar.vertical: ScrollBar {}
    readonly property var hs: backend.active

    // Unsaved edits: zone id -> colour
    property var zones: ({})

    readonly property string serial: hs.serial || ""
    onSerialChanged: zones = ({})

    function hex(c) {
        const h = v => ("0" + Math.round(v * 255).toString(16)).slice(-2)
        return "#" + h(c.r) + h(c.g) + h(c.b)
    }
    function edit(name, key, value) {
        const copy = Object.assign({}, page[name])
        copy[key] = value
        page[name] = copy
    }

    ColumnLayout {
        id: content
        x: 24
        y: 20
        width: page.width - 60
        spacing: 14

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            ColumnLayout {
                spacing: 0
                Label { text: hs.product || ""; font.pixelSize: 26 }
                Label {
                    text: (!hs.connected ? qsTr("Switched off") + " · " : hs.hasBattery ? qsTr("Battery %1 %").arg(hs.battery || 0) + " · " : "")
                          + (hs.drivenBy === "quartercore-core" ? qsTr("Driven by quartercore-core") : qsTr("Driven by OpenLinkHub"))
                    opacity: 0.6
                }
            }
            Item { Layout.fillWidth: true }
            UserProfiles { visible: !!hs.connected; controller: headset }
            Button {
                text: qsTr("Open in browser")
                icon.name: "internet-web-browser"
                onClicked: backend.openInBrowser(hs.serial)
            }
        }

        Label {
            visible: !hs.connected
            Layout.fillWidth: true
            Layout.topMargin: 40
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.pixelSize: 16
            opacity: 0.8
            text: qsTr("The headset is switched off or out of range. Switch it on to change its settings.")
        }

        // Lighting
        Frame {
            visible: !!hs.connected && !!hs.hasLighting
            Layout.fillWidth: true
            GridLayout {
                anchors.fill: parent
                columns: 4
                columnSpacing: 16
                rowSpacing: 10
                Label { text: qsTr("Lighting"); font.bold: true; Layout.columnSpan: 4 }

                Label { text: qsTr("Effect") }
                ComboBox {
                    Layout.fillWidth: true
                    model: hs.rgbModes || []
                    currentIndex: (hs.rgbModes || []).indexOf(hs.rgbMode)
                    onActivated: headset.setRgbMode(currentText)
                }
                Label { text: qsTr("Brightness") }
                RowLayout {
                    Layout.fillWidth: true
                    Slider {
                        id: brightness
                        Layout.fillWidth: true
                        from: 0; to: 100
                        value: hs.brightness || 0
                        onPressedChanged: if (!pressed) headset.setBrightness(Math.round(value))
                        Binding on value { when: !brightness.pressed; value: hs.brightness || 0 }
                    }
                    Label { text: Math.round(brightness.value) + " %"; Layout.preferredWidth: 45 }
                }

                Label {
                    text: qsTr("Zone colours")
                    visible: (hs.zones || []).length > 0
                    ToolTip.visible: zoneHover.hovered
                    ToolTip.text: qsTr("Used by the effect \"headset\".")
                    HoverHandler { id: zoneHover }
                }
                RowLayout {
                    Layout.columnSpan: 3
                    visible: (hs.zones || []).length > 0
                    spacing: 10
                    Repeater {
                        model: hs.zones || []
                        delegate: RowLayout {
                            spacing: 6
                            ColorButton {
                                value: page.zones[String(modelData.id)] || modelData.color
                                dialogTitle: modelData.name
                                onPicked: c => page.edit("zones", String(modelData.id), page.hex(c))
                            }
                            Label { text: modelData.name; Layout.rightMargin: 10 }
                        }
                    }
                    Item { Layout.fillWidth: true }
                    Button {
                        text: qsTr("Save")
                        icon.name: "document-save"
                        enabled: Object.keys(page.zones).length > 0
                        highlighted: enabled
                        onClicked: { headset.setZoneColors(page.zones); page.zones = ({}) }
                    }
                }
            }
        }

        EqualizerPanel {
            visible: !!hs.connected && bands.length > 0
            controller: headset
            note: hs.drivenBy === "quartercore-core"
                  ? qsTr("quartercore-core saves the equalizer but doesn't apply it yet, like OpenLinkHub with its audio module off.") : ""
        }

        // Microphone, sidetone, noise cancelling, wheels and sleep
        Frame {
            visible: !!hs.connected && (!!hs.hasSidetone || !!hs.hasMicLed || (hs.sleepModes || []).length > 0)
            Layout.fillWidth: true
            GridLayout {
                anchors.fill: parent
                columns: 4
                columnSpacing: 16
                rowSpacing: 10

                Switch {
                    Layout.columnSpan: 2
                    visible: !!hs.hasSidetone
                    enabled: !!hs.sidetone || !hs.noiseMode
                    text: qsTr("Sidetone (hear your own voice)")
                    checked: !!hs.sidetone
                    onToggled: headset.setSidetone(checked)
                }
                RowLayout {
                    Layout.columnSpan: 2
                    visible: !!hs.hasSidetone
                    enabled: !!hs.sidetone
                    Slider {
                        id: sidetone
                        Layout.fillWidth: true
                        from: 1; to: 100
                        value: hs.sidetoneValue || 0
                        onPressedChanged: if (!pressed) headset.setSidetoneValue(Math.round(value))
                        Binding on value { when: !sidetone.pressed; value: hs.sidetoneValue || 0 }
                    }
                    Label { text: Math.round(sidetone.value) + " %"; Layout.preferredWidth: 45 }
                }

                Label { text: qsTr("Noise cancelling"); visible: (hs.noiseModes || []).length > 0 }
                ComboBox {
                    Layout.fillWidth: true
                    visible: (hs.noiseModes || []).length > 0
                    enabled: !hs.sidetone || !!hs.noiseMode
                    textRole: "label"
                    valueRole: "value"
                    model: (hs.noiseModes || []).map(o => ({ value: o.value, label: qsTr(o.name) }))
                    currentIndex: (hs.noiseModes || []).findIndex(o => o.value === hs.noiseMode)
                    onActivated: headset.setNoiseMode(currentValue)
                }
                Label {
                    Layout.columnSpan: 2
                    Layout.fillWidth: true
                    visible: (hs.noiseModes || []).length > 0
                    wrapMode: Text.WordWrap
                    opacity: 0.6
                    text: qsTr("Noise cancelling and sidetone don't work at the same time.")
                }
                Repeater {
                    model: hs.wheels || []
                    delegate: RowLayout {
                        id: wheel
                        required property var modelData
                        Layout.columnSpan: 2
                        Layout.fillWidth: true
                        Label { text: qsTr(wheel.modelData.name) }
                        ComboBox {
                            Layout.fillWidth: true
                            textRole: "label"
                            valueRole: "value"
                            model: (hs.wheelOptions || []).map(o => ({ value: o.value, label: qsTr(o.name) }))
                            currentIndex: (hs.wheelOptions || []).findIndex(o => o.value === wheel.modelData.value)
                            onActivated: headset.setWheel(wheel.modelData.id, currentValue)
                        }
                    }
                }

                Switch {
                    Layout.columnSpan: 2
                    visible: !!hs.hasMicLed
                    text: qsTr("Mic LED off while the mic is on")
                    checked: !!hs.micLedOff
                    onToggled: headset.setMicLedOff(checked)
                }
                Label { text: qsTr("Sleep after"); visible: (hs.sleepModes || []).length > 0 }
                ComboBox {
                    Layout.fillWidth: true
                    visible: (hs.sleepModes || []).length > 0
                    textRole: "label"
                    valueRole: "value"
                    model: (hs.sleepModes || []).map(o => ({ value: o.value, label: qsTr(o.name) }))
                    currentIndex: (hs.sleepModes || []).findIndex(o => o.value === hs.sleepMode)
                    onActivated: headset.setSleepMode(currentValue)
                }
            }
        }

        ButtonAssignments {
            visible: !!hs.connected && (hs.buttons || []).length > 0
            Layout.fillWidth: true
            buttons: hs.buttons || []
            types: hs.buttonTypes || []
            controller: headset
        }
    }
}
