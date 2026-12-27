// Device profiles: switch, save as, delete (taken out of HeadsetPage.qml)
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: page
    property var controller
    readonly property var device: backend.active
    // OpenLinkHub keeps the default and the active profile
    readonly property var deletable: (device.userProfiles || []).filter(p => p !== "default" && p !== device.userProfile)
    spacing: 10

    Label { text: qsTr("Profile") }
    ComboBox {
        model: page.device.userProfiles || []
        currentIndex: (page.device.userProfiles || []).indexOf(page.device.userProfile)
        onActivated: page.controller.setUserProfile(currentText)
    }
    Button { text: qsTr("Save as…"); onClicked: saveProfile.open() }
    ToolButton {
        icon.name: "edit-delete"
        enabled: page.deletable.length > 0
        ToolTip.visible: hovered
        ToolTip.text: qsTr("Delete a profile")
        onClicked: deleteProfile.open()
    }

    Dialog {
        id: saveProfile
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true
        title: qsTr("Save profile as")
        standardButtons: Dialog.Ok | Dialog.Cancel
        onOpened: { profileName.text = ""; profileName.forceActiveFocus() }
        onAccepted: page.controller.saveUserProfile(profileName.text)
        TextField {
            id: profileName
            width: 260
            placeholderText: qsTr("At least 3 letters or digits")
            validator: RegularExpressionValidator { regularExpression: /[a-zA-Z0-9]*/ }
            onAccepted: saveProfile.accept()
        }
    }

    Dialog {
        id: deleteProfile
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true
        title: qsTr("Delete a profile")
        standardButtons: Dialog.Ok | Dialog.Cancel
        onAccepted: page.controller.deleteUserProfile(deleteChoice.currentText)
        ColumnLayout {
            ComboBox { id: deleteChoice; Layout.fillWidth: true; model: page.deletable }
            Label { text: qsTr("The default and the active profile can't be deleted.") }
        }
    }
}
