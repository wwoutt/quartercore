// Mouse: DPI stages, lighting, sensor settings, gestures, buttons and profiles
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// One page for all mice; it shows only the settings the mouse has. Like the web
// interface, a wireless mouse only shows them while it is switched on.

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Flickable {
    id: page
    contentHeight: content.implicitHeight + 32
    clip: true
    ScrollBar.vertical: ScrollBar {}
    readonly property var ms: backend.active

    // Unsaved edits, by stage, zone or tilt id
    property var dpi: ({})
    property var stageColors: ({})
    property var zoneEdits: ({})
    property var tiltEdits: ({})

    readonly property string serial: ms.serial || ""
    onSerialChanged: { dpi = ({}); stageColors = ({}); zoneEdits = ({}); tiltEdits = ({}) }

    function hex(c) {
        const h = v => ("0" + Math.round(v * 255).toString(16)).slice(-2)
        return "#" + h(c.r) + h(c.g) + h(c.b)
    }
    function edit(name, key, value) {
        const copy = Object.assign({}, page[name])
        copy[key] = value
        page[name] = copy
    }
    function count(map) { return Object.keys(map).length }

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
                Label { text: ms.product || ""; font.pixelSize: 26 }
                Label {
                    text: (!ms.connected ? qsTr("Switched off") + " · " : ms.hasBattery ? qsTr("Battery %1 %").arg(ms.battery || 0) + " · " : "")
                          + (ms.drivenBy === "quartercore-core" ? qsTr("Driven by quartercore-core") : qsTr("Driven by OpenLinkHub"))
                    opacity: 0.6
                }
            }
            Item { Layout.fillWidth: true }
            UserProfiles { visible: !!ms.connected; controller: mouseDevice }
            Button {
                text: qsTr("Open in browser")
                icon.name: "internet-web-browser"
                onClicked: backend.openInBrowser(ms.serial)
            }
        }

        Label {
            visible: !ms.connected
            Layout.fillWidth: true
            Layout.topMargin: 40
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.pixelSize: 16
            opacity: 0.8
            text: qsTr("The mouse is switched off, asleep or out of range. Move it or switch it on to change its settings.")
        }

        // DPI
        Frame {
            visible: !!ms.connected && (ms.stages || []).length > 0
            Layout.fillWidth: true
            ColumnLayout {
                anchors.fill: parent
                spacing: 8
                RowLayout {
                    Label { text: qsTr("DPI"); font.bold: true; Layout.fillWidth: true }
                    Button {
                        text: qsTr("Undo")
                        enabled: page.count(page.dpi) + page.count(page.stageColors) > 0
                        onClicked: { page.dpi = ({}); page.stageColors = ({}) }
                    }
                    Button {
                        text: qsTr("Save")
                        icon.name: "document-save"
                        enabled: page.count(page.dpi) + page.count(page.stageColors) > 0
                        highlighted: enabled
                        onClicked: {
                            mouseDevice.setStages(page.dpi, page.stageColors)
                            page.dpi = ({})
                            page.stageColors = ({})
                        }
                    }
                }
                Repeater {
                    model: ms.stages || []
                    delegate: RowLayout {
                        id: stage
                        required property var modelData
                        readonly property string key: String(modelData.id)
                        readonly property int current: page.dpi[key] !== undefined ? page.dpi[key] : modelData.value
                        Layout.fillWidth: true
                        spacing: 10
                        Label {
                            text: stage.modelData.name
                            font.bold: page.dpi[stage.key] !== undefined
                            Layout.preferredWidth: 110
                        }
                        Slider {
                            Layout.fillWidth: true
                            from: ms.minDpi || 100
                            to: ms.maxDpi || 100
                            value: stage.current
                            // Steps of 100 like the web page, without the tick marks of the KDE style
                            onMoved: page.edit("dpi", stage.key,
                                               Math.max(from, Math.min(to, Math.round(value / 100) * 100)))
                        }
                        SpinBox {
                            Layout.preferredWidth: 130
                            editable: true
                            from: ms.minDpi || 100
                            to: ms.maxDpi || 100
                            stepSize: 100
                            value: stage.current
                            onValueModified: page.edit("dpi", stage.key, value)
                        }
                        ColorButton {
                            visible: stage.modelData.color !== ""
                            value: page.stageColors[stage.key] || stage.modelData.color || "#000000"
                            dialogTitle: stage.modelData.name
                            onPicked: c => page.edit("stageColors", stage.key, page.hex(c))
                        }
                    }
                }
            }
        }

        // Lighting
        Frame {
            visible: !!ms.connected && (!!ms.hasLighting || !!ms.hasBrightness)
            Layout.fillWidth: true
            GridLayout {
                anchors.fill: parent
                columns: 4
                columnSpacing: 16
                rowSpacing: 10
                Label { text: qsTr("Lighting"); font.bold: true; Layout.columnSpan: 4 }

                Label { text: qsTr("Effect"); visible: !!ms.hasLighting }
                ComboBox {
                    visible: !!ms.hasLighting
                    Layout.fillWidth: true
                    model: ms.rgbModes || []
                    currentIndex: (ms.rgbModes || []).indexOf(ms.rgbMode)
                    onActivated: mouseDevice.setRgbMode(currentText)
                }
                Label { text: qsTr("Brightness"); visible: !!ms.hasBrightness }
                RowLayout {
                    visible: !!ms.hasBrightness
                    Layout.fillWidth: true
                    Slider {
                        id: brightness
                        Layout.fillWidth: true
                        from: 0; to: 100
                        value: ms.brightness || 0
                        onPressedChanged: if (!pressed) mouseDevice.setBrightness(Math.round(value))
                        Binding on value { when: !brightness.pressed; value: ms.brightness || 0 }
                    }
                    Label { text: Math.round(brightness.value) + " %"; Layout.preferredWidth: 45 }
                }

                Label {
                    text: qsTr("Zone colours")
                    visible: (ms.zones || []).length > 0
                    ToolTip.visible: zoneHover.hovered
                    ToolTip.text: qsTr("Used by the effect \"mouse\".")
                    HoverHandler { id: zoneHover }
                }
                RowLayout {
                    Layout.columnSpan: 3
                    visible: (ms.zones || []).length > 0
                    spacing: 10
                    Flow {
                        Layout.fillWidth: true
                        spacing: 14
                        Repeater {
                            model: ms.zones || []
                            delegate: Row {
                                id: zone
                                required property var modelData
                                spacing: 6
                                ColorButton {
                                    value: page.zoneEdits[zone.modelData.id] || zone.modelData.color
                                    dialogTitle: zone.modelData.name
                                    onPicked: c => page.edit("zoneEdits", zone.modelData.id, page.hex(c))
                                }
                                Label { text: qsTr(zone.modelData.name); anchors.verticalCenter: parent.verticalCenter }
                            }
                        }
                    }
                    Button {
                        text: qsTr("Save")
                        icon.name: "document-save"
                        enabled: page.count(page.zoneEdits) > 0
                        highlighted: enabled
                        onClicked: { mouseDevice.setZoneColors(page.zoneEdits); page.zoneEdits = ({}) }
                    }
                }
            }
        }

        // Settings
        Frame {
            visible: !!ms.connected && (ms.switches || []).length + (ms.choices || []).length > 0
            Layout.fillWidth: true
            ColumnLayout {
                anchors.fill: parent
                spacing: 10
                Label { text: qsTr("Settings"); font.bold: true }
                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 24
                    rowSpacing: 8
                    Repeater {
                        model: ms.choices || []
                        delegate: RowLayout {
                            id: choice
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            Label { text: qsTr(choice.modelData.name); Layout.preferredWidth: 140 }
                            ComboBox {
                                Layout.fillWidth: true
                                textRole: "label"
                                valueRole: "value"
                                model: choice.modelData.options.map(o => ({ value: o.value, label: qsTr(o.name) }))
                                currentIndex: choice.modelData.options.findIndex(o => o.value === choice.modelData.value)
                                onActivated: mouseDevice.setChoice(choice.modelData.key, currentValue)
                            }
                        }
                    }
                    Repeater {
                        model: ms.switches || []
                        delegate: Switch {
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            text: qsTr(modelData.name)
                            checked: modelData.on
                            onToggled: mouseDevice.setSwitch(modelData.key, checked)
                        }
                    }
                }
            }
        }

        // Gestures by tilting the mouse
        Frame {
            visible: !!ms.connected && !!ms.hasGestures
            Layout.fillWidth: true
            ColumnLayout {
                anchors.fill: parent
                spacing: 8
                RowLayout {
                    Switch {
                        id: gestures
                        text: qsTr("Tilt gestures")
                        checked: !!ms.gestures
                        onToggled: mouseDevice.setGestures(checked, {})
                    }
                    Item { Layout.fillWidth: true }
                    Button {
                        text: qsTr("Save")
                        icon.name: "document-save"
                        enabled: page.count(page.tiltEdits) > 0
                        highlighted: enabled
                        onClicked: { mouseDevice.setGestures(!!ms.gestures, page.tiltEdits); page.tiltEdits = ({}) }
                    }
                }
                Repeater {
                    model: ms.tilts || []
                    delegate: RowLayout {
                        id: tilt
                        required property var modelData
                        readonly property string key: String(modelData.id)
                        readonly property int current: page.tiltEdits[key] !== undefined ? page.tiltEdits[key] : modelData.value
                        Layout.fillWidth: true
                        Label { text: tilt.modelData.name; Layout.preferredWidth: 140 }
                        Slider {
                            Layout.fillWidth: true
                            from: 10; to: 80
                            value: tilt.current
                            onMoved: page.edit("tiltEdits", tilt.key, Math.round(value / 10) * 10)
                        }
                        Label { text: tilt.current + "°"; Layout.preferredWidth: 45 }
                    }
                }
            }
        }

        ButtonAssignments {
            visible: !!ms.connected && (ms.buttons || []).length > 0
            Layout.fillWidth: true
            buttons: ms.buttons || []
            types: ms.buttonTypes || []
            controller: mouseDevice
        }
    }
}
