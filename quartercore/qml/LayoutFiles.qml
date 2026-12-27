// Backups, export and import of the kiosk layout
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

Button {
    id: button
    text: qsTr("Backup and share")
    icon.name: "document-export"
    onClicked: menu.popup()

    property bool share: false
    function exportTo(sharing) {
        share = sharing
        exportDialog.open()
    }

    Menu {
        id: menu
        MenuItem { text: qsTr("Restore an earlier layout…"); onTriggered: restore.open() }
        MenuSeparator {}
        MenuItem { text: qsTr("Export a backup (with everything)…"); onTriggered: button.exportTo(false) }
        MenuItem { text: qsTr("Export to share (only looks)…"); onTriggered: button.exportTo(true) }
        MenuItem { text: qsTr("Import a file…"); onTriggered: importDialog.open() }
    }

    FileDialog {
        id: exportDialog
        title: button.share ? qsTr("Export to share: without texts, addresses, devices and passwords")
                            : qsTr("Export a backup: also holds the passwords and keys of your widgets")
        fileMode: FileDialog.SaveFile
        defaultSuffix: "json"
        nameFilters: [qsTr("Layouts (*.json)")]
        onAccepted: edgeEditor.exportLayout(selectedFile, button.share)
    }
    FileDialog {
        id: importDialog
        title: qsTr("Import a layout")
        fileMode: FileDialog.OpenFile
        nameFilters: [qsTr("Layouts (*.json)")]
        onAccepted: {
            const kind = edgeEditor.readImport(selectedFile)
            if (kind === "looks") edgeEditor.finishImport(true)
            else if (kind === "personal") whose.open()
            else backend.notify(qsTr("This file has no layout"), false)
        }
    }

    Dialog {
        id: whose
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: 460
        modal: true
        title: qsTr("Did you make this file yourself?")
        contentItem: Label {
            wrapMode: Text.WordWrap
            text: qsTr("It holds more than looks: texts, web addresses or commands that a button can run. Only take those over from a file you made yourself.")
        }
        footer: DialogButtonBox {
            Button { text: qsTr("Only the looks"); highlighted: true; onClicked: { edgeEditor.finishImport(false); whose.close() } }
            Button { text: qsTr("It is mine, take everything"); onClicked: { edgeEditor.finishImport(true); whose.close() } }
            Button { text: qsTr("Cancel"); onClicked: whose.close() }
        }
    }

    Dialog {
        id: restore
        property var found: []
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: 420
        height: 380
        modal: true
        title: qsTr("Restore an earlier layout")
        onAboutToShow: found = edgeEditor.backups()
        contentItem: ColumnLayout {
            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                opacity: 0.7
                text: restore.found.length > 0 ? qsTr("Quartercore keeps the last 10 layouts you saved. The kiosk only changes after Save.")
                                               : qsTr("There is no backup yet. Quartercore makes one every time you save a changed layout.")
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: restore.found
                ScrollBar.vertical: ScrollBar {}
                delegate: ItemDelegate {
                    required property var modelData
                    width: ListView.view.width
                    text: modelData.time + "  ·  " + qsTr("%1 widgets").arg(modelData.widgets)
                    onClicked: { edgeEditor.restoreBackup(modelData.file); restore.close() }
                }
            }
        }
        standardButtons: Dialog.Close
    }
}
