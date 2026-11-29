"""Regression checks for the YX1F8F Broadlink pulse generator.

These checks verify logical encoding, not whether an air conditioner received IR.
"""
import base64
import importlib.util
import json
from pathlib import Path

import pytest

IR_PATH = Path(__file__).resolve().parents[1] / 'custom_components/frigidaire_yx1f8f/ir.py'
spec = importlib.util.spec_from_file_location('frigidaire_test_ir', IR_PATH)
ir = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(ir)


def bits(encoded):
    raw, payload, pulses, offsets = ir._unpack(encoded)
    assert raw[:2] == b'\x26\x00'
    assert len(pulses) == 280
    assert int.from_bytes(raw[2:4], 'little') == len(payload)
    return [p >= 35 for p in pulses]


@pytest.mark.parametrize('temp', range(60, 91))
@pytest.mark.parametrize('fan', ['auto', 'low', 'med', 'high'])
def test_eco_generates_only_fan_bit_edits(temp, fan):
    original = bits(ir.REFERENCES[f'eco_{temp}_low'])
    actual = bits(ir.generate(f'eco_{temp}_{fan}'))
    expected = original[:]
    expected[11], expected[13] = ir.FAN_BITS[fan]
    assert actual == expected


@pytest.mark.parametrize('temp', range(60, 91))
@pytest.mark.parametrize('fan', ['auto', 'low', 'med', 'high'])
def test_cool_generates_only_fan_bit_edits(temp, fan):
    if temp == 65 and fan in ("med", "high"):
        pytest.skip("Known malformed Broadlink reference capture")
    original = bits(ir.REFERENCES[f'cool_{temp}_auto'])
    actual = bits(ir.generate(f'cool_{temp}_{fan}'))
    expected = original[:]
    expected[11], expected[13] = ir.FAN_BITS[fan]
    assert actual == expected


def test_genuine_eco_auto_and_low_72_differ_only_in_fan_speed():
    auto = bits(ir.REFERENCES['eco_72_auto'])
    low = bits(ir.REFERENCES['eco_72_low'])
    differences = [i for i, (a, b) in enumerate(zip(auto, low)) if a != b]
    assert differences == [11]


def test_mode_delta_is_not_constant_across_temperatures():
    # This is why we base Eco generation on Eco/Low captures instead of Cool.
    differences = []
    for temp in (60, 61, 72, 73):
        cool = bits(ir.REFERENCES[f'cool_{temp}_auto'])
        eco = bits(ir.REFERENCES[f'eco_{temp}_low'])
        differences.append([i for i, (a, b) in enumerate(zip(cool, eco)) if a != b])
    assert differences == [
        [7, 11, 135, 137], [7, 11, 135],
        [7, 11, 135, 137], [7, 11, 135],
    ]


@pytest.mark.parametrize('command', ['eco_59_low', 'eco_91_low', 'fan_72_low', 'eco_72_ultra'])
def test_unsupported_commands_rejected(command):
    with pytest.raises(ValueError):
        ir.generate(command)


def test_power_off_still_returns_genuine_capture():
    assert ir.generate('power_off') == ir.REFERENCES['power_off']
