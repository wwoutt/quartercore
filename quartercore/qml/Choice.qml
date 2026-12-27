// Combo box for a list of { value, name }
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ComboBox {
    property var options: []
    property int current: 0
    signal chosen(int value)
    Layout.fillWidth: true
    model: options.map(o => qsTr(o.name))
    currentIndex: options.findIndex(o => o.value === current)
    onActivated: index => chosen(options[index].value)
}
