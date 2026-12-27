// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "FormalParserWitnessHost",
    products: [.executable(name: "FormalParserWitness", targets: ["FormalParserWitness"])],
    dependencies: [.package(name: "PinnedZIPFoundation", path: "../ZIPFoundation")],
    targets: [
        .executableTarget(name: "FormalParserWitness", dependencies: [
            .product(name: "ZIPFoundation", package: "PinnedZIPFoundation")
        ])
    ],
    swiftLanguageVersions: [.v5]
)
