// swift-tools-version: 6.0
import PackageDescription
let package = Package(name: "Extract", dependencies: [
    .package(url: "https://github.com/weichsel/ZIPFoundation.git", exact: "0.9.20")
], targets: [.executableTarget(name: "Extract", dependencies: ["ZIPFoundation"])])
