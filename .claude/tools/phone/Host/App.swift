// The empty app phone.py's turning test needs as its host: an iOS UI test runs beside one.
import SwiftUI

@main struct HostApp: App { var body: some Scene { WindowGroup { Text("host") } } }
