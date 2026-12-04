// swift-tools-version: 6.2
// A command-line front for AnyDecisionModel's MLX backend, driven by mail/run_decide.py --arm A.

import PackageDescription

let package = Package(
    name: "decide-adm",
    platforms: [.macOS(.v26)],
    dependencies: [
        .package(url: "https://github.com/mattt/AnyDecisionModel", exact: "0.7.0", traits: ["MLX"]),
        // the version AnyDecisionModel 0.7.0 resolves to; only for MLX.Memory (cache limit, peak)
        .package(url: "https://github.com/ml-explore/mlx-swift", exact: "0.32.3"),
    ],
    targets: [
        .executableTarget(
            name: "decide-adm",
            dependencies: [
                .product(name: "AnyDecisionModel", package: "AnyDecisionModel"),
                .product(name: "MLX", package: "mlx-swift"),
            ]
        )
    ]
)
