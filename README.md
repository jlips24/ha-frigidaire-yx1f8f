# Frigidaire YX1F8F IR — experimental v0.1.0

Home Assistant custom climate integration for Broadlink-compatible IR remotes. **Not a complete release**: the currently validated IR library is partial. Cool fan-speed commands are synthesized at runtime from recorded temperature references.

## Install

1. Copy `custom_components/frigidaire_yx1f8f` into your Home Assistant `/config/custom_components/` folder.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and search **Frigidaire YX1F8F IR**.
4. Select your `remote` entity (e.g. `remote.living_room_rm4_mini`), specify the Broadlink device namespace (`frigidaire_test` by default), and optionally select a room temperature sensor.
5. Add the new climate entity to your dashboard.

## Behavior

- When off, the integration rejects temperature/fan changes; power on sends the known `eco_72_auto` code once, then assumes Eco, 72°F, Auto.
- Off sends the verified `power_off` code once.
- While on, setpoint/fan changes send one complete IR command.
- It does **not** send a duplicate startup command or restore prior settings automatically.
- Power and mode are **assumed state**, not measured. External remote use can desynchronize them.
- HVAC mode `cool` means powered on. Eco/Cool is selectable as a **preset**; Cool fan-speed commands can be generated at any temperature in the 60–90°F reference set, but not all generated combinations have been physically tested.
- The climate UI may still show controls while off, but integration methods reject changes.

## Supported IR codes

- Cool/Auto 60–90°F (captured and/or user-tested synthesized codes).
- Cool Low/Medium/High at 60, 65, and 72°F; Cool Low at 74°F.
- Eco 72°F Auto, and Power Off.
- Cool fan variants are generated on demand from temperature-specific reference frames. Eco beyond 72°F Auto and Fan Only remain intentionally unsupported. A complete fan/mode library and Fan Only mode remain future work.

## Generation details

`ir.py` decodes the Broadlink packet, changes the two established Cool fan bits, preserves all other bytes and packet timing, and returns a fresh Base64 command. `references.json` contains recorded Cool/Auto temperature frames, verified 65°F fan-speed references, Eco 72°F Auto, and Power Off. No commands need to be learned or installed on the Broadlink integration. The configured device name is only a namespace argument for `remote.send_command`.

Generated Cool fan combinations outside the tested temperatures (60, 65, 72, 74°F) remain experimental.

## Limitations

The standard Home Assistant climate entity doesn't expose a native Eco mode distinct from Cool for every integration. Eco and Cool are represented as presets, but Eco currently has only the validated 72°F Auto command. This v0.1.0 focuses on safe IR transmission, configuration, and assumed-state persistence. Test on your own unit before relying on automations. This is not an official Frigidaire integration.

This project is an independent, community-developed Home Assistant integration. It is not affiliated with, endorsed by, or supported by Frigidaire or Electrolux.
