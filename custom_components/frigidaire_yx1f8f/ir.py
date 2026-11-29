"""YX1F8F Broadlink IR frame generation from captured reference signals.

Cool fan-speed bits and the Eco mode delta are inferred from genuine
Cool/Eco captures. Fan Only is not yet established.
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


def _set_space(payload, pulses, offsets, pulse_index, value):
    """Set a logical bit without changing packet lengths or other timings."""
    start, end = offsets[pulse_index]
    if end - start != 1:
        raise ValueError(f"Unexpected pulse width at {pulse_index}")
    if (pulses[pulse_index] >= 35) != bool(value):
        payload[start] = 56 if value else 20


def generate(command: str) -> str:
    """Build a Broadlink packet from a captured temperature reference."""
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

    # Preserve the captured temperature encoding; it is not a simple counter.
    # At 65°F, the genuine medium capture is the reliable source for fan edits.
    reference = f"cool_{temperature}_auto"
    raw, payload, pulses, offsets = _unpack(REFERENCES[reference])
    if len(pulses) != 280:
        raise ValueError("Unexpected YX1F8F frame layout")
    mutable = bytearray(payload)

    # Four consecutive frames: two command frames, repeated once.
    # Cool vs Eco 72°F Auto genuine captures differ at space indices
    # 7, 135, 137 and again at 147, 275, 277. These encode the mode
    # and its auxiliary bits; all three must be changed together.
    if parts[0] == "eco":
        for offset in (0, 140):
            _set_space(mutable, pulses, offsets, 7 + offset, 1)
            _set_space(mutable, pulses, offsets, 135 + offset, 0)
            _set_space(mutable, pulses, offsets, 137 + offset, 0)

    low, medium = FAN_BITS[parts[2]]
    for offset in (0, 140):
        _set_space(mutable, pulses, offsets, 11 + offset, low)
        _set_space(mutable, pulses, offsets, 13 + offset, medium)

    result = raw[:4] + bytes(mutable) + raw[4 + len(payload):]
    return base64.b64encode(result).decode("ascii")
