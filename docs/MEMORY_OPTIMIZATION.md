# Receiver memory budget

Target ESP32-S3-DevKitC-1-N16R8. Budget internal memory separately from 16 MB flash and 8 MB PSRAM. Default Phase 9 does not enable or require PSRAM. Flash uses a single factory image. Retain this small layout for the bench until OTA and storage requirements are defined. No spare flash is assumed to be an event partition.

## Estimates from source

- 64 × 4 float ring payload 1024 bytes plus state. Window scratch 1024 bytes, mean trace 256, output probabilities 32, quantized input 256 and pooled values 32. Streaming regional maxima avoid a 30 × 8 activation allocation. Stack frames, alignment, libc and context overhead are additional.
- Filter bank 8 × (20+1) plus classifier 8 × (32+1) gives 432 learned values. 4800 convolution MACs and 256 head MACs per pass. 3.125 windows/s imply 15800 MAC/s per path, doubled with a commissioned profile. Excludes scaling, square roots, exponential, memory and task costs. One-channel comparison reduces convolution to 1200 MACs.
- Forest uses 12 features including an FFT, 32 tree traversals and up to nine decisions per tree. Its 754 nodes comprise 361 splits and 393 leaves. Storing four 32-bit fields per split and eight floats per leaf would use 18352 bytes before roots and alignment. No forest implementation is linked.
- Receiver creates 6144-byte inference and 3072-byte synchronization stacks in addition to the 6144-byte main stack. Queue payload estimates are 5120 bytes raw, about 1024 bytes compact samples, eight telemetry reports and eight emergency records. The sync outbox adds eight static results. Queue control structures and task stacks consume runtime memory beyond linker totals. No per-window heap allocation in the C kernel.
- One hop is 320 ms. The 32-slot acquisition queue covers nominally 640 ms when initially empty. Radio stalls, task starvation or UART contention can still cause loss. Measure actual occupancy, queue overflows, heap minima, stack margins and sustained deadlines before expanding scope. See [build evidence](EMBEDDED_BENCHMARK_REPORT.md).
