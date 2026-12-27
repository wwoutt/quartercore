// Stand-in for WebEngineProfile when QtWebEngine is not installed
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick

QtObject {
    enum HttpCacheType { MemoryHttpCache, DiskHttpCache, NoCache }
    enum PersistentCookiesPolicy { NoPersistentCookies, AllowPersistentCookies, ForcePersistentCookies }
    property bool offTheRecord: true
    property string storageName
    property int httpCacheType
    property int persistentCookiesPolicy
}
