// All widgets in one window: the built-in ones, own ones and those of the widget store
// Author: wwoutt (2026-11-11), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// Groups on the left (widgetcatalog.py), a card per widget. The store has two parts,
// like the one of the fork wwoutt/OpenLinkHub:
// - Reviewed: the catalog wwoutt/quartercore-widgets, files checked by SHA-256;
//   its widgets are between the others, marked "not installed"
// - Community: GitHub repositories with the topic quartercore-widget, not
//   reviewed, installed at the commit that was previewed
// A widget that runs code shows its code first and needs a confirmation.
// Nothing updates by itself.
// Modified by wwoutt, 2026-12-27: opens on a widget whose update must be read first;
// the menu to add a widget (AddWidget.qml) and the store (WidgetStore.qml) became one window

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Dialog {
    id: store
    objectName: "widgetBrowser"
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(parent.width - 48, 1240)
    height: Math.min(parent.height - 48, 860)
    modal: true
    title: qsTr("Widgets")
    standardButtons: Dialog.Close

    property string group: "all"            // "all", a category, "own" or "community"
    property var catalog: []                // the reviewed widgets of the store
    property var community: []
    property bool busy: false
    property string error: ""
    property string catalogError: ""
    property var preview: null              // a widget being looked at, with its files
    property bool confirmed: false
    property bool reviewing: false

    readonly property var groups: [{ value: "all", name: qsTr("All widgets") }].concat(edgeEditor.categories, [
        { value: "own", name: qsTr("Own and from the store") },
        { value: "community", name: qsTr("Community (not reviewed)") }])

    // Built-in and own widgets, then what the store has more
    readonly property var everything: {
        const here = edgeEditor.available.map(w => {
            const entry = w.custom ? catalog.find(c => c.id === w.custom && c.installed) : undefined
            return Object.assign({}, w, entry ? { update: entry.update, ref: entry.ref, kind: "catalog" } : {})
        })
        const own = here.map(w => w.custom)
        const more = catalog.filter(c => own.indexOf(c.id) < 0)
                            .map(c => Object.assign({}, c, { category: "own", kind: "catalog", missing: true }))
        return here.concat(more).sort((a, b) => a.name.localeCompare(b.name))
    }
    readonly property var shown: {
        if (group === "community")
            return community.map(c => Object.assign({}, c, { kind: "community", missing: !c.installed }))
        const words = query.text.trim().toLowerCase()
        return everything.filter(w => (group === "all" || w.category === group)
            && (w.name + " " + (w.description || "")).toLowerCase().indexOf(words) >= 0)
    }

    function load() {
        error = ""
        if (group === "community") busy = true
        customWidgets.storeList(group === "community" ? "community" : "catalog", group === "community" ? query.text : "")
    }
    function show(name) {
        group = name
        error = ""
        busy = false
        if (name === "community") load()
    }
    function review(kind, ref) {
        reviewing = true
        group = kind === "community" ? "community" : "own"
        open()
        look(kind, ref)
    }
    function look(kind, ref) {
        busy = true
        error = ""
        customWidgets.storePreview(kind, ref)
    }
    function add(widget) {
        close()
        if (widget.custom) edgeEditor.addCustom(widget.custom)
        else edgeEditor.add(widget.id)
    }
    function canAdd(widget) { return !widget.missing && group !== "community" && !(widget.custom && widget.count > 0) }

    onAboutToShow: {
        preview = null
        query.text = ""
        if (!reviewing) {
            group = "all"
            busy = false
        }
        customWidgets.storeList("catalog", "")
    }
    onOpened: if (!reviewing) query.forceActiveFocus()
    onClosed: reviewing = false
    Connections {
        target: appUpdates
        // After "Update" in the list
        function onChanged() { if (store.opened && store.preview === null && !store.reviewing && !appUpdates.busy) store.load() }
    }

    Connections {
        target: customWidgets
        function onStoreListed(kind, widgets, error) {
            if (kind === "catalog") {
                store.catalog = widgets
                store.catalogError = error
                return
            }
            store.community = widgets
            if (store.group !== "community") return
            store.busy = false
            store.error = error
        }
        function onStorePreviewed(preview, error) {
            store.busy = false
            store.error = error
            store.confirmed = false
            store.preview = error ? null : preview
        }
        function onStoreDone(what, id, error) {
            store.busy = false
            if (error) {
                store.error = error
                return
            }
            backend.notify((what === "install" ? qsTr("\"%1\" installed") : qsTr("\"%1\" removed")).arg(id), true)
            store.preview = null
            customWidgets.storeList("catalog", "")
            if (what === "install") store.show("own")       // ready to add
            else if (store.group === "community") store.load()
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        Label {
            visible: store.error !== ""
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: "#da4453"
            text: store.error
        }

        RowLayout {
            visible: store.preview === null
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            ListView {
                objectName: "widgetGroups"
                Layout.preferredWidth: 250
                Layout.fillHeight: true
                clip: true
                model: store.groups
                ScrollBar.vertical: ScrollBar {}
                delegate: ItemDelegate {
                    required property var modelData
                    width: ListView.view.width
                    text: modelData.name
                    highlighted: store.group === modelData.value
                    onClicked: store.show(modelData.value)
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10
                RowLayout {
                    Layout.fillWidth: true
                    TextField {
                        id: query
                        objectName: "widgetSearch"
                        Layout.fillWidth: true
                        placeholderText: qsTr("Search a widget")
                        // Searching looks in every group; the community only on Enter, it is a request to GitHub
                        onTextEdited: if (store.group !== "community") store.group = "all"
                        onAccepted: {
                            if (store.group === "community") store.load()
                            else if (text.trim() !== "" && store.shown.length > 0 && store.canAdd(store.shown[0]))
                                store.add(store.shown[0])
                        }
                    }
                    Button {
                        visible: store.group === "community"
                        text: qsTr("Search")
                        icon.name: "search"
                        onClicked: store.load()
                    }
                }
                Label {
                    visible: store.group === "community"
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    color: "#f67400"
                    text: qsTr("Community widgets are not reviewed. Only install widgets you trust, and read their code first.")
                }
                Label {
                    visible: store.catalogError !== "" && (store.group === "all" || store.group === "own")
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    color: "#f67400"
                    text: qsTr("The widget store can't be reached: %1").arg(store.catalogError)
                }
                BusyIndicator { visible: store.busy; running: store.busy; Layout.alignment: Qt.AlignHCenter }

                GridView {
                    id: grid
                    objectName: "widgetCards"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    visible: !store.busy
                    clip: true
                    cellWidth: Math.floor((width - 14) / Math.max(1, Math.floor((width - 14) / 290)))
                    cellHeight: 156
                    model: store.shown
                    ScrollBar.vertical: ScrollBar {}
                    Label {
                        anchors.centerIn: parent
                        visible: grid.count === 0 && store.error === ""
                        text: qsTr("No widgets found")
                        opacity: 0.6
                    }
                    delegate: Item {
                        required property var modelData
                        width: grid.cellWidth
                        height: grid.cellHeight
                        WidgetCard {
                            anchors { fill: parent; rightMargin: 8; bottomMargin: 8 }
                            widget: parent.modelData
                            browser: store
                        }
                    }
                }
                Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.6
                    font.pixelSize: 12
                    text: qsTr("The kiosk shows it after Save. You can add a widget again, for example the weather in a second city.")
                }
            }
        }

        WidgetPreview {
            browser: store
            Layout.fillWidth: true
            Layout.fillHeight: true
        }
    }
}
