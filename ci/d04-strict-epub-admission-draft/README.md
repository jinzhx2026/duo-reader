# Strict copied EPUB admission (dormant full-package candidate)

Existing product project.yml 47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94 declares exact ZIPFoundation 0.9.19 from https://github.com/weichsel/ZIPFoundation.git. No tracked Package.resolved was located in root or generated Xcode project. Official tag 0.9.19 resolves to 02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0, exact tree c9636773a59ac51af7aa84f4ec18f050f716a56a (previous actual pinned dependency gate). Official MIT LICENSE c75242b003e8e95076eb5a80a2151e3b3a891d17 retained; manifests 26c76d064603d2674bd4357e91d739e7876c7c81 and 8357a49d892dd914e8b7cd37f94995b3088ceda5 read only. Official Linux module map and shim declare CZlib, link system z, and require GNU source flags. No SwiftPM execution, no upstream package/build scripts, no installs, no new dependency. Compile exact direct regular Swift sources derived from the frozen tree and reproduce each blob hash; emitted upstream-pins.json is synthetic public metadata. Single official CZlib modulemap only (not the separate Word-core custom map).

Prior actual full dependency attempts 52165279397 and 52166664340 failed ZIP_BUILD on the then host, and 52167563586 did not proceed beyond the local manifest graph. This is a distinct pinned official Swift6.4.3 Debian13 Linux container and clean separated source/map mount, not a repeated blind package build. Dependency compile is its own gate; if it fails, no full parser claim or alternate library.

## Reproduction (not yet executed)
In the approved host, fetch only exact authorized public product commit 5442197b82411cfd2385ca0fa7840f3857349dd3 and the reviewed official tag/commit; verify both tag resolution and detached commit tree. No credential forwarding, no packages. Use current dormant test file checkout at its exact publication commit and the two pinned Git object repositories. No checkout execution of upstream code other than Swift compiler inputs.

```sh
python3 -I -B ci/d04-strict-epub-admission-draft/prepare.py /path/to/product-git /path/to/ZIPFoundation-git /fresh/private/out
```
Require D04 STRICT COPIED EPUB SOURCE VERIFIED. Out contains flat zip-src, cz (official only modulemap+shim), fixture (four Swift, three synthetic data), license and pins. Mount these readonly in official immutable Linux Swift6.4.3 container, exact AMD64 child digest sha256:dea1cda968f50709f8a40d68efc84248c2402a12ec03bf2b0ca76cbafc939a39, no network, no privileges, fresh bounded private /tmp, no raw logs or uploads. Use fixed out mount path /inputs. Exact installed zlib header/lib only. Example within container:
```sh
mkdir -m 700 /tmp/epub-modules /tmp/module-cache
test -r /usr/include/zlib.h
swiftc -swift-version 5 -module-cache-path /tmp/module-cache -parse-as-library \
  -module-name ZIPFoundation -I /inputs/cz -Xcc -D_GNU_SOURCE=1 \
  -emit-library -emit-module -emit-module-path /tmp/epub-modules/ZIPFoundation.swiftmodule \
  /inputs/zip-src/*.swift -o /tmp/epub-modules/libZIPFoundation.so
test -s /tmp/epub-modules/libZIPFoundation.so
test -s /tmp/epub-modules/ZIPFoundation.swiftmodule
swiftc -swift-version 5 -parse-as-library -module-cache-path /tmp/module-cache \
  -I /tmp/epub-modules -I /inputs/cz -Xcc -D_GNU_SOURCE=1 -L /tmp/epub-modules \
  -lZIPFoundation -lz /inputs/fixture/*.swift -o /tmp/epub-check
LD_LIBRARY_PATH=/tmp/epub-modules /tmp/epub-check /inputs/fixture/original.epub /inputs/fixture/alias.epub /inputs/fixture/expected.json
```
Require separate official ZIP module gate, then full parser compiler gate, then D04 STRICT COPIED EPUB ADMISSION SYNTHETIC OK 6. No Apple code path or ZIP substitute.

## Scope
Exact stock ImportedBook e757f01a… transforms through the two published reviewed OPF recipes to explicit mode 4575c9db…; new reversible candidate d507359309a1380a74a2ac244c5ed5dab5062a0d only adds new snapshot entry, private default false flag, strict true on OPF read. Existing URL and snapshot calls remain legacy; no production caller. Actual Archive(data: snapshot) reads immutable captured bytes; supplied fixture named URL does not exist. Existing full source includes original Word core (unmodified); no fake parser.

Synthetic PocketOrbit original (5481 bytes SHA256 c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a) and deterministic valid ZIP variant with duplicate first manifest id pointing at b.xhtml. All other ZIP entry bytes unchanged. New fixture uses passed StrictCopiedSourceRead/PendingFixtureStore directly, one immutable captured/staged pair, stage checked pre/post both successful and rejected parse. Six controls: strict valid original exact 16 rows metadata, strict invalid duplicate retained; independent default alias last-wins exact second chapter repeated, default good original unchanged; collision before parser with existing bytes unaffected; same-byte replacement of staged known inode before strict call. All stage and source bytes at end checked, two strict core calls plus independent legacy reads. No catalog commit or rollback claim, actual Files owner/provider/capture Apple behavior and native receipt remain HOLD. The parser restriction is narrowly OPF identity, not full ZIP/package conformance or migration.
