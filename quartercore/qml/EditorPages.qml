// The pages of the kiosk layout: choose, add, name, remove and when they show by themselves
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: root
    spacing: 6
    readonly property var current: edgeEditor.pages[edgeEditor.page] || ({})
    readonly property bool several: edgeEditor.pages.length > 1

    RowLayout {
        Layout.fillWidth: true
        Repeater {
            model: root.several ? edgeEditor.pages : []
            Button {
                required property var modelData
                required property int index
                text: modelData.name || qsTr("Page %1").arg(index + 1)
                checked: edgeEditor.page === index
                highlighted: checked
                onClicked: edgeEditor.showPage(index)
            }
        }
        Button {
            text: qsTr("Add a page")
            icon.name: "list-add"
            flat: true
            onClicked: edgeEditor.addPage()
        }
        Item { Layout.fillWidth: true }
    }

    RowLayout {
        visible: root.several
        Layout.fillWidth: true
        spacing: 8
        Label { text: qsTr("Name") }
        TextField {
            Layout.preferredWidth: 160
            maximumLength: 40
            text: root.current.name || ""
            onTextEdited: edgeEditor.setPageField(edgeEditor.page, "name", text)
        }
        Label { text: qsTr("Show by itself") }
        ComboBox {
            id: when
            Layout.preferredWidth: 220
            textRole: "text"
            valueRole: "value"
            model: [{value: "", text: qsTr("Never, I swipe")}, {value: "game", text: qsTr("While a Steam game runs")},
                    {value: "time", text: qsTr("At a fixed time")}]
            currentIndex: Math.max(0, ["", "game", "time"].indexOf(root.current.when || ""))
            onActivated: edgeEditor.setPageField(edgeEditor.page, "when", currentValue)
        }
        TimeField {
            visible: root.current.when === "time"
            value: root.current.from || ""
            onPicked: value => edgeEditor.setPageField(edgeEditor.page, "from", value)
        }
        Label { visible: root.current.when === "time"; text: "–" }
        TimeField {
            visible: root.current.when === "time"
            value: root.current.to || ""
            onPicked: value => edgeEditor.setPageField(edgeEditor.page, "to", value)
        }
        Item { Layout.fillWidth: true }
        Button {
            text: qsTr("Remove this page")
            icon.name: "edit-delete"
            onClicked: edgeEditor.removePage(edgeEditor.page)
        }
    }
}
