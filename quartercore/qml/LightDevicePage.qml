// Lighting nodes, LT100, ST100, mouse mats, memory, separate screens and the NEXUS
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// The page is reloaded every two seconds. The lists count their rows instead of taking the
// data as a model, so open menus and colour pickers survive that.

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Flickable {
    id: page
    contentHeight: content.implicitHeight + 32
    clip: true
    ScrollBar.vertical: ScrollBar {}
    readonly property var ld: backend.active
    readonly property var lights: ld.lights || []
    readonly property var zones: ld.zones || []
    readonly property var lcd: ld.lcd || {}
    readonly property var hardwareLights: ld.hardwareLights || []
    // Someone else sets the light, so OpenLinkHub refuses an effect
    readonly property bool lightTaken: !!ld.cluster || !!ld.openRgb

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
                Label { text: ld.product || ""; font.pixelSize: 26 }
                Label {
                    text: (ld.firmware ? qsTr("Firmware %1").arg(ld.firmware) + " · " : "") + qsTr("Driven by OpenLinkHub")
                          + (ld.temperature ? " · " + qsTr("Liquid %1").arg(ld.temperature) : "")
                    opacity: 0.6
                }
            }
            Item { Layout.fillWidth: true }
            UserProfiles { visible: !!ld.hasProfiles; controller: lightDevice }
            Button {
                text: qsTr("Open in browser")
                icon.name: "internet-web-browser"
                onClicked: backend.openInBrowser(ld.serial)
            }
        }

        // The whole device
        Frame {
            visible: !!ld.hasBrightness
            Layout.fillWidth: true
            GridLayout {
                anchors.fill: parent
                columns: 4
                columnSpacing: 16
                rowSpacing: 10

                Label { visible: !!ld.hasEffect; text: qsTr("Effect") }
                ComboBox {
                    objectName: "effect"
                    visible: !!ld.hasEffect
                    enabled: !page.lightTaken
                    Layout.fillWidth: true
                    model: ld.rgbModes || []
                    currentIndex: (ld.rgbModes || []).indexOf(ld.rgbProfile)
                    onActivated: lightDevice.setRgbMode(currentText)
                }
                Label { visible: page.lights.length > 0; text: qsTr("All lighting") }
                ComboBox {
                    visible: page.lights.length > 0
                    enabled: !page.lightTaken
                    Layout.fillWidth: true
                    model: [qsTr("Choose an RGB profile…")].concat(ld.rgbModes || [])
                    onActivated: index => { if (index > 0) lightDevice.setAllLights(currentText); currentIndex = 0 }
                }
                Label { text: qsTr("Brightness") }
                RowLayout {
                    Layout.fillWidth: true
                    Slider {
                        id: brightness
                        Layout.fillWidth: true
                        from: 0; to: 100
                        onPressedChanged: if (!pressed) lightDevice.setBrightness(Math.round(value))
                        Binding on value { when: !brightness.pressed; value: ld.brightness || 0 }
                    }
                    Label { text: Math.round(brightness.value) + " %"; Layout.preferredWidth: 45 }
                }
                RowLayout {
                    visible: !!ld.hasCluster || !!ld.hasOpenRgb
                    Layout.columnSpan: 4
                    spacing: 16
                    Switch {
                        visible: !!ld.hasCluster
                        enabled: !ld.openRgb
                        text: qsTr("RGB cluster")
                        checked: !!ld.cluster
                        onToggled: lightDevice.setCluster(checked)
                        ToolTip.visible: hovered
                        ToolTip.text: qsTr("One effect across all devices in the cluster.")
                    }
                    Switch {
                        visible: !!ld.hasOpenRgb
                        enabled: !ld.cluster
                        text: qsTr("OpenRGB")
                        checked: !!ld.openRgb
                        onToggled: lightDevice.setOpenRgb(checked)
                        ToolTip.visible: hovered
                        ToolTip.text: qsTr("Let OpenRGB set the light.")
                    }
                }
            }
        }
        Label {
            visible: page.lightTaken
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.7
            text: ld.openRgb ? qsTr("OpenRGB sets the light now. Turn it off to choose effects here.")
                             : qsTr("The RGB cluster sets the light now. Turn it off to choose effects here.")
        }

        // Zones, drawn where they are on the device
        Frame {
            visible: page.zones.length > 0
            enabled: !page.lightTaken
            Layout.fillWidth: true
            ColumnLayout {
                anchors.fill: parent
                spacing: 10
                RowLayout {
                    Label { text: qsTr("Zone colours"); font.bold: true; Layout.fillWidth: true }
                    Label { text: qsTr("All zones") }
                    ColorButton {
                        objectName: "allZones"
                        value: (page.zones[0] || {}).color || "black"
                        onPicked: c => lightDevice.setZone(0, page.hex(c))
                    }
                }
                Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.6
                    text: ld.rgbProfile === ld.zoneEffect ? qsTr("Click a zone to choose its colour.")
                          : qsTr("These colours show with the effect \"%1\"; choosing one switches to it.").arg(ld.zoneEffect || "")
                }
                Item {
                    id: map
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: Math.min(640, page.width - 100)
                    Layout.preferredHeight: 260
                    Repeater {
                        model: page.zones.length
                        delegate: ColorButton {
                            required property int index
                            readonly property var zone: page.zones[index] || {}
                            objectName: "zone" + (zone.id || 0)
                            x: (zone.x || 0) * map.width + 3
                            y: (zone.y || 0) * map.height + 3
                            width: (zone.width || 0) * map.width - 6
                            height: (zone.height || 0) * map.height - 6
                            value: zone.color || "black"
                            Accessible.name: zone.name || qsTr("Zone %1").arg(zone.id || 0)
                            onPicked: c => lightDevice.setZone(zone.id, page.hex(c))
                            Label {
                                anchors.centerIn: parent
                                z: 1            // above the colour
                                text: parent.zone.name || ""
                                color: 0.3 * parent.value.r + 0.59 * parent.value.g + 0.11 * parent.value.b > 0.5 ? "black" : "white"
                            }
                        }
                    }
                }
            }
        }

        // Fans, strips and towers with an effect each
        Label { visible: page.lights.length > 0; text: qsTr("Lighting"); font.pixelSize: 18 }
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
                    NameField { controller: lightDevice; row: light.row; Layout.maximumWidth: 360; Layout.preferredWidth: light.row.detail ? 360 : 220 }
                    Item { Layout.fillWidth: true }
                    Label { visible: !!light.row.hasLight; text: qsTr("Effect"); opacity: 0.6 }
                    ComboBox {
                        objectName: "light" + light.index
                        visible: !!light.row.hasLight
                        Layout.preferredWidth: 220
                        enabled: !page.lightTaken
                        model: ld.rgbModes || []
                        currentIndex: (ld.rgbModes || []).indexOf(light.row.rgbProfile)
                        onActivated: lightDevice.setLight(light.row.channelId, currentText)
                    }
                    Button {
                        objectName: "options" + light.index
                        visible: !!light.row.hasLight && !!light.row.hasColors
                        text: qsTr("More…")
                        onClicked: options.edit(light.row)
                    }
                }
            }
        }
        LedPorts { controller: lightDevice }

        // The device's own light
        Frame {
            visible: page.hardwareLights.length > 0
            Layout.fillWidth: true
            GridLayout {
                anchors.fill: parent
                columns: 3
                columnSpacing: 16
                Label { text: qsTr("Light without OpenLinkHub") }
                Choice {
                    objectName: "hardwareLight"
                    options: page.hardwareLights
                    current: ld.hardwareLight || 0
                    onChosen: value => lightDevice.setHardwareLight(value)
                }
                Button {
                    objectName: "hardwareOptions"
                    visible: !!ld.hardwareOptions
                    text: qsTr("More…")
                    onClicked: {
                        const now = page.hardwareLights.find(h => h.value === ld.hardwareLight)
                        if (now)
                            own.edit(now)
                    }
                }
                Label {
                    Layout.columnSpan: 3
                    text: qsTr("What the device shows by itself when OpenLinkHub has stopped.")
                    opacity: 0.6
                }
            }
        }

        EqualizerPanel {
            controller: lightDevice
            note: qsTr("OpenLinkHub only applies the equalizer while its audio module is on.")
        }

        // Screen
        Frame {
            visible: !!page.lcd.modes || (ld.screens || []).length > 0
            Layout.fillWidth: true
            GridLayout {
                anchors.fill: parent
                columns: 2
                columnSpacing: 16
                rowSpacing: 10
                Label { text: qsTr("Screen"); font.bold: true; Layout.columnSpan: 2 }
                Label { text: qsTr("Shows") }
                Choice {
                    objectName: "screen"
                    visible: !!page.lcd.modes
                    options: page.lcd.modes || []
                    current: page.lcd.mode || 0
                    onChosen: value => lightDevice.setLcd("mode", value)
                }
                ComboBox {
                    objectName: "nexusScreen"
                    visible: !page.lcd.modes
                    Layout.fillWidth: true
                    model: (ld.screens || []).map(s => qsTr(s.name))
                    currentIndex: (ld.screens || []).findIndex(s => s.value === ld.screen)
                    onActivated: index => lightDevice.setScreen(ld.screens[index].value)
                }
                Label { visible: !!page.lcd.modes; text: qsTr("Rotation") }
                Choice {
                    visible: !!page.lcd.modes
                    options: page.lcd.rotations || []
                    current: page.lcd.rotation || 0
                    onChosen: value => lightDevice.setLcd("rotation", value)
                }
                Label { visible: (page.lcd.levels || []).length > 0; text: qsTr("Brightness") }
                Choice {
                    visible: (page.lcd.levels || []).length > 0
                    options: page.lcd.levels || []
                    current: page.lcd.brightness || 0
                    onChosen: value => lightDevice.setLcd("brightness", value)
                }
                Label {
                    Layout.columnSpan: 2
                    text: page.lcd.modes ? qsTr("Choose or upload pictures in the browser.")
                                         : qsTr("Choose the temperature of a cooler in the browser.")
                    opacity: 0.6
                }
            }
        }
    }

    CoolerLightDialog { id: options; objectName: "options"; controller: lightDevice }
    HardwareLightDialog { id: own; objectName: "own"; speeds: ld.speeds || [] }
}
