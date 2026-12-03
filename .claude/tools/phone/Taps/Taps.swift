// phone.py's one turn of a simulated phone: AXe taps it, but turns no iPhone 13, so this UI test does.
import XCTest

final class Taps: XCTestCase {
  // Turns the phone as PHONE_TURN says: upright, left or right.
  func testTurn() throws {
    let ways: [String: UIDeviceOrientation] = ["upright": .portrait, "left": .landscapeLeft, "right": .landscapeRight]
    let asked = ProcessInfo.processInfo.environment["PHONE_TURN"] ?? ""
    let way = try XCTUnwrap(ways[asked], "PHONE_TURN takes upright, left or right, not '\(asked)'")
    XCUIDevice.shared.orientation = way
  }
}
