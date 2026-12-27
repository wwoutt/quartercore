// One widget in the window with all widgets: what it does, and a button to add or install it
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Frame {
    id: card
    required property var widget
    required property var browser       // the WidgetBrowser
    readonly property bool fromStore: !!widget.kind
    padding: 10

    ColumnLayout {
        anchors.fill: parent
        spacing: 4
        RowLayout {
            Layout.fillWidth: true
            Label {
                id: name
                Layout.fillWidth: true
                text: card.widget.name || card.widget.id
                textFormat: Text.PlainText
                font.bold: true
                elide: Text.ElideRight
            }
            Label { visible: card.widget.runsCode === true; text: qsTr("runs code"); color: "#f67400"; font.pixelSize: 12 }
            Label { visible: !!card.widget.conflict; text: qsTr("name in use"); color: "#da4453"; font.pixelSize: 12 }
        }
        Label {
            Layout.fillWidth: true
            Layout.fillHeight: true
            text: card.widget.description || ""
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            elide: Text.ElideRight
            opacity: 0.8
            font.pixelSize: 13
            HoverHandler { id: hover }
            ToolTip.visible: hover.hovered && truncated
            ToolTip.text: text
        }
        Label {
            Layout.fillWidth: true
            visible: text !== ""
            elide: Text.ElideRight
            font.pixelSize: 12
            opacity: 0.8
            color: card.widget.update ? "#3daee9" : card.widget.count > 0 || card.widget.installed || card.widget.removable ? "#27ae60" : name.color
            text: card.widget.update ? qsTr("update available")
                : card.widget.custom && card.widget.count > 0 ? qsTr("in the layout")
                : card.widget.count > 0 ? qsTr("%1 in the layout").arg(card.widget.count)
                : card.widget.missing ? [qsTr("not installed"), card.widget.author || "",
                                         card.widget.stars !== undefined ? "★ " + card.widget.stars : ""].filter(t => t !== "").join(" · ")
                : card.widget.installed || card.widget.removable ? qsTr("installed")
                : card.widget.custom ? qsTr("own widget") : ""
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            Item { Layout.fillWidth: true }
            ToolButton {
                visible: card.fromStore && !card.widget.missing
                icon.name: "view-visible"
                ToolTip.visible: hovered
                ToolTip.text: qsTr("View")
                onClicked: card.browser.look(card.widget.kind, card.widget.ref)
            }
            ToolButton {
                visible: !!card.widget.removable || card.fromStore && !card.widget.missing
                icon.name: "edit-delete"
                ToolTip.visible: hovered
                ToolTip.text: qsTr("Remove")
                onClicked: { card.browser.busy = true; customWidgets.storeUninstall(card.widget.custom || card.widget.id) }
            }
            Button {
                visible: card.fromStore && (!!card.widget.missing || !!card.widget.update)
                enabled: !card.widget.conflict
                text: card.widget.update ? qsTr("Update") : qsTr("View and install")
                onClicked: {
                    const id = card.widget.custom || card.widget.id
                    if (card.widget.update && appUpdates.widgets.some(w => w.id === id)) appUpdates.updateWidget(id)
                    else card.browser.look(card.widget.kind, card.widget.ref)
                }
            }
            Button {
                visible: card.browser.canAdd(card.widget)
                text: qsTr("Add")
                icon.name: "list-add"
                onClicked: card.browser.add(card.widget)
            }
        }
    }
}
