// One widget of the store with its files, to read before installing it (taken out of WidgetStore.qml)
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: previewPane
    required property var browser       // the WidgetBrowser
    visible: browser.preview !== null
    readonly property var manifest: browser.preview ? browser.preview.manifest || {} : ({})
    RowLayout {
        Button { text: qsTr("Back"); icon.name: "go-previous"; onClicked: browser.preview = null }
        Label { text: previewPane.manifest.name || ""; font.bold: true; font.pixelSize: 18 }
    }
    Label {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        text: previewPane.manifest.description || ""
    }
    Label {
        Layout.fillWidth: true
        visible: browser.preview !== null && browser.preview.runsCode
        wrapMode: Text.WordWrap
        color: "#f67400"
        text: qsTr("This widget runs code on your computer as your user. Read the code below before you install it.")
    }
    Label {
        Layout.fillWidth: true
        visible: browser.preview !== null && (browser.preview.skipped || []).length > 0
        text: qsTr("Skipped files: %1").arg(browser.preview ? (browser.preview.skipped || []).join(", ") : "")
        opacity: 0.7
    }
    TabBar {
        id: files
        Layout.fillWidth: true
        Repeater {
            model: browser.preview ? browser.preview.files : []
            TabButton { text: modelData.name; width: implicitWidth }
        }
    }
    ScrollView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        TextArea {
            readOnly: true
            font.family: "monospace"
            wrapMode: TextEdit.NoWrap
            textFormat: TextEdit.PlainText
            readonly property var file: browser.preview ? browser.preview.files[files.currentIndex] || {} : ({})
            text: file.text === null || file.text === undefined
                  ? qsTr("(binary file, %1 bytes)").arg(file.size || 0) : file.text
        }
    }
    RowLayout {
        CheckBox {
            visible: browser.preview !== null && browser.preview.runsCode
            text: qsTr("I have read the code and trust this widget")
            checked: browser.confirmed
            onToggled: browser.confirmed = checked
        }
        Item { Layout.fillWidth: true }
        Button {
            text: qsTr("Install")
            icon.name: "download"
            highlighted: true
            enabled: browser.preview !== null && (!browser.preview.runsCode || browser.confirmed) && !browser.busy
            onClicked: {
                browser.busy = true
                customWidgets.storeInstall(browser.preview.kind, browser.preview.ref, browser.preview.commit || "",
                                           browser.confirmed)
            }
        }
    }
}
