# Windows research recorder

From WiShield use a local interactive PowerShell console. The following smoke path uses no devices.

    $py = '.\.venv\Scripts\python.exe'
    & $py -B -m wishield.research.collect --mode synthetic --out runs/10a --room lab --kind custom --device rig --participant fixture --condition dry --placement P01 --task walking --seconds 2 --fast

Only after physical approval, set $private to an approved encrypted local directory outside the workspace and cloud sync. Verify Windows volume protection, access controls and consent manually. The path guard blocks the workspace and obvious OneDrive paths only. Assign $port to the individually confirmed RX COM alias. This future command opens the port.

    & $py -B -m wishield.research.collect --mode physical --authorized --port $port --out $private --room R01 --kind custom --device pair01 --participant vacant01 --condition dry --placement P01 --task empty_room --seconds 60

Omit --port only with one approved serial device present. Registry discovery rejects ambiguous choices. WS1 CRC, boot ID, link 1, channel 6 and 50 Hz identify a compatible stream. They cannot authenticate a unique board. Use physical labels and a device-pair alias. Do not run the monitor concurrently.

Watch the recent bin +2 amplitude sparkline, sequence gaps and boot identifier. Press p to pause or resume, q to stop, m once at surrogate onset. Ctrl+C interrupts during outages. Keys take effect on the next accepted packet. Timer continues during pause. Physical task shortcuts 1 through 9, 0 then a through f follow [protocol order](../experiments/phase10a/protocol.json). Simulator activity stays fixed. Keep one task per scored session.

Each source/UUID folder holds manifest.json, frames.csv with original WS1, signed Q/I encoded in hex, RSSI, sequence, drop counter, device microseconds and host Unix nanoseconds, and events.jsonl with annotations, anchors, faults, WE1 and end counts. Segment time uses first host receipt minus device time as offset. Check residuals against host receipt and independent observer markers. This leaves serial delay, drift and reaction time unresolved. Do not infer synchronized TX clocks.

Idle or disconnect retries the same COM port with bounded backoff. Stop if reassigned. Reconfirm board identity, start another session and inspect restart, corrupt lines, timing, accepted count and loss before retaining. Sequence gaps divided by accepted plus missing frames include pauses and exclude unobservable losses before callback or across reconnects. Record outage time and TX counts separately. A run with no valid frames cannot enter training.
