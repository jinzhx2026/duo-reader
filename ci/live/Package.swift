// swift-tools-version: 6.0
import PackageDescription
let package = Package(name: "LiveCheck", platforms: [.macOS(.v14), .iOS(.v18)],
    dependencies: [
        .package(path: "supertonic.swift"),
        .package(url: "https://github.com/weichsel/ZIPFoundation.git", exact: "0.9.20")
    ], targets: [
        .executableTarget(name: "LiveCheck", dependencies: [
            .product(name: "Supertonic", package: "supertonic.swift"),
            .product(name: "ZIPFoundation", package: "ZIPFoundation")
        ])
    ])
