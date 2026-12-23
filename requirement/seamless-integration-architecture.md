# Seamless integration architecture

[Overview](README.md) · [Go core](go-core-build-architecture.md) · [Build plan](build-plan.md) · [Rendering tests](requirements.md)

**Proposed acceptance contract.** A Warp or Ghostty contributor should be able to add a pinned dependency, pass a visible text run and its source columns to the engine, and use the returned spans in the existing renderer. A fresh checkout of that host should then build with its usual tools. The examples below describe future packages. No release or supported target is implied.

## What the host writes

### Warp with Cargo

Illustrative dependency in `Cargo.toml`, using a placeholder version.

```toml
[dependencies]
khmer-engine = "1.0"
```

```rust
use khmer_engine::Engine;

// Keep one instance per rendering worker.
let mut engine = Engine::new();

// In the run builder, before selecting a font or splitting the run.
let clusters = engine.layout(text, &cell_offsets)?;
```

The safe Rust wrapper owns the scratch buffer, validates input lengths, translates status codes into errors and returns a slice borrowed from the engine. The package supplies native link settings. Warp should never need an unsafe block for layout.

### Ghostty with Zig

Acquire a pinned package once with `zig fetch --save <khmer-engine-package-url>`. Record the dependency and content hash in `build.zig.zon`. The package should expose a module that carries its native link settings. Register it with the target module in `build.zig`. The following sketch assumes the dependency key is `khmer` and `app` is the consuming build artifact.

```zig
const dep = b.dependency("khmer", .{ .target = target, .optimize = optimize });
app.root_module.addImport("khmer", dep.module("khmer"));
```

```zig
const khmer = @import("khmer");

var engine = khmer.Engine.init(allocator);
defer engine.deinit();

const clusters = try engine.layout(text, cell_offsets);
```

The Zig wrapper uses the supplied allocator and handles the C import, buffer growth and error conversion. Validate the build example against Ghostty's pinned Zig version before publishing it.

### Shared renderer responsibilities

1. Construct one engine per worker and reuse it. Pass contiguous, visible UTF-8 after redaction, with one row-relative column per scalar and an exclusive end. Use the [worked mapping](architecture.md#worked-mapping) to check index conversions. Skip ASCII runs before crossing the native boundary.
2. Keep groups together when building compatible shaping runs. Feed the original Unicode to the host's font shaper. Respect hard row, style and privacy boundaries. Use the grid's positions for following text, selection and cursor movement. An import alone cannot restore characters already dropped by the host.
3. Consume the borrowed spans before the next layout call or engine destruction. Copy any spans retained in a cache. Wrappers manage native buffers and retries. Hosts never free Go memory or initialize its runtime.
4. Catch layout errors at the renderer boundary and use the existing rendering path for that fragment. The examples propagate errors only to that boundary. Preserve the existing font fallback when no suitable face is available.

No shell configuration, PTY, helper process, custom font installer or Khmer-specific runtime settings are required. The host still needs a Khmer-capable font to display the script. Keep script rules and legacy font conversion out of both renderer adapters.

## Package layout

```text
engine/ + ffi/go/ + include/khmer.h
                  ↓
       verified archive per target
         ├── bindings/rust/ → Cargo → Warp
         ├── bindings/zig/  → Zig   → Ghostty
         └── bindings/c/    → CMake → other native hosts
```

| Proposed location | Responsibility |
| --- | --- |
| `bindings/rust/{Cargo.toml,build.rs,src/lib.rs}` | Select the target dependency, supply link metadata and expose the safe API. |
| `bindings/zig/{build.zig,build.zig.zon,src/root.zig}` | Export a module with the matching archive, system libraries and allocator-aware API. |
| `bindings/c/CMakeLists.txt` | Export a `Khmer::Engine` target with public headers and transitive link requirements. |
| `examples/{rust,zig,c}/` | Standalone consumers using only published package interfaces. No repository-relative include or library paths. |
| `packaging/targets/` | Record OS, architecture, ABI, libc or deployment minimum, toolchain, required system libraries and test status. |
| `packaging/scripts/` | Build from pinned sources, verify artifacts and assemble packages. |
| `.github/workflows/build-native.yml` | Build the target matrix and check the public header against each archive. |
| `.github/workflows/test-consumers.yml` | Exercise isolated package consumers and pinned host builds. |
| `.github/workflows/release-sdk.yml` | Publish only tested artifacts with version, checksums, provenance, licenses and support matrix. |

## Distribution and compatibility

**Binary consumers.** Start by testing macOS arm64 and Linux x86_64 with glibc. Advertise support only for combinations that pass on their target platform. Select by compilation target, including ABI, even when the build machine differs. Bundle the matching archive or resolve a pinned target package during dependency acquisition. Verify checksums against the release manifest. A build script must never fetch a binary during compilation. No manual Go installation, archive compilation, search paths, linker flags or environment variables should be necessary on supported targets.

**Source consumers.** Provide an explicit source option for maintainers who cannot redistribute binaries. Pin the Go and C toolchains, inputs and target flags. Document how to prefetch or vendor dependencies, build the [native archive](go-core-build-architecture.md#native-interface-and-build) offline and run the same consumer suite. Compare two clean builds and document any differing metadata before claiming reproducibility. This path requires the declared toolchains. Never silently require Go when a prebuilt package is missing.

**Compatibility.** Keep `khmer_layout_v1`, record widths, status values, half-open ranges and ownership stable within ABI v1. Version language packages semantically and publish their supported ABI majors. Reject mismatched packages during build or link with an actionable message. Breaking ABI changes get a new symbol and major version. Test the previous supported consumer against compatible updates. A future Rust core must pass those same tests without changes to the host's imports or call sites.

**Unsupported targets.** Report the requested target, available packages and explicit source-build or feature-disable options. Reject a missing, corrupt or incompatible archive before linking. Hosts must be able to disable the dependency at build time and retain their original renderer. Browser terminals require a separate JS or WebAssembly adapter.

## Cargo target packages

Publish one safe wrapper crate and a separate archive crate per supported target. Keep the native bytes out of the wrapper. Use [Cargo platform dependencies](https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html#platform-specific-dependencies) to select which crate builds and links. For example, a proposed wrapper release could use these exact pins.

```toml
[target.'cfg(all(target_os = "macos", target_arch = "aarch64"))'.dependencies]
khmer-engine-darwin-arm64 = "=1.0.0"

[target.'cfg(all(target_os = "linux", target_arch = "x86_64", target_env = "gnu"))'.dependencies]
khmer-engine-linux-x86_64-gnu = "=1.0.0"
```

Each archive crate bundles its own verified binary and emits the target's native link metadata. Have the wrapper use the selected crate's declarations. Reject untested triples or platform minimums even if a broad cfg matches. Keep the explicit source-build path independent of prebuilt linking.

Run `cargo package` for each crate and measure the compressed `.crate` against the [registry limit](https://doc.rust-lang.org/cargo/reference/publishing.html). Splitting by target does not guarantee a single archive fits. If it exceeds the limit, test a pinned alternative registry or vendored package before claiming support. Publish target packages before the matching wrapper. A changed archive needs a new version and wrapper pin. Test an unchanged consumer against the new compatible wrapper and replay the old lockfile separately. For I2, fetch the locked dependencies first, then rebuild offline with a clean target directory.

## Consumer acceptance tests

Run each check against staged release packages from outside the engine checkout. Record the package versions, target, host revision, commands, results and any manual steps in `benchmarks/results/`. Treat an untested combination as unverified.

| ID | Check | Pass condition |
| --- | --- | --- |
| I1 | Clean installation | Rust, Zig and C examples build and run using normal dependency declarations on a supported target without Go, hand-written FFI or manual link settings. |
| I2 | Offline rebuild | After dependency acquisition, remove build outputs, disable networking and rebuild from locked inputs. No download or undeclared local path is used. |
| I3 | Default behavior | Both terminals show the Khmer fixture with an available font and no extra runtime setup. ASCII bypasses layout. Verify the feature-disabled baseline too. |
| I4 | Renderer integration | Run [R1–R7](requirements.md#release-criteria-for-the-first-native-integration) in pinned Warp and Ghostty builds. Review host diffs for duplicated Khmer rules, manual memory bridges or process startup. |
| I5 | Compatibility and failure | Test the previous compatible API when available. Reject wrong-target, corrupt and wrong-major packages. Force a layout error and confirm fallback preserves text and grid state. |
| I6 | Source build | Rebuild twice from pinned inputs, compare artifacts, explain discrepancies and run the same fixtures offline against the source-built library. |
| I7 | Host acceptance | Record added build steps, toolchains, binary size, startup, memory and any policy on embedded runtimes. Identify unresolved maintainer objections separately from measured performance. |

An example that links successfully proves packaging only. Require the two host integrations to demonstrate correct rendering independently. Apply the [Go decision](build-plan.md#6-decide-whether-to-keep-go) to each host, even if timing targets pass.
