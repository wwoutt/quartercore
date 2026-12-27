// Commander hubs, all-in-one coolers and motherboard fan headers: fans, pump, light, LED ports, screen and profiles
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// The page is reloaded every two seconds. The lists count their rows instead of taking the
// data as a model, so open menus and labels being edited survive that.

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Flickable {
    id: page
    contentHeight: content.implicitHeight + 32
    clip: true
    ScrollBar.vertical: ScrollBar {}
    readonly property var cl: backend.active
    readonly property var channels: cl.channels || []
    readonly property var lights: cl.lights || []
    readonly property var lcd: cl.lcd || {}
    // Someone else sets the light, so OpenLinkHub refuses an effect
    readonly property bool lightTaken: !!cl.cluster || !!cl.openRgb
    readonly property bool fixedPump: channels.some(c => c.fixedSpeeds)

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
                Label { text: cl.product || ""; font.pixelSize: 26 }
                Label { text: (cl.firmware ? qsTr("Firmware %1").arg(cl.firmware) + " · " : "") + qsTr("Driven by OpenLinkHub"); opacity: 0.6 }
            }
            Item { Layout.fillWidth: true }
            UserProfiles { visible: !!cl.hasProfiles; controller: coolerDevice }
            Button {
                text: qsTr("Open in browser")
                icon.name: "internet-web-browser"
                onClicked: backend.openInBrowser(cl.serial)
            }
        }

        // The whole device
        Frame {
            Layout.fillWidth: true
            GridLayout {
                anchors.fill: parent
                columns: 4
                columnSpacing: 16
                rowSpacing: 10

                Label { text: page.fixedPump ? qsTr("All fans") : qsTr("All fans and pump") }
                ComboBox {
                    objectName: "allSpeeds"
                    Layout.fillWidth: true
                    model: [qsTr("Choose a speed profile…")].concat(cl.speedChoices || [])
                    onActivated: index => { if (index > 0) coolerDevice.setAllSpeeds(currentText); currentIndex = 0 }
                }
                Label { text: qsTr("All lighting"); visible: page.lights.length > 0 }
                ComboBox {
                    visible: page.lights.length > 0
                    enabled: !page.lightTaken
                    Layout.fillWidth: true
                    model: [qsTr("Choose an RGB profile…")].concat(cl.rgbModes || [])
                    onActivated: index => { if (index > 0) coolerDevice.setAllLights(currentText); currentIndex = 0 }
                }

                Label { visible: !!cl.hasBrightness; text: qsTr("Brightness") }
                RowLayout {
                    visible: !!cl.hasBrightness
                    Layout.fillWidth: true
                    Slider {
                        id: brightness
                        Layout.fillWidth: true
                        from: 0; to: 100
                        onPressedChanged: if (!pressed) coolerDevice.setBrightness(Math.round(value))
                        Binding on value { when: !brightness.pressed; value: cl.brightness || 0 }
                    }
                    Label { text: Math.round(brightness.value) + " %"; Layout.preferredWidth: 45 }
                }
                RowLayout {
                    visible: !!cl.hasCluster || !!cl.hasOpenRgb || !!cl.hasGpuSource
                    Layout.columnSpan: 2
                    spacing: 16
                    Switch {
                        visible: !!cl.hasCluster
                        enabled: !cl.openRgb
                        text: qsTr("RGB cluster")
                        checked: !!cl.cluster
                        onToggled: coolerDevice.setCluster(checked)
                        ToolTip.visible: hovered
                        ToolTip.text: qsTr("One effect across all devices in the cluster.")
                    }
                    Switch {
                        visible: !!cl.hasOpenRgb
                        enabled: !cl.cluster
                        text: qsTr("OpenRGB")
                        checked: !!cl.openRgb
                        onToggled: coolerDevice.setOpenRgb(checked)
                        ToolTip.visible: hovered
                        ToolTip.text: qsTr("Let OpenRGB set the light.")
                    }
                    Switch {
                        visible: !!cl.hasGpuSource
                        text: qsTr("Follow the GPU liquid")
                        checked: !!cl.gpuSource
                        onToggled: coolerDevice.setGpuSource(checked)
                        ToolTip.visible: hovered
                        ToolTip.text: qsTr("Liquid temperature profiles use the GPU's liquid instead of the CPU's.")
                    }
                }
            }
        }

        // Fans, pump and temperature probes
        Label { text: qsTr("Fans, pump and sensors"); font.pixelSize: 18 }
        Label { visible: page.channels.length === 0; text: qsTr("OpenLinkHub found no fans here."); opacity: 0.7 }
        Repeater {
            model: page.channels.length
            delegate: Frame {
                id: fan
                required property int index
                readonly property var row: page.channels[index] || {}
                Layout.fillWidth: true
                RowLayout {
                    anchors.fill: parent
                    spacing: 16
                    NameField { controller: coolerDevice; row: fan.row }
                    Label {
                        visible: !!fan.row.hasSpeed
                        text: (fan.row.rpm || 0) + " RPM"
                        font.pixelSize: 20
                        font.bold: true
                        Layout.preferredWidth: 110
                    }
                    Label {
                        visible: !!fan.row.temperature
                        text: (fan.row.pump ? qsTr("Liquid %1").arg(fan.row.temperature) : fan.row.temperature) || ""
                        font.pixelSize: fan.row.hasSpeed ? 14 : 20
                        font.bold: !fan.row.hasSpeed
                    }
                    Label {
                        visible: (fan.row.gpuRpm ?? -1) >= 0
                        text: qsTr("GPU: %1 RPM, liquid %2").arg(fan.row.gpuRpm || 0).arg(fan.row.gpuTemperature || "–")
                        opacity: 0.7
                    }
                    Item { Layout.fillWidth: true }
                    Label { visible: header.visible; text: qsTr("Driven by"); opacity: 0.6 }
                    Choice {
                        id: header
                        objectName: "header" + fan.index
                        visible: (fan.row.headerModes || []).length > 0
                        Layout.fillWidth: false
                        Layout.preferredWidth: 110
                        options: fan.row.headerModes || []
                        current: fan.row.headerMode ?? -1
                        onChosen: value => coolerDevice.setHeaderMode(fan.row.channelId, value)
                        ToolTip.visible: hovered
                        ToolTip.text: qsTr("PWM: OpenLinkHub sets the speed with the speed profile. BIOS or Q-FAN: the motherboard does it itself.")
                    }
                    Label { visible: !!fan.row.hasSpeed; text: fan.row.fixedSpeeds ? qsTr("Pump speed") : qsTr("Speed profile"); opacity: 0.6 }
                    ComboBox {
                        objectName: "speed" + fan.index
                        visible: !!fan.row.hasSpeed
                        enabled: !fan.row.byBios
                        Layout.preferredWidth: 220
                        model: fan.row.speedChoices || []
                        currentIndex: (fan.row.speedChoices || []).indexOf(fan.row.speedProfile)
                        onActivated: coolerDevice.setSpeed(fan.row.channelId, currentText)
                    }
                }
            }
        }

        // Light
        Label { visible: page.lights.length > 0; text: qsTr("Lighting"); font.pixelSize: 18 }
        Label {
            visible: page.lights.length > 0 && page.lightTaken
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.7
            text: cl.openRgb ? qsTr("OpenRGB sets the light now. Turn it off to choose effects here.")
                             : qsTr("The RGB cluster sets the light now. Turn it off to choose effects here.")
        }
        Repeater {
            model: page.lights.length
            delegate: Frame {
                id: light
                required property int index
                readonly property var row: page.lights[index] || {}
                Layout.fillWidth: true
                RowLayout {
                    anchors.fill: parent
                    spacing: 16
                    NameField { controller: coolerDevice; row: light.row; light: 1; editable: !!light.row.canLabel }
                    Item { Layout.fillWidth: true }
                    Label { text: qsTr("Effect"); opacity: 0.6 }
                    ComboBox {
                        objectName: "light" + light.index
                        Layout.preferredWidth: 220
                        enabled: !page.lightTaken
                        model: cl.rgbModes || []
                        currentIndex: (cl.rgbModes || []).indexOf(light.row.rgbProfile)
                        onActivated: coolerDevice.setLight(light.row.channelId, currentText)
                    }
                    Button {
                        objectName: "options" + light.index
                        visible: !!light.row.hasColors || !!light.row.hasProbe || !!light.row.hasLeds
                        text: qsTr("More…")
                        onClicked: options.edit(light.row)
                    }
                }
            }
        }

        LedPorts { controller: coolerDevice }

        // Screen on the pump
        Frame {
            visible: !!page.lcd.modes
            Layout.fillWidth: true
            GridLayout {
                anchors.fill: parent
                columns: 6
                columnSpacing: 16
                rowSpacing: 10
                Label { text: qsTr("Screen on the pump"); font.bold: true; Layout.columnSpan: 6 }
                Label { text: qsTr("Shows") }
                Choice { options: page.lcd.modes || []; current: page.lcd.mode || 0; onChosen: value => coolerDevice.setLcd("mode", value) }
                Label { text: qsTr("Rotation") }
                Choice { options: page.lcd.rotations || []; current: page.lcd.rotation || 0; onChosen: value => coolerDevice.setLcd("rotation", value) }
                Label { text: qsTr("Brightness") }
                Choice { options: page.lcd.levels || []; current: page.lcd.brightness || 0; onChosen: value => coolerDevice.setLcd("brightness", value) }
                Label {
                    Layout.columnSpan: 6
                    text: qsTr("Choose or upload pictures in the browser.")
                    opacity: 0.6
                }
            }
        }

        // Power supply rails (Commander PRO)
        Frame {
            visible: (cl.rails || []).length > 0
            Layout.fillWidth: true
            RowLayout {
                spacing: 24
                Label { text: qsTr("Voltages"); font.bold: true }
                Repeater {
                    model: (cl.rails || []).length
                    delegate: Label {
                        required property int index
                        readonly property var row: (cl.rails || [])[index] || {}
                        text: (row.name || "") + ": " + Number(row.volts || 0).toFixed(2) + " V"
                    }
                }
            }
        }
    }

    CoolerLightDialog { id: options; objectName: "options"; controller: coolerDevice; probes: cl.probes || [] }
}
