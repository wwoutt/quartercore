// Controller: light, vibration, thumbsticks, triggers, buttons and profiles
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// Like the web interface, a wireless controller only shows its settings while it is switched on.

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Flickable {
    id: page
    contentHeight: content.implicitHeight + 32
    clip: true
    ScrollBar.vertical: ScrollBar {}
    readonly property var ct: backend.active
    // Unsaved edits belong to one device and profile
    readonly property string source: (ct.serial || "") + "/" + (ct.userProfile || "")
    property var zoneEdits: ({})
    onSourceChanged: zoneEdits = ({})

    // The four curves of the web page, for points at 0, 20, 40, 60, 80 and 100
    readonly property var presets: [
        { name: qsTr("Linear"), y: [0, 20, 40, 60, 80, 100] },
        { name: qsTr("Dynamic"), y: [0, 35, 45, 55, 70, 100] },
        { name: qsTr("Exponential"), y: [0, 5, 15, 30, 60, 100] },
        { name: qsTr("Aggressive"), y: [0, 40, 70, 85, 95, 100] }
    ]

    function hex(c) {
        const h = v => ("0" + Math.round(v * 255).toString(16)).slice(-2)
        return "#" + h(c.r) + h(c.g) + h(c.b)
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
                Label { text: ct.product || ""; font.pixelSize: 26 }
                Label {
                    text: (!ct.connected ? qsTr("Switched off") + " · " : ct.hasBattery ? qsTr("Battery %1 %").arg(ct.battery || 0) + " · " : "")
                          + (ct.drivenBy === "quartercore-core" ? qsTr("Driven by quartercore-core") : qsTr("Driven by OpenLinkHub"))
                    opacity: 0.6
                }
            }
            Item { Layout.fillWidth: true }
            UserProfiles { visible: !!ct.connected; controller: controllerDevice }
            Button {
                text: qsTr("Open in browser")
                icon.name: "internet-web-browser"
                onClicked: backend.openInBrowser(ct.serial)
            }
        }

        Label {
            visible: !ct.connected
            Layout.fillWidth: true
            Layout.topMargin: 40
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.pixelSize: 16
            opacity: 0.8
            text: qsTr("The controller is switched off, asleep or out of range. Switch it on to change its settings.")
        }

        // Lighting and sleep
        Frame {
            visible: !!ct.connected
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
                    model: ct.rgbModes || []
                    currentIndex: (ct.rgbModes || []).indexOf(ct.rgbMode)
                    onActivated: controllerDevice.setRgbMode(currentText)
                }
                Label { text: qsTr("Brightness") }
                RowLayout {
                    Layout.fillWidth: true
                    Slider {
                        id: brightness
                        Layout.fillWidth: true
                        from: 0; to: 100
                        onPressedChanged: if (!pressed) controllerDevice.setBrightness(Math.round(value))
                        Binding on value { when: !brightness.pressed; value: ct.brightness || 0 }
                    }
                    Label { text: Math.round(brightness.value) + " %"; Layout.preferredWidth: 45 }
                }

                Label {
                    text: qsTr("Zone colours")
                    visible: (ct.zones || []).length > 0
                    ToolTip.visible: zoneHover.hovered
                    ToolTip.text: qsTr("Used by the effect \"controller\".")
                    HoverHandler { id: zoneHover }
                }
                RowLayout {
                    visible: (ct.zones || []).length > 0
                    spacing: 14
                    Repeater {
                        model: ct.zones || []
                        delegate: Row {
                            id: zone
                            required property var modelData
                            spacing: 6
                            ColorButton {
                                value: page.zoneEdits[zone.modelData.id] || zone.modelData.color
                                dialogTitle: qsTr(zone.modelData.name)
                                onPicked: c => {
                                    const copy = Object.assign({}, page.zoneEdits)
                                    copy[zone.modelData.id] = page.hex(c)
                                    page.zoneEdits = copy
                                }
                            }
                            Label { text: qsTr(zone.modelData.name); anchors.verticalCenter: parent.verticalCenter }
                        }
                    }
                    Item { Layout.fillWidth: true }
                    Button {
                        text: qsTr("Save")
                        icon.name: "document-save"
                        enabled: Object.keys(page.zoneEdits).length > 0
                        highlighted: enabled
                        onClicked: { controllerDevice.setZoneColors(page.zoneEdits); page.zoneEdits = ({}) }
                    }
                }
                Label { text: qsTr("Sleep after"); visible: (ct.sleepModes || []).length > 0 }
                ComboBox {
                    visible: (ct.sleepModes || []).length > 0
                    Layout.fillWidth: true
                    textRole: "label"
                    valueRole: "value"
                    model: (ct.sleepModes || []).map(o => ({ value: o.value, label: qsTr(o.name) }))
                    currentIndex: (ct.sleepModes || []).findIndex(o => o.value === ct.sleepMode)
                    onActivated: controllerDevice.setSleep(currentValue)
                }
            }
        }

        // Vibration
        Frame {
            visible: !!ct.connected
            Layout.fillWidth: true
            GridLayout {
                anchors.fill: parent
                columns: 3
                columnSpacing: 16
                Label { text: qsTr("Vibration"); font.bold: true }
                Label {
                    text: qsTr("The controller vibrates for a moment when you change it.")
                    opacity: 0.6
                    Layout.columnSpan: 2
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                }
                Repeater {
                    model: 2
                    delegate: RowLayout {
                        id: motor
                        required property int index
                        readonly property int saved: (ct.vibration || [0, 0])[index]
                        Layout.columnSpan: 3
                        Layout.fillWidth: true
                        Label { text: motor.index === 0 ? qsTr("Left") : qsTr("Right"); Layout.preferredWidth: 140 }
                        Slider {
                            id: strength
                            Layout.fillWidth: true
                            from: 0; to: 100
                            onPressedChanged: if (!pressed && Math.round(value) !== motor.saved)
                                                  controllerDevice.setVibration(motor.index, Math.round(value))
                            Binding on value { when: !strength.pressed; value: motor.saved }
                        }
                        Label { text: Math.round(strength.value) + " %"; Layout.preferredWidth: 45 }
                    }
                }
            }
        }

        // Thumbsticks as a mouse
        RowLayout {
            visible: !!ct.connected
            Layout.fillWidth: true
            spacing: 14
            Repeater {
                model: 2
                delegate: Frame {
                    id: stick
                    required property int index
                    readonly property var saved: (ct.sticks || [])[index] || ({})
                    property var edits: ({})
                    readonly property var form: Object.assign({}, saved, edits)
                    readonly property bool changed: ["mode", "x", "y", "invert"].some(k => form[k] !== saved[k])
                    readonly property string source: page.source
                    onSourceChanged: edits = ({})
                    function set(name, value) {
                        const copy = Object.assign({}, edits)
                        copy[name] = value
                        edits = copy
                    }
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    GridLayout {
                        anchors.fill: parent
                        columns: 3
                        columnSpacing: 12
                        rowSpacing: 8
                        Label {
                            text: stick.index === 0 ? qsTr("Left thumbstick") : qsTr("Right thumbstick")
                            font.bold: true
                            Layout.columnSpan: 2
                            Layout.fillWidth: true
                        }
                        Button {
                            text: qsTr("Save")
                            icon.name: "document-save"
                            enabled: stick.changed
                            highlighted: enabled
                            onClicked: { controllerDevice.setStick(stick.index, stick.form) }
                        }
                        Label { text: qsTr("Works as") }
                        ComboBox {
                            Layout.columnSpan: 2
                            Layout.fillWidth: true
                            textRole: "label"
                            valueRole: "value"
                            model: (ct.stickModes || []).map(o => ({ value: o.value, label: qsTr(o.name) }))
                            currentIndex: (ct.stickModes || []).findIndex(o => o.value === stick.form.mode)
                            onActivated: stick.set("mode", currentValue)
                        }
                        Label { text: qsTr("Sensitivity X") }
                        Slider {
                            Layout.fillWidth: true
                            enabled: stick.form.mode === 1
                            from: 5; to: 50
                            value: stick.form.x || 5
                            onMoved: stick.set("x", Math.round(value))
                        }
                        Label { text: stick.form.x || 5; Layout.preferredWidth: 45 }
                        Label { text: qsTr("Sensitivity Y") }
                        Slider {
                            Layout.fillWidth: true
                            enabled: stick.form.mode === 1
                            from: 5; to: 50
                            value: stick.form.y || 5
                            onMoved: stick.set("y", Math.round(value))
                        }
                        Label { text: stick.form.y || 5; Layout.preferredWidth: 45 }
                        Switch {
                            Layout.columnSpan: 3
                            text: qsTr("Turn up and down around")
                            checked: !!stick.form.invert
                            onToggled: stick.set("invert", checked)
                        }
                        Label {
                            Layout.columnSpan: 3
                            Layout.fillWidth: true
                            text: qsTr("The sensitivity only counts when the stick works as a mouse.")
                            wrapMode: Text.WordWrap
                            opacity: 0.6
                            font.pixelSize: 12
                        }
                    }
                }
            }
        }

        // Curves and dead zones
        GridLayout {
            visible: !!ct.connected && (ct.analog || []).length > 0
            Layout.fillWidth: true
            columns: page.width > 900 ? 2 : 1
            columnSpacing: 14
            rowSpacing: 14
            Repeater {
                model: (ct.analog || []).length
                delegate: Frame {
                    id: part
                    required property int index
                    readonly property var saved: (ct.analog || [])[index] || ({ points: [], min: 0, max: 0, name: "", id: -1 })
                    property int low: saved.min
                    property int high: saved.max
                    readonly property string source: page.source
                    onSourceChanged: { curve.reset(); undo() }
                    function undo() {
                        low = Qt.binding(() => saved.min)
                        high = Qt.binding(() => saved.max)
                    }
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    ColumnLayout {
                        anchors.fill: parent
                        CurveEditor {
                            id: curve
                            objectName: "curve" + part.index
                            Layout.fillWidth: true
                            title: qsTr(part.saved.name)
                            points: part.saved.points
                            unit: " %"
                            editable: true
                            fixedPoints: true
                            keepEdits: true
                            alsoChanged: part.low !== part.saved.min || part.high !== part.saved.max
                            onUndone: part.undo()
                            onSave: points => controllerDevice.setAnalog(part.saved.id, points, part.low, part.high)
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 6
                            Repeater {
                                // The presets are made for the six points OpenLinkHub uses
                                model: part.saved.points.length === 6 ? page.presets : []
                                delegate: Button {
                                    required property var modelData
                                    text: modelData.name
                                    onClicked: curve.show(modelData.y.map((y, i) => ({ x: i * 20, y: y })))
                                }
                            }
                        }
                        GridLayout {
                            columns: 3
                            Layout.fillWidth: true
                            Label { text: qsTr("Dead zone at the start") }
                            Slider {
                                Layout.fillWidth: true
                                from: 2; to: 15
                                value: part.low
                                onMoved: part.low = Math.round(value)
                            }
                            Label { text: part.low; Layout.preferredWidth: 30 }
                            Label { text: qsTr("Dead zone at the end") }
                            Slider {
                                Layout.fillWidth: true
                                from: 2; to: 15
                                value: part.high
                                onMoved: part.high = Math.round(value)
                            }
                            Label { text: part.high; Layout.preferredWidth: 30 }
                        }
                    }
                }
            }
        }

        ButtonAssignments {
            visible: !!ct.connected && (ct.buttons || []).length > 0
            Layout.fillWidth: true
            buttons: ct.buttons || []
            types: ct.buttonTypes || []
            controller: controllerDevice
        }
    }
}
