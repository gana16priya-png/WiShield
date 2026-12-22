"""WS1: 20 MHz, non-HT LLTF in Espressif's signed imaginary/real order."""

from dataclasses import dataclass
import re
from struct import unpack
from zlib import crc32

from .packet import Packet

MAX_LINE = 400
# Always exclude the first word, DC and unused edges so the map is stable.
CARRIERS = tuple(range(2, 27)) + tuple(range(-26, 0))


@dataclass(frozen=True)
class Record:
    packet: Packet
    boot: int
    dropped: int
    first_word_invalid: bool
    wire: bytes


def parse(line: bytes, *, simulated: bool, device_id: str = "receiver") -> Record:
    if not isinstance(line, bytes) or len(line) > MAX_LINE or not line.endswith(b"\n"):
        raise ValueError("framing")
    body, _, checksum = line.removesuffix(b"\n").removesuffix(b"\r").rpartition(b",")
    if checksum != f"{crc32(body):08x}".encode():
        raise ValueError("crc")
    fields = body.split(b",")
    if len(fields) != 11 or fields[0] != b"WS1":
        raise ValueError("version or fields")
    if any(not re.fullmatch(rb"-?[0-9]{1,20}", v) for v in fields[1:10]):
        raise ValueError("numeric fields")
    boot, link, seq, us, rate, channel, rssi, invalid, dropped = map(int, fields[1:10])
    if not (0 <= boot < 2**32 and 1 <= link <= 255 and 0 <= seq < 2**64
            and 0 <= us < 2**63 and 1 <= rate <= 150 and 1 <= channel <= 11
            and -128 <= rssi <= 0 and invalid in (0, 1) and 0 <= dropped <= min(seq, 2**32-1)):
        raise ValueError("metadata")
    if not re.fullmatch(rb"[0-9a-f]{256}", fields[-1]):
        raise ValueError("payload")
    raw = unpack("128b", bytes.fromhex(fields[-1].decode("ascii")))
    samples = tuple(complex(raw[2*(k % 64)+1], raw[2*(k % 64)]) for k in CARRIERS)
    packet = Packet(seq, us, rate, f"bench-{link}", device_id,
                    "simulated" if simulated else "hardware", CARRIERS, samples,
                    "mock_serial" if simulated else None, rssi, channel, 20)
    return Record(packet, boot, dropped, bool(invalid), line)


class Framer:
    """Discard an oversized line through its newline, even across reads."""

    def __init__(self) -> None:
        self.buffer = bytearray()
        self.discard = False

    def feed(self, chunk: bytes) -> list[bytes]:
        lines = []
        for value in chunk:
            if not self.discard:
                self.buffer.append(value)
                if len(self.buffer) > MAX_LINE:
                    self.buffer.clear()
                    self.discard = True
            if value == 10:
                lines.append(bytes(self.buffer))
                self.buffer.clear()
                self.discard = False
        return lines
