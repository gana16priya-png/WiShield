# Third-party notices and reference register

## Source release scope and attribution

Read the [publication clearance assessment](docs/PUBLICATION_CLEARANCE.md), [version and hash register](docs/DEPENDENCY_REGISTER.md) and [additional license texts](docs/SUPPLEMENTAL_NOTICES.md) alongside the original host and conversion notices. Preserve all three notice collections with the project. No approval to distribute builds, toolchains, unreviewed assets or personal data follows from this register.

### Dashboard artwork and screenshots

The animated README preview combines six actual simulation screenshots from the browser test. It uses the same Lucide and Feather artwork and carries the same notice requirements as the still images. No font or image-encoding library is bundled.

The frontend imports lucide-react 1.94.0. Icons visible in the dashboard and the four PNG captures in docs include Lucide Icons and Contributors (copyright 2026, ISC) and Feather-derived artwork by Cole Bemis (copyright 2013-present, MIT). Examples from the Feather list include radio, moon, sun and chevron-right. Retain [both notices, the icon list and full terms](docs/DEPENDENCY_LICENSES.md#lucide-react-1940--license) with any separate distribution of these materials. See the [upstream license](https://lucide.dev/license). The application references system fonts. No font files are supplied.

### Toolchain scope

The additional notices cover omitted SQLAlchemy authors, NumPy's pythoncapi-compat, nested emnapi and tslib, Rolldown third-party notices and TypeScript's vendored vscode-jsonrpc. Project-level texts supplement three package-root omissions. The fourth, @tybys/wasm-util 0.10.3, remains outside distribution. No native binding, WASI package, installed dependency tree or Docker image is included.

The Phase 3C archive counts below are historical. The [current Phase 9 manifest](docs/phase9-manifest.json) records 46 transmitter and 49 receiver application archives. These are inventory records only. The compiled artifacts remain excluded.

## v0.1.0 source package

The bundled backend/demo files are WiShield synthetic model checkpoints and selected numeric research outputs. The release candidate adds no runtime package or imported ESP-CSI source. Preserve the [host notices](docs/DEPENDENCY_LICENSES.md) and [conversion notices](docs/EDGE_TOOL_NOTICES.md). The owner authorized [Apache-2.0](LICENSE) for original WiShield materials including the synthetic dataset, code, documentation, original graphics, checkpoints and results. Third-party terms remain in effect.

## Phase 9 conversion tools

Reviewed the local PyPI wheels before installing into .venv/edge. See [pinned versions](wishield/edge/requirements.txt) and [wheel hashes and notices](docs/EDGE_TOOL_NOTICES.md). LiteRT, TFLite schema, FlatBuffers and ml_dtypes carry Apache terms. NumPy includes BSD, 0BSD, MIT, Zlib and CC0 components. Preserve protobuf and Colorama BSD notices, typing extensions PSF terms, backports.strenum MIT and Python notices, and tqdm MPL/MIT terms. No new third-party inference library is linked in firmware. Preserve the prior ESP-IDF register and reconcile target-specific redistribution rights before release.

## Phase 8 local application

The existing environment now includes CPython 3.11.0's bundled pip 22.3 and setuptools 65.5.0 for local package management. Their MIT license files and bundled notices remain in the installed distributions. These tools are separate from backend runtime requirements.

Reviewed wheel metadata and license files before local installation from PyPI. Versions are in backend/requirements.txt. Terms include MIT, BSD-3-Clause, PSF-2.0, Apache-2.0 and MPL-2.0. Reviewed npm registry package-lock.json license declarations before installation. Terms include MIT, 0BSD, Apache-2.0, BlueOak-1.0.0, MPL-2.0, ISC and BSD-3-Clause. No upstream example was imported.

See [collected license texts](docs/DEPENDENCY_LICENSES.md) for the installed Windows packages. The Rolldown Windows x64 binding and Tailwind oxide WASI package lacked root license files. Reconcile these artifacts, nested code, notices, generated assets and platform-specific packages before redistribution. Docker images remain unreviewed. Dependency terms are separate from the original project license.

## Phase 4 host experiments

The original forest, CNN, event policy, synthetic benchmark and HTML charts use the existing Python standard library. No ML dependencies, third-party weights or human datasets were installed or imported.

## Phase 3C local build inventory

No external source tree is vendored. The offline tools use the Python standard library. The separately installed SDK and locally linked images reside outside this repository. Images contain third-party code and are for internal engineering evaluation. This register does not select a license for WiShield.

The [official ESP-IDF v5.5.7 release](https://github.com/espressif/esp-idf/releases/tag/v5.5.7) resolves to commit `90072eb93770b5edeea9fe97456a240fc71645fd`. The [root license](https://github.com/espressif/esp-idf/blob/v5.5.7/LICENSE) is Apache-2.0. Component-specific terms prevail for their respective files. The following evidence supports local builds. It is not a complete release notice bundle.

| Component | Reviewed evidence and obligations |
|---|---|
| Espressif radio libraries | [Wi-Fi 28ba110](https://github.com/espressif/esp32-wifi-lib/blob/28ba110ec55236d20796097a986cb21f6bf65760/LICENSE) and [PHY 5695f4f](https://github.com/espressif/esp-phy-lib/blob/5695f4f38108658bc4a33e4712c1ebcb34911434/LICENSE) carry Apache-2.0 at the SDK gitlinks. The bundled esp_coex/lib/LICENSE also contains Apache-2.0. Preserve each applicable license and notice with binary distributions. |
| FreeRTOS | components/freertos/FreeRTOS-Kernel/LICENSE.md is MIT. Keep the copyright and permission notice. Audit Espressif port files by header. |
| lwIP | components/lwip/lwip/COPYING gives three-clause BSD terms. Retain copyright, conditions, disclaimer and non-endorsement restrictions including in binary documentation. |
| Mbed TLS | components/mbedtls/mbedtls/LICENSE states Apache-2.0 OR GPL-2.0-or-later. Apache-2.0 is available for local use under that grant. Check individual exceptions before any distribution. |
| Other components | WPA supplicant includes BSD-marked files. Review individual source headers, embedded ROM interfaces, Xtensa support, newlib and GCC runtime exceptions and notices against the exact image and linker map before distribution. |
| Host tools | ESP-IDF Python packages, CMake, Ninja, GCC, debugging and other utilities stay in the external host environment. Reassess their terms before packaging any development environment. |

The [build manifest](docs/build-manifest.json) lists 46 contributing application archives for TX and 47 for RX. Only RX adds the original libws_wire.a. The coexistence submodule revision is 5c9ffdeae3c0ec601c59cf740c950ab558dfe1ab. This list does not replace a per-object copyright review of applications and bootloaders.

## ESP-CSI reference only

- Origin: https://github.com/espressif/esp-csi.git
- Audited commit: [8633d67152db2808f141cc1595970aa9cf406045](https://github.com/espressif/esp-csi/tree/8633d67152db2808f141cc1595970aa9cf406045)
- Upstream starter attribution: Espressif Systems (Shanghai) CO LTD. Sender and paired receiver headers cover 2025-2026. Router receiver header covers 2026.
- [Root Apache-2.0 license](https://github.com/espressif/esp-csi/blob/8633d67152db2808f141cc1595970aa9cf406045/LICENSE). All three starter entry points also include public-domain/CC0 wording. Preserve both original blocks. No tracked NOTICE file was identified at this revision.
- Comparison targets under `examples/get-started/` are `csi_send`, `csi_recv` and optionally `csi_recv_router`. Use isolated copies only after review. The original WiShield targets use ESP-IDF directly. ESP-CSI and esp_csi_gain_ctrl are absent from these projects. The portable test uses local GCC. Windows serial access uses Python ctypes.

## Before integration or distribution

Before adding ESP-CSI or gain control, resolve mixed headers and verify the exact dependency terms. Before distributing any image, reconcile all linked archives and objects with the component inventory. Record URL, revision, paths, hashes, holders, license copies and edits. Preserve applicable copyright, attribution, patent and trademark notices. Prominently mark modified files and supply applicable licenses and NOTICE material with distributions.

PyQt5/Qt, RainMaker (including unresolved json_parser 1.0.0), generated UI assets and upstream automation are excluded. Review any future external models or data separately.
