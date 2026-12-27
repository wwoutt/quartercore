// Ten-band equalizer with unsaved edits (taken out of HeadsetPage.qml)
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Frame {
    id: panel
    property var controller
    property string note: ""
    readonly property var bands: backend.active.equalizer || []
    // Unsaved edits: band id -> value
    property var eq: ({})
    readonly property string serial: backend.active.serial || ""
    onSerialChanged: eq = ({})

    visible: bands.length > 0
    Layout.fillWidth: true
    ColumnLayout {
        anchors.fill: parent
        spacing: 10
        RowLayout {
            Label { text: qsTr("Equalizer"); font.bold: true; Layout.fillWidth: true }
            Button {
                text: qsTr("Flat")
                ToolTip.visible: hovered
                ToolTip.text: qsTr("All bands to 0 dB")
                onClicked: {
                    const flat = {}
                    panel.bands.forEach(b => flat[String(b.id)] = 0)
                    panel.eq = flat
                }
            }
            Button {
                text: qsTr("Undo")
                enabled: Object.keys(panel.eq).length > 0
                onClicked: panel.eq = ({})
            }
            Button {
                objectName: "saveEqualizer"
                text: qsTr("Save")
                icon.name: "document-save"
                enabled: Object.keys(panel.eq).length > 0
                highlighted: enabled
                onClicked: { panel.controller.setEqualizer(panel.eq); panel.eq = ({}) }
            }
        }
        Label {
            visible: panel.note !== ""
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.6
            text: panel.note
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 0
            ColumnLayout {
                Layout.preferredWidth: 50
                Label { text: "+12 dB"; opacity: 0.6 }
                Item { Layout.fillHeight: true }
                Label { text: "0"; opacity: 0.6 }
                Item { Layout.fillHeight: true }
                Label { text: "-12 dB"; opacity: 0.6 }
                Layout.preferredHeight: 170
                Layout.topMargin: 20
            }
            Repeater {
                model: panel.bands.length      // not the data: that would end a drag at every reload
                delegate: ColumnLayout {
                    required property int index
                    readonly property var band: panel.bands[index] || {}
                    Layout.fillWidth: true
                    Layout.minimumWidth: 56
                    spacing: 2
                    readonly property int current: panel.eq[String(band.id)] !== undefined
                                                   ? panel.eq[String(band.id)] : band.value || 0
                    Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: (current > 0 ? "+" : "") + current
                        font.bold: panel.eq[String(band.id)] !== undefined
                    }
                    Slider {
                        objectName: "band" + parent.band.id
                        Layout.alignment: Qt.AlignHCenter
                        Layout.preferredHeight: 170
                        orientation: Qt.Vertical
                        // No stepSize: the KDE style would draw tick marks; values are rounded
                        from: -12; to: 12
                        value: current
                        onMoved: panel.eq = Object.assign({}, panel.eq, { [String(band.id)]: Math.round(value) })
                    }
                    Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: band.name || ""
                        opacity: 0.7
                    }
                }
            }
        }
    }
}
