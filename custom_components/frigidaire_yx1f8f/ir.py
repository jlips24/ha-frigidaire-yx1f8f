"""YX1F8F Broadlink IR frame generation from captured reference signals.

Only the Cool fan bits are established. Unknown Eco/Fan Only encodings
must not be extrapolated. Captured reference frames remain authoritative.
"""
import base64
import json
from pathlib import Path

REFERENCES = json.loads(Path(__file__).with_name("references.json").read_text())
FAN_BITS = {"auto": (0, 0), "low": (1, 0), "med": (0, 1), "high": (1, 1)}


def _unpack(code: str):
    raw = base64.b64decode(code, validate=True)
    if len(raw) < 6 or raw[:2] != b"\x26\x00":
        raise ValueError("Unsupported Broadlink IR packet")
    length = int.from_bytes(raw[2:4], "little")
    payload = raw[4:4 + length]
    if len(payload) != length:
        raise ValueError("Truncated Broadlink packet")
    pulses = []
    offsets = []
    i = 0
    while i < len(payload):
        start = i
        v = payload[i]
        i += 1
        if v == 0:
            if i + 2 > len(payload):
                raise ValueError("Truncated extended pulse")
            v = int.from_bytes(payload[i:i+2], "big")
            i += 2
        pulses.append(v)
        offsets.append((start, i))
    return raw, payload, pulses, offsets


def generate(command: str) -> str:
    """Generate Broadlink Base64 on demand; exact references bypass mutation."""
    if command in REFERENCES:
        return REFERENCES[command]
    parts = command.split("_")
    if len(parts) != 3 or parts[0] != "cool" or parts[2] not in FAN_BITS:
        raise ValueError(f"Unsupported/unverified YX1F8F command: {command}")
    try:
        temperature = int(parts[1])
    except ValueError as exc:
        raise ValueError("Invalid temperature") from exc
    if not 60 <= temperature <= 90:
        raise ValueError("Temperature outside 60–90°F")
    # At 65°F, the genuine Medium frame is the more reliable reference.
    reference = f"cool_{temperature}_auto"
    raw, payload, pulses, offsets = _unpack(REFERENCES[reference])
    desired_low, desired_medium = FAN_BITS[parts[2]]
    mutable = bytearray(payload)
    for bit_index, bit_value in ((4, desired_low), (5, desired_medium)):
        pulse_index = 3 + 2 * bit_index
        start, end = offsets[pulse_index]
        # These fan bits are encoded as a one-byte space in verified captures.
        if end - start != 1:
            raise ValueError("Unexpected fan-bit pulse representation")
        original = pulses[pulse_index]
        # Preserve pulse duration when already correct; otherwise use the
        # observed short/long timings from this reference frame.
        if (original >= 35) != bool(bit_value):
            mutable[start] = 56 if bit_value else 20
    result = raw[:4] + bytes(mutable) + raw[4 + len(payload):]
    return base64.b64encode(result).decode("ascii")
