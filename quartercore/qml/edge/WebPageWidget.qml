// Web page: any page (a Home Assistant or Grafana dashboard, a status page …) in the kiosk
// Author: wwoutt (2026-12-24), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// Logins are kept in a profile of its own (cookies of these pages only, under
// ~/.local/share/Quartercore), so a dashboard stays signed in after you log in on the screen.
// No new windows, no camera, microphone or location; links to other sites can be blocked.

import QtQuick
import QtQuick.Controls
import QtWebEngine

EdgeCard {
    id: card
    title: settings.headerText || ""

    function hostOf(u) {
        const m = String(u).match(/^https?:\/\/([^\/?#]+)/i)
        return m ? m[1].toLowerCase() : ""
    }

    WebEngineProfile {
        id: pageProfile
        storageName: "web-page-widget"
        offTheRecord: false
        persistentCookiesPolicy: WebEngineProfile.AllowPersistentCookies
    }

    WebEngineView {
        id: view
        visible: !!info.available && customWidgets.webViews
        anchors.fill: parent
        anchors.margins: -8
        profile: pageProfile
        url: visible ? info.url : "about:blank"
        zoomFactor: info.zoom || 1
        settings.javascriptCanOpenWindows: false
        settings.javascriptCanAccessClipboard: false
        settings.pluginsEnabled: false
        settings.focusOnNavigationEnabled: false
        onNavigationRequested: request => {
            if (request.isMainFrame && info.stayOnSite && card.hostOf(request.url) !== info.host)
                request.reject()
        }
        onNewWindowRequested: request => {}
        onContextMenuRequested: request => request.accepted = true
        onFeaturePermissionRequested: (origin, feature) => grantFeaturePermission(origin, feature, false)
        Timer {
            interval: Math.max(1, info.reloadMinutes || 0) * 60000
            running: view.visible && (info.reloadMinutes || 0) > 0
            repeat: true
            onTriggered: view.reload()
        }
    }
    MouseArea {
        // Looking only: taps don't reach the page
        anchors.fill: view
        visible: view.visible && !info.touch
        acceptedButtons: Qt.AllButtons
        onWheel: wheel => wheel.accepted = true
    }

    Label {
        visible: !view.visible
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: !customWidgets.webViews ? qsTr("The web page widget needs QtWebEngine")
            : qsTr("Fill in the address of a page (http or https) in the settings of the widget")
        color: card.subTextColor
        font.pixelSize: card.unit
    }
}
