// Stand-in for WebEngineView when QtWebEngine is not installed: shows nothing
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick

Item {
    component Settings: QtObject {
        property bool localStorageEnabled
        property bool javascriptCanOpenWindows
        property bool javascriptCanAccessClipboard
        property bool pluginsEnabled
        property bool localContentCanAccessRemoteUrls
        property bool localContentCanAccessFileUrls
        property bool focusOnNavigationEnabled
    }
    property var profile
    property color backgroundColor
    property url url
    property real zoomFactor: 1
    readonly property Settings settings: Settings {}
    signal navigationRequested(var request)
    signal newWindowRequested(var request)
    signal contextMenuRequested(var request)
    signal featurePermissionRequested(var securityOrigin, int feature)
    function reload() {}
}
