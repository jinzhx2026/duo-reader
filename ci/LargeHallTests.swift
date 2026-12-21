import UIKit
import XCTest

@MainActor
final class LargeHallTests: XCTestCase {
    func testLargeHall() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        let app = XCUIApplication()
        for phase in ["cold", "warm"] {
            func capture(_ stage: String) throws {
                let start = Date().timeIntervalSince1970
                let image = try XCTUnwrap(XCUIScreen.main.screenshot().image.cgImage)
                let end = Date().timeIntervalSince1970
                let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
                let bitmap = try XCTUnwrap(CGContext(data: nil, width: image.width, height: image.height,
                    bitsPerComponent: 8, bytesPerRow: image.width * 4, space: space,
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
                bitmap.draw(image, in: CGRect(x: 0, y: 0, width: CGFloat(image.width), height: CGFloat(image.height)))
                let bytes = try XCTUnwrap(bitmap.data).assumingMemoryBound(to: UInt8.self)
                var grid = [UInt8]()
                for y in 2..<18 {
                    for x in 2..<18 {
                        let offset = (y * image.height / 20 * image.width + x * image.width / 20) * 4
                        for j in 0..<3 { grid.append(bytes[offset + j]) }
                    }
                }
                print("F03GRID", phase, stage, start, end, image.width, image.height, Data(grid).base64EncodedString())
            }
            app.launchArguments = ["-scaleHall", "-shelfAudit"] + (phase == "warm" ? ["-warmHall"] : [])
            app.launch()
            let door = app.buttons["enter-library"]
            XCTAssertTrue(door.waitForExistence(timeout: 60))
            XCTAssertTrue(door.wait(for: \.isHittable, toEqual: true, timeout: 30))
            try capture("door")
            door.tap()
            XCTAssertTrue(door.waitForNonExistence(timeout: 95))
            let store = app.buttons["library-store"]
            XCTAssertTrue(store.waitForExistence(timeout: 60))
            XCTAssertTrue(store.wait(for: \.isHittable, toEqual: true, timeout: 30))
            try capture("hall")
            store.tap()
            XCTAssertTrue(app.buttons["collection-back"].waitForExistence(timeout: 60))
            print("F03STORE", phase, Date().timeIntervalSince1970)
            app.terminate()
        }
    }
}
