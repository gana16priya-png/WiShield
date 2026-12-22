# Audited dependency register

2026-12-22 | Source-only release. Versions and terms are package metadata, subject to individual file notices. No dependency archive is staged. See [license index](../THIRD_PARTY_NOTICES.md) and [supplement](SUPPLEMENTAL_NOTICES.md).

## Local Windows Python artifacts

Every pin in both lists was matched to a local wheel. One shared pin appears twice. Runtime and conversion are separate environments. SHA-256 identifies the inspected wheel only.

| Environment | Pin | Declared terms | SHA-256 |
|---|---|---|---|
| Backend | annotated-doc==0.0.7 | MIT | 6bc31bbbec6dfaaedc1676dbc11dbda96fe22a2b5c400e9ebad113fec44a9dc6 |
| Backend | annotated-types==0.8.0 | MIT | f072f4d804ea359e4eaf198b1af7a8b0943881a87f31bb764f8bf219bb9419e0 |
| Backend | anyio==4.16.0 | MIT | c66ae634e0b8228396b801741beb3294326d4b6102f7bba4041c0dfb58c29026 |
| Backend | certifi==2026.11.20 | MPL-2.0 | 7422df25243767b9877031a2248cb14d09ddac9beee846f4cef3d5c9191d488f |
| Backend | click==8.5.1 | BSD-3-Clause | 8bb5376d2006950386f8c6427613334a2acadc5f559cb80e638d00b4df957e37 |
| Backend | fastapi==0.168.3 | MIT | 8e53f25ff06f116f30b2478938bce798b8456b2c0ae0d3ef91939ae423226fcb |
| Backend | h11==0.16.0 | MIT | 63cf8bbe7522de3bf65932fda1d9c2772064ffb3dae62d55932da54b31cb6c86 |
| Backend | httpcore==1.0.9 | BSD-3-Clause | 2d400746a40668fc9dec9810239072b40b4484b640a8c38fd654a024c7a1bf55 |
| Backend | httpx==0.29.0 | BSD-3-Clause | 6734dcf742ced6e8018e45d3f9f7728975b6b3e1085a24f3e2c056069d858bd1 |
| Backend | idna==3.22 | BSD-3-Clause | 31a31af1332d71003834bba75d6ace36b5c68932a27e803d745d3fb0e78988e4 |
| Backend | opentelemetry-api==1.46.2 | Apache-2.0 | fabde235081afc2c5a5203d5df75e15297720295c423a6258ac729b60d6ac15e |
| Backend | pydantic==2.14.4 | MIT | 653a2ad9f6d8858529c77c72717d0ea991d6c6837fe683246b2f4b2bbfc3fadc |
| Backend | pydantic_core==2.50.5 | MIT | d4ebf349b1b60049e80df5d9ea6725b1b7e434a7d006474b0f664fa72a6b3c75 |
| Backend | SQLAlchemy==2.1.10 | MIT | db4f4a76bb86e54e36866142e0f670e8edf4ee336b807a2f5b58a13ea27eee3c |
| Backend | starlette==1.11.2 | BSD-3-Clause | 90b90d0111f9dee1411d613b4a57efb31e6cd8c3f506efddd5f7b15dd32e1aa1 |
| Backend | typing_extensions==4.16.0 | PSF-2.0 | 481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8 |
| Backend | typing-inspection==0.4.5 | MIT | bc210535442b39e1bf2805e0c7a17dfd6a4ace760c84c7f7d16245d23a6b1c39 |
| Backend | uvicorn==0.58.0 | BSD-3-Clause | 438461e63406d4d7688c70cfe5b83ac9bbb3dae0554e653fe4d154c64665603e |
| Backend | websockets==17.4 | BSD-3-Clause | e4beaef2f4796558e738e15ca0b8802e35f419a9fa374a978e41706f43c48b26 |
| Conversion | ai-edge-litert==2.5.0 | Apache Software License | 9b1eb8ad3ed6d44f0753c5c66ab0fea70354303711c9640f861e5119e1d69b13 |
| Conversion | backports.strenum==1.2.8 | MIT | fc297cb26971f7d5e15a478a06a78575197f81daea47975771b1aae996dcccf4 |
| Conversion | colorama==0.4.6 | BSD License | 4f1d9991f5acc0ca119f9d443620b77f9d6b33703e51011c16baf57afb285fc6 |
| Conversion | flatbuffers==26.12.11 | Apache 2.0 | d66fbef33012bcb895eed8254f91ced8c3d5ef4ed6019ae3fe96195edd53e6b3 |
| Conversion | ml_dtypes==0.7.0 | Apache-2.0 | 15fa56d3b2b31fce16c13935ff8693f95c42620fe0f81e93d1f2cdee19425540 |
| Conversion | numpy==2.4.6 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | 1e254a00cdf42b1e4d5b3d68d33af63268d41340d8885df2ab6470f2e1500147 |
| Conversion | protobuf==7.37.1 | BSD-3-Clause | 95e9203bdda228df098d4edee78602d00d31939189cddebd488e2c3990834cc8 |
| Conversion | tflite==2.18.0 | Apache License 2.0 | a49a4316530377c597bb272176c12d5d3c4453640118b068c93a8c3cc6c5c2c1 |
| Conversion | tqdm==4.70.2 | MPL-2.0 AND MIT | 5420da0446299e28e4ffacbf567e78f76c304202c830ce2d8333284137ec592e |
| Conversion | typing_extensions==4.16.0 | PSF-2.0 | 481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8 |

## Frontend lockfile

All non-root entries, including optional platform variants. Root text counts include notice and copyright files. A dash means no installed directory in this Windows tree. Six nested entries are bundled inside the optional WASI package. Integrity values are recorded in the parent lock entry for those packages.

| npm path | Version | Lock declaration | Local root texts |
|---|---|---|---:|
| @jridgewell/gen-mapping | 0.3.13 | MIT | 1 |
| @jridgewell/remapping | 2.3.5 | MIT | 1 |
| @jridgewell/resolve-uri | 3.1.3 | MIT | 1 |
| @jridgewell/sourcemap-codec | 1.6.0 | MIT | 1 |
| @jridgewell/trace-mapping | 0.3.31 | MIT | 1 |
| @oxc-project/types | 0.163.0 | MIT | 1 |
| @rolldown/binding-android-arm-eabi | 1.5.1 | MIT | - |
| @rolldown/binding-android-arm64 | 1.5.1 | MIT | - |
| @rolldown/binding-darwin-arm64 | 1.5.1 | MIT | - |
| @rolldown/binding-darwin-x64 | 1.5.1 | MIT | - |
| @rolldown/binding-freebsd-x64 | 1.5.1 | MIT | - |
| @rolldown/binding-linux-arm-gnueabihf | 1.5.1 | MIT | - |
| @rolldown/binding-linux-arm64-gnu | 1.5.1 | MIT | - |
| @rolldown/binding-linux-arm64-musl | 1.5.1 | MIT | - |
| @rolldown/binding-linux-ppc64-gnu | 1.5.1 | MIT | - |
| @rolldown/binding-linux-s390x-gnu | 1.5.1 | MIT | - |
| @rolldown/binding-linux-x64-gnu | 1.5.1 | MIT | - |
| @rolldown/binding-linux-x64-musl | 1.5.1 | MIT | - |
| @rolldown/binding-openharmony-arm64 | 1.5.1 | MIT | - |
| @rolldown/binding-wasm32-wasi | 1.5.1 | MIT | - |
| @rolldown/binding-win32-arm64-msvc | 1.5.1 | MIT | - |
| @rolldown/binding-win32-x64-msvc | 1.5.1 | MIT | 0 |
| @rolldown/pluginutils | 1.1.2 | MIT | 1 |
| @tailwindcss/node | 4.3.5 | MIT | 1 |
| @tailwindcss/oxide | 4.3.5 | MIT | 1 |
| @tailwindcss/oxide-android-arm64 | 4.3.5 | MIT | - |
| @tailwindcss/oxide-darwin-arm64 | 4.3.5 | MIT | - |
| @tailwindcss/oxide-darwin-x64 | 4.3.5 | MIT | - |
| @tailwindcss/oxide-freebsd-x64 | 4.3.5 | MIT | - |
| @tailwindcss/oxide-linux-arm-gnueabihf | 4.3.5 | MIT | - |
| @tailwindcss/oxide-linux-arm64-gnu | 4.3.5 | MIT | - |
| @tailwindcss/oxide-linux-arm64-musl | 4.3.5 | MIT | - |
| @tailwindcss/oxide-linux-x64-gnu | 4.3.5 | MIT | - |
| @tailwindcss/oxide-linux-x64-musl | 4.3.5 | MIT | - |
| @tailwindcss/oxide-wasm32-wasi | 4.3.5 | MIT | 0 |
| @tailwindcss/oxide-wasm32-wasi/node_modules/@emnapi/core | 1.11.3 | MIT | 1 |
| @tailwindcss/oxide-wasm32-wasi/node_modules/@emnapi/runtime | 1.11.3 | MIT | 1 |
| @tailwindcss/oxide-wasm32-wasi/node_modules/@emnapi/wasi-threads | 1.2.3 | MIT | 1 |
| @tailwindcss/oxide-wasm32-wasi/node_modules/@napi-rs/wasm-runtime | 1.2.2 | MIT | 0 |
| @tailwindcss/oxide-wasm32-wasi/node_modules/@tybys/wasm-util | 0.10.3 | MIT | 0 |
| @tailwindcss/oxide-wasm32-wasi/node_modules/tslib | 2.8.1 | 0BSD | 2 |
| @tailwindcss/oxide-win32-arm64-msvc | 4.3.5 | MIT | - |
| @tailwindcss/oxide-win32-x64-msvc | 4.3.5 | MIT | 1 |
| @tailwindcss/vite | 4.3.5 | MIT | 1 |
| @types/react | 19.3.4 | MIT | 1 |
| @types/react-dom | 19.3.0 | MIT | 1 |
| @typescript/typescript-aix-ppc64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-android-arm64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-darwin-arm64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-darwin-x64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-freebsd-arm64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-freebsd-x64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-linux-arm | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-linux-arm64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-linux-loong64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-linux-mips64el | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-linux-ppc64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-linux-riscv64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-linux-s390x | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-linux-x64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-netbsd-arm64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-netbsd-x64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-openbsd-arm64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-openbsd-x64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-sunos-x64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-win32-arm64 | 7.1.2 | Apache-2.0 | - |
| @typescript/typescript-win32-x64 | 7.1.2 | Apache-2.0 | 2 |
| csstype | 3.2.4 | MIT | 1 |
| detect-libc | 2.1.2 | Apache-2.0 | 1 |
| enhanced-resolve | 5.27.3 | MIT | 1 |
| fdir | 6.5.0 | MIT | 1 |
| fsevents | 2.3.3 | MIT | - |
| graceful-fs | 4.2.12 | BlueOak-1.0.0 | 1 |
| jiti | 2.7.0 | MIT | 1 |
| lightningcss | 1.33.0 | MPL-2.0 | 1 |
| lightningcss-android-arm64 | 1.33.0 | MPL-2.0 | - |
| lightningcss-darwin-arm64 | 1.33.0 | MPL-2.0 | - |
| lightningcss-darwin-x64 | 1.33.0 | MPL-2.0 | - |
| lightningcss-freebsd-x64 | 1.33.0 | MPL-2.0 | - |
| lightningcss-linux-arm-gnueabihf | 1.33.0 | MPL-2.0 | - |
| lightningcss-linux-arm64-gnu | 1.33.0 | MPL-2.0 | - |
| lightningcss-linux-arm64-musl | 1.33.0 | MPL-2.0 | - |
| lightningcss-linux-x64-gnu | 1.33.0 | MPL-2.0 | - |
| lightningcss-linux-x64-musl | 1.33.0 | MPL-2.0 | - |
| lightningcss-win32-arm64-msvc | 1.33.0 | MPL-2.0 | - |
| lightningcss-win32-x64-msvc | 1.33.0 | MPL-2.0 | 1 |
| lucide-react | 1.94.0 | ISC | 1 |
| magic-string | 1.5.2 | MIT | 1 |
| nanoid | 3.3.20 | MIT | 1 |
| napi-windows-process-start-time | 0.1.0 | MIT | 1 |
| picocolors | 1.1.1 | ISC | 1 |
| picomatch | 4.0.7 | MIT | 1 |
| playwright-core | 1.66.1 | Apache-2.0 | 2 |
| postcss | 8.5.35 | MIT | 1 |
| react | 19.3.1 | MIT | 1 |
| react-dom | 19.3.1 | MIT | 1 |
| rolldown | 1.5.1 | MIT | 2 |
| scheduler | 0.28.0 | MIT | 1 |
| source-map-js | 1.3.0 | BSD-3-Clause | 1 |
| tailwindcss | 4.3.5 | MIT | 1 |
| tapable | 2.3.6 | MIT | 1 |
| tinyglobby | 0.2.17 | MIT | 1 |
| typescript | 7.1.2 | Apache-2.0 | 2 |
| vite | 8.4.5 | MIT | 1 |

The Lucide package also contains MIT-licensed Feather artwork. See [full text](DEPENDENCY_LICENSES.md#lucide-react-1940--license). The [wasm-util revision](https://github.com/toyobayashi/wasm-util/tree/efb17cc128a30fb16b58127738f09c8871a3f7d1) declares MIT without a standalone license file. No copyright line was inferred from the npm author field. Do not redistribute that package pending confirmation.

## Project artifact fingerprints

SHA-256 of Git file contents. Normalize CRLF to LF for text on Windows. These identify evidence and do not establish ownership.

- backend/demo/cnn.json `f4fb26792ef78a3402dcd21a316d5b095e7f00968623b084cd8fcc8d8cc0171d`
- backend/demo/forest.json `d4c720e8eca07bd3689b73eac4f4219b34805604bd122eaeaa12688f101d81d4`
- backend/demo/metrics.json `f93538553158e90d984370d340f9555a8c95c38939b7498afb570c0e805f4fc8`
- docs/dashboard-desktop.png `06d4e36def2569207d7ed6e132969a6e4afd5c4f0fddce2e756aece0da1612a7`
- docs/dashboard-mobile.png `0b6af43cdc653eab58b8bf8e4af668852b06f886f91fea3e718c9ca472c21530`
- docs/demo-controls.png `56796207ee3e8608ae0200a935ee841253f7c245c7b3f5dfa6dff13a79a904d3`
- docs/model-comparison.svg `fcc00ced7d1c100d0036e532ff15c91d8386a7d6ae88b10bc0ee301c4a217508`
- docs/phase4-synthetic.html `27402b4a3493d2c6231ccc9337026905ec6b758499c503477a9b5aa4e20da009`
- docs/phase5-synthetic.html `426889429b6f13328ac5026d356da8d620544bbc70cf4b567edb7ef2dae7715a`
- docs/phase6-synthetic.html `c51af3130631df2f7c1e6ba35d65f3fcb2fd21ce0e734ef02943c85579ed4bd4`
- docs/phase9-dashboard.png `9772046f47430e64aa27431e5c5a4dbc70c3cab5f349b85a03bee22dda704abc`
- docs/phase9-manifest.json `7a8a533b21db9eaa520ce8ef2745af2fd9deaffe511a043caaff2641b00dda6b`
- docs/synthetic-gallery.html `14e9be1a34adfecb0d7bdfa424be2bfe09bb810a26c900d68141e48e79dec925`
- firmware/receiver/main/model.h `3e37c289fceff4fb6384366db90352e017d6d4121fdc9fa19fca5dac1342d8d7`
- frontend/package-lock.json `9dde40d8210547a0743e48c06f51b2501cb5c3edfcf61e0b7dd9258f65bd5ab4`

- datasets/synthetic-v1.jsonl `1d2209a6c772687956cf005e9ebebddd74ad0459c970189e83b8e99055a28602`
- LICENSE `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`
