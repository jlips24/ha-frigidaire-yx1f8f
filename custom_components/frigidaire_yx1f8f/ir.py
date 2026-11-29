"""Generate Frigidaire YX1F8F IR commands from temperature-specific Broadlink captures.

The 60–90°F Eco/Low and Cool/Auto captures preserve temperature/mode-specific
bits. Fan speed occupies space positions 11 (low) and 13 (medium) of the first
transmission; later transmissions must not be modified for fan speed.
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
            v = int.from_bytes(payload[i:i + 2], "big")
            i += 2
        pulses.append(v)
        offsets.append((start, i))
    return raw, payload, pulses, offsets


def _set_space(payload, pulses, offsets, pulse_index, value):
    """Change one fan bit without changing other pulse timings or packet size."""
    start, end = offsets[pulse_index]
    if end - start != 1:
        raise ValueError(f"Unexpected pulse width at {pulse_index}")
    if (pulses[pulse_index] >= 35) != bool(value):
        payload[start] = 56 if value else 20


def generate(command: str) -> str:
    """Return a Broadlink Base64 packet, requiring no learned remote commands.

    Exact recordings take precedence. Remaining Cool fan speeds are generated
    from same-temperature Cool/Auto; Eco fan speeds from Eco/Low. Critically,
    Eco cannot be derived reliably from Cool through a fixed mode-bit delta.
    """
    if command in REFERENCES:
        return REFERENCES[command]
    parts = command.split("_")
    if len(parts) != 3 or parts[0] not in ("cool", "eco") or parts[2] not in FAN_BITS:
        raise ValueError(f"Unsupported/unverified YX1F8F command: {command}")
    try:
        temperature = int(parts[1])
    except ValueError as exc:
        raise ValueError("Invalid temperature") from exc
    if not 60 <= temperature <= 90:
        raise ValueError("Temperature outside 60–90°F")

    reference = (
        f"eco_{temperature}_low" if parts[0] == "eco"
        else f"cool_{temperature}_auto"
    )
    raw, payload, pulses, offsets = _unpack(REFERENCES[reference])
    if len(pulses) != 280:
        raise ValueError("Unexpected YX1F8F frame layout")
    mutable = bytearray(payload)

    low, medium = FAN_BITS[parts[2]]
    _set_space(mutable, pulses, offsets, 11, low)
    _set_space(mutable, pulses, offsets, 13, medium)

    result = raw[:4] + bytes(mutable) + raw[4 + len(payload):]
    return base64.b64encode(result).decode("ascii")
