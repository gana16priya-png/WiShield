# WiShield v0.1.0 publication clearance | 2026-12-22

**Approved scope includes original software and synthetic research materials under [Apache-2.0](../LICENSE).** The owner confirmed independent personal ownership and authorized public distribution of original source, documentation, models, synthetic fixtures, firmware source and screenshots subject to third-party rights. This review relies on that representation. It does not establish patent freedom or authorize physical research, compiled packages or outside data.

The initial review covered 191 candidate files on 2026-12-21. The final package adds the three audit documents, official Apache text and reviewed synthetic dataset. Preserve [all notices](../THIRD_PARTY_NOTICES.md) when redistributing.

## Evidence and provenance

| Material | Finding and proposed treatment |
|---|---|
| wishield, backend Python, frontend TSX/CSS, tests, setup scripts, configuration and firmware sources | Project-authored or AI-assisted implementation according to workspace records. No vendored upstream application identified. Owner confirmation recorded above. The project had no Git history at initial review. |
| ESP-CSI | Read-only [revision 8633d67](https://github.com/espressif/esp-csi/tree/8633d67152db2808f141cc1595970aa9cf406045). All 193 tracked files compared against the 191-file candidate. No byte-identical file. Across 97 candidate and 91 reference code/configuration files, no shared contiguous 40-token block after stripping C-style comments and ignoring whitespace. Targeted review found standard ESP-IDF calls, different initialization, custom wire framing and inference. No copied or modified ESP-CSI file identified. Small snippets, rewritten code and independent origins cannot be resolved by similarity scanning alone. |
| ESP-CSI licensing | Root and C5 BSP Apache-2.0 texts. 23 Apache SPDX files, seven with additional public-domain/CC0 wording per Phase 1, including the three starter entry points. No tracked NOTICE. Preserve both blocks if reused. No upstream source, gain-control package, Qt/PyQt reader, RainMaker, esp-radar, generated interface or artwork included. Unclear upstream asset rights do not transfer to independent code. Exclude the entire reference tree. |
| Host and UI dependencies | [Register](DEPENDENCY_REGISTER.md) accounts for 19 backend and 10 conversion wheel pins, 28 distinct name/version pairs, and 104 non-root npm lock entries. 48 npm directories with matching versions were present. The remaining platform variants were assessed at lockfile level. No installer caches or dependency code trees are part of the source package. |
| Original weights and data | All 160 local Phase 4 records equal regenerated seed-17 fixtures. backend/demo/cnn.json and forest.json match both original and repeat training artifacts byte for byte. firmware/receiver/main/model.h matches the header regenerated in memory from the CNN and training-only quantization inputs. All selected values in backend/demo/metrics.json match the Phase 4, 5, 6 and 9 outputs. No downloaded model or outside training dataset identified. These checks support provenance, not ownership. All three model representations and results are included in the approval. |
| Datasets and experimental evidence | datasets contains guidance and the regenerated 160-clip simulated fixture. experiments/phase10a includes proposed placements, protocol, blank templates and software version evidence. No physical recording, participant dataset or hardware measurement appears in the candidate. Retain synthetic labels and the earlier missed-event disclosure. Withhold raw runs, observer notes, identity keys and future physical captures. |
| Generated graphics | Four static HTML charts and model-comparison.svg contain no detected external content or scripts. The four application screenshots came from the local browser workflow. No PNG text or EXIF chunks detected. The displayed accounts and room examples are synthetic. Icons require [Lucide and Feather attribution](../THIRD_PARTY_NOTICES.md#dashboard-artwork-and-screenshots). Preserve these notices even for separate slide or screenshot distributions. No standalone font asset identified. |
| Third-party material in the documentation | License texts, project acknowledgements and official attribution are third-party materials. Preserve their wording and authors, including third-party copyright contacts. Do not apply a future WiShield ownership statement to these materials. |
| Build records | JSON manifests are informational records. Phase 9 lists 46 TX and 49 RX application archives. External SDK, binaries and images excluded. Local ESP-IDF v5.5.7-dirty prevents inferring exact shipped terms from a clean upstream tag. |

## License compatibility and obligations

No identified dependency in this **source-only** arrangement requires choosing a particular license for the separate original code. The package managers install dependencies separately. New distributions containing libraries, generated bundles or executables need their own assessment. Neither MIT nor Apache replaces third-party terms.

- Preserve applicable MIT, ISC, BSD, PSF and other copyright, permission, disclaimer and non-endorsement conditions. Check 0BSD, BlueOak, Zlib and CC0 at component level. License summaries in a lockfile do not replace file-level grants. Lucide's lock declaration alone misses Feather.
- For material redistributed under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0), provide the license text, preserve pertinent notices, identify modified files prominently and carry relevant NOTICE attributions when supplied. No general trademark grant. Do not imply endorsement.
- certifi, tqdm and some npm entries have MPL terms. Preserve applicable [MPL 2.0](https://www.mozilla.org/en-US/MPL/2.0/FAQ/) file-level terms. If distributing covered executable material, inform recipients how to obtain the corresponding covered source including modifications. A separately authored file does not inherit MPL merely through use. tqdm includes both MIT and MPL obligations.
- ESP-IDF root, local Wi-Fi, PHY and coexistence license samples are Apache-2.0. FreeRTOS kernel is MIT, lwIP BSD-3-Clause and Mbed TLS offers Apache-2.0 or GPL-2.0-or-later subject to file exceptions. Reconcile exact source, radio archives, compiler runtime, ROM interfaces, bootloader, component modifications and any NOTICE files before shipping firmware. No such binary is cleared here.
- [Host texts](DEPENDENCY_LICENSES.md), [conversion texts](EDGE_TOOL_NOTICES.md), [supplement](SUPPLEMENTAL_NOTICES.md) and [third-party register](../THIRD_PARTY_NOTICES.md) together form the source notice set. Supplemental project-level licenses use Rolldown and Tailwind version tags and the npm source revision for napi-rs. They do not prove coverage of compiled bindings. The optional wasm-util 0.10.3 package declares MIT but its matching repository tree lacks a separate license file. Its author field is not a substitute for the notice. Keep it and bundled native/WASI tools out of distributed artifacts.

## Files to withhold

1. Always exclude reference/esp-csi, .venv, node_modules, frontend/dist, runs, private environment files, secrets, local databases, logs, caches, raw datasets, local CLI downloads and personal information. The blank .env.example can remain. No confirmed private credential was found in the staged scope.
2. Withhold firmware binaries, toolchains, packaged dependencies, prebuilt dashboards and Docker images until distribution-specific review. Dockerfile and compose definitions are source recipes only.

## MIT versus Apache 2.0

| Question | [MIT](https://opensource.org/license/mit) | [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) |
|---|---|---|
| Use and commercialization | Broad permissions, including modification and commercial redistribution | Broad permissions, including modification and commercial redistribution |
| Redistribution | Retain copyright and permission notice in copies or substantial portions | License text, applicable notices, changed-file marking and relevant NOTICE handling |
| Patents | No express patent grant in the MIT text | Express grant for specified necessary contributor claims, with patent-litigation termination provisions |
| Suitability | Simpler reuse and shorter compliance process | More explicit patent and contribution framework for collaborative embedded research |

**Decision.** The owner selected Apache-2.0 for original WiShield work. The explicit patent terms and contribution framework suit collaborative firmware and ML research. Only original rights are granted. Keep existing third-party copyright attributions, license texts and exclusions. No hardware testing, clinical performance or safety claims are authorized.
