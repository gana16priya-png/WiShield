# WS1 transport and session contract

ASCII per line, LF or CRLF, maximum 400 bytes. Fields are comma-separated in the following order.

```text
WS1,boot,link,sequence,time_us,rate,channel,rssi,invalid,dropped,hex_payload,crc32
```

- Boot is an unsigned 32-bit random restart marker. Link is a bench alias. Sequence is a 64-bit zero-based count of matching RX callbacks, independent of the transmitter payload. Time is the receiver's monotonic callback clock in microseconds. The host clock is independent. Rate is nominal Hz. Channel is the configured primary channel. RSSI is signed dBm.
- Invalid is 1 if the first four bytes cannot be trusted. Dropped is the cumulative unsigned receiver reject/queue-drop counter since boot. The wire payload retains all 128 bytes as 256 lowercase hex digits. CRC-32/ISO-HDLC uses the ASCII bytes from WS1 through the last payload digit, omitting the comma before the eight lowercase checksum digits. This detects corruption, with no sender authentication.
- Each pair is signed imaginary then real. Driver LLTF order is 0 through 31 then -32 through -1. Python forms complex(real, imaginary), always masks bins 0 and 1 for a stable map and excludes edge guards. The 51 retained bins are 2 through 26 followed by -26 through -1, including pilots. The synthetic v1 JSON format still uses real then imaginary. Never swap these two schemas.
- Framer handles fragmented and combined reads and discards oversized lines to newline. Invalid, missing and reordered data break analysis continuity. Duplicates, reordered frames and non-increasing device times are rejected. A boot/configuration change, interval deviation beyond 20% of a nominal period or sequence gap starts a new segment. A positive gap is counted as missing callback records. Receiver drops and CRC errors can overlap those gaps. Do not sum them to estimate RF loss. No gap inference is made across reconnects.
- SerialSource yields the existing Packet interface. On read failure or three seconds without valid records it closes and retries the same COM port. Backoff starts at 0.25 seconds, doubles to 5 seconds and resets on valid data. Each connection starts with a new framer. File errors propagate instead of causing serial retries.
- The terminal keeps 64 samples and shows a selected carrier. Only analysis copies within 20% of a period from the nominal grid are retimed. Larger accumulated drift discards the window. This is a display approximation without interpolation. Original timestamps are retained for research. The [existing filters](processing.md) are centered, so the right edge is provisional. No timing or accuracy guarantees apply.

## Recording

Session JSON Lines are append-in-order within a new exclusive file. The header includes schema wishield.session.v1, UUID, UTC start, host nanoseconds, transport provenance, baud and layout. Valid frame entries include original wire text, host arrival/write time, device time, segment and sequence. Events log fault type and count. Invalid bytes and arbitrary device logs are excluded. The last partial line after a crash may be unreadable. Files contain sensitive data. Use approved encrypted storage and access restrictions.

```python
from wishield.acquisition.session import replay_session

with open(".venv/mock-example.jsonl", encoding="utf8") as stream:
    for segment, record in replay_session(stream):
        print(segment, record.packet.source, record.packet.sequence)
```

Replay rechecks CRC, source consistency, sequence and device timestamp, and requires non-negative integer sequence, timestamp and segment fields. Malformed headers or frame rows raise a `ValueError` with the one-based JSONL line number; replay stops rather than silently discarding an invalid frame. Separate segments before analysis. The mock uses artificial data including a constant placeholder RSSI. For measured packet delivery, add separately verified transmitter-side counters and on-air correlation in a later bench study.
