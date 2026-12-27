// The one update button: store widgets and Quartercore itself; hidden when all is up to date
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

Button {
    visible: appUpdates.count > 0 || appUpdates.busy
    enabled: !appUpdates.busy && !appUpdates.checking
    highlighted: true
    icon.name: "update-none"
    text: appUpdates.busy ? qsTr("Updating…")
        : appUpdates.app.version && !appUpdates.canInstall && appUpdates.widgets.length === 0
          ? qsTr("Quartercore %1 is out").arg(appUpdates.app.version)
        : appUpdates.app.version ? qsTr("Update to %1").arg(appUpdates.app.version)
        : appUpdates.widgets.length === 1 ? qsTr("Update 1 widget")
        : qsTr("Update %1 widgets").arg(appUpdates.widgets.length)
    ToolTip.visible: hovered && ToolTip.text !== ""
    ToolTip.text: appUpdates.widgets.map(w => w.name)
                  .concat(appUpdates.app.version ? [qsTr("Quartercore %1, with all built-in widgets").arg(appUpdates.app.version)] : [])
                  .join("\n")
    onClicked: appUpdates.updateAll()
}
