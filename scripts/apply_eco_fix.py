"""Merge all 31 physical Eco/Low captures into the integration's references.

Run at repository root AFTER extracting the update archive there:
    python3 scripts/apply_eco_fix.py
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
reference_path = root / 'custom_components/frigidaire_yx1f8f/references.json'
manifest_path = root / 'custom_components/frigidaire_yx1f8f/manifest.json'
capture_path = root / 'protocol/eco_low_captures.json'

if not reference_path.exists() or not manifest_path.exists():
    raise SystemExit('Run from your existing ha-frigidaire-yx1f8f repository checkout')

references = json.loads(reference_path.read_text())
captures = json.loads(capture_path.read_text())
assert len(captures) == 31
assert all(f'eco_{t}_low' in captures for t in range(60, 91))

for key, value in captures.items():
    if key in references and references[key] != value:
        raise SystemExit(f'Existing capture differs for {key}; refusing overwrite')
references.update(captures)
reference_path.write_text(json.dumps(references, indent=2) + '\n')

manifest = json.loads(manifest_path.read_text())
manifest['version'] = '0.4.0'
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')

print(f'Merged {len(captures)} Eco/Low references, kept {len(references)} total references, bumped version to 0.4.0')
