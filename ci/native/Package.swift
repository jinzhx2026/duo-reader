// swift-tools-version: 6.2
import PackageDescription
let package = Package(name: "NativeProbe", platforms: [.macOS(.v14), .iOS(.v18)],
    dependencies: [
        .package(url: "https://github.com/FluidInference/FluidAudio.git",
                 revision: "7c22cc6131a618302283e6c13f92e7d66e432ddc", traits: ["TTS"]),
        .package(url: "https://github.com/weichsel/ZIPFoundation.git", exact: "0.9.20")
    ],
    targets: [.executableTarget(name: "NativeProbe", dependencies: [
        .product(name: "FluidAudio", package: "FluidAudio"),
        .product(name: "ZIPFoundation", package: "ZIPFoundation")
    ])])
