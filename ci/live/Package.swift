// swift-tools-version: 6.0
import PackageDescription
let package = Package(name: "LiveCheck", platforms: [.macOS(.v14), .iOS(.v18)],
    dependencies: [
        .package(url: "https://github.com/onethreeeseven/supertonic.swift.git", revision: "e26051d312031b0c1238f6114ab4ce899c31a148"),
        .package(url: "https://github.com/weichsel/ZIPFoundation.git", exact: "0.9.19")
    ], targets: [
        .executableTarget(name: "LiveCheck", dependencies: [
            .product(name: "Supertonic", package: "supertonic.swift"),
            .product(name: "ZIPFoundation", package: "ZIPFoundation")
        ])
    ])
