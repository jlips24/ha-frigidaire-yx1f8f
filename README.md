# Frigidaire YX1F8F IR

[![Validate](https://github.com/jlips24/ha-frigidaire-yx1f8f/actions/workflows/validate.yml/badge.svg)](https://github.com/jlips24/ha-frigidaire-yx1f8f/actions/workflows/validate.yml)

A custom Home Assistant climate integration for **Frigidaire YX1F8F air conditioners**, using a Broadlink-compatible infrared (IR) remote to provide thermostat-style controls.

The integration supports power, temperature, fan speed, and Eco/Cool operating modes directly from Home Assistant, without requiring individual IR commands to be learned.

**Current version:** 0.4.0

> **Experimental:** This integration uses one-way infrared communication. Home Assistant cannot verify the air conditioner's actual state, and not all generated IR command combinations have been physically tested.

## Features

- **Power control:** Turn the air conditioner on and off.
- **Temperature control:** Set temperatures from 60°F to 90°F in 1°F increments.
- **Operating modes:** Eco and Cool, exposed as climate presets.
- **Fan speeds:** Auto, Low, Medium, and High.
- **Optional temperature sensor:** Display the room temperature using an existing Home Assistant sensor.
- **State restoration:** Restore the last known climate state after Home Assistant restarts.
- **Broadlink integration:** Send commands through an existing Broadlink remote entity.
- **No command learning required:** IR references and command generation are included.

## Installation

### Install using HACS (recommended)

[![Open your Home Assistant instance and add this custom repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jlips24&repository=ha-frigidaire-yx1f8f&category=integration)

**Prerequisites:**

- Home Assistant with [HACS](https://www.hacs.xyz/) installed and configured.
- A Broadlink-compatible IR blaster configured in Home Assistant, such as the RM4 Mini.
- A Frigidaire YX1F8F air conditioner.

Click the **Add to Home Assistant** button above to open the HACS custom-repository flow.

Alternatively, add the repository manually:

1. Open **HACS** in Home Assistant.
2. Select the **three-dot menu → Custom repositories**.
3. Enter the repository URL:
   `https://github.com/jlips24/ha-frigidaire-yx1f8f`
4. Select **Integration** as the category.
5. Add the repository.
6. Find **Frigidaire YX1F8F IR** in HACS and select **Download**.
7. Restart Home Assistant.
8. Navigate to **Settings → Devices & services → Add integration**.
9. Search for **Frigidaire YX1F8F IR** and complete the configuration.

### Manual installation

1. Download or clone this repository.
2. Copy `custom_components/frigidaire_yx1f8f` into your Home Assistant `/config/custom_components/` directory.
3. Restart Home Assistant.
4. Navigate to **Settings → Devices & services → Add integration**.
5. Search for **Frigidaire YX1F8F IR** and complete the configuration.

### Configuration

During setup, you will be prompted for:

| Setting | Description |
|---|---|
| **Broadlink remote** | The Home Assistant remote entity used to transmit IR commands, such as `remote.living_room_rm4_mini`. |
| **Device namespace** | The device identifier passed to Broadlink's `remote.send_command` service. Defaults to `frigidaire_test`. |
| **Temperature sensor** | Optional Home Assistant sensor used to display the current room temperature. |

The device namespace does not require pre-learned commands. The integration generates or retrieves the necessary IR packets internally.

Once configured, a new climate entity will appear in Home Assistant. You can add it to a dashboard, use it in automations, or expose it through supported integrations such as HomeKit.

## Supported controls

| Feature | Supported values | Implementation |
|---|---|---|
| Power | On, Off | Recorded IR commands |
| Target temperature | 60–90°F | Temperature-specific references |
| Operating mode | Eco, Cool | Climate presets |
| Fan speed | Auto, Low, Medium, High | Recorded references and generated variants |
| Current room temperature | Optional | External sensor |
| State feedback | Assumed | No physical AC feedback |

### IR command coverage

The integration uses genuine captured IR signals as reference points and generates additional combinations where the protocol has been identified.

**Cool mode**

- Cool/Auto reference commands for 60–90°F.
- Direct fan-speed captures for selected temperatures.
- Other Cool fan-speed combinations generated from temperature-specific reference commands.

**Eco mode**

- Genuine Eco/Low reference commands for every temperature from 60–90°F.
- Genuine Eco/Auto reference at 72°F.
- Other Eco fan-speed combinations generated using the identified fan-speed bits.

**Power**

- Recorded Power Off command.
- Recorded Eco 72°F Auto command used for power-on.

Generated commands are not guaranteed to work on every unit or firmware revision. Some fan-speed combinations remain unverified on physical hardware.

## How it works

### Power behavior

When the air conditioner is off:

- Turning it on sends `eco_72_auto` exactly once.
- Home Assistant then assumes the unit is operating in Eco mode at 72°F with Auto fan speed.
- Temperature, fan-speed, and operating-mode changes are rejected until the unit is turned on.

When the air conditioner is on:

- Changing the temperature sends one complete IR command.
- Changing the fan speed sends one complete IR command.
- Switching between Eco and Cool sends one complete IR command.
- Turning the unit off sends `power_off` exactly once.

The integration does not send an additional command after power-on to restore previous settings.

### Eco and Cool modes

Home Assistant's climate HVAC mode `cool` represents the powered-on state.

The air conditioner's actual **Eco** and **Cool** operating modes are exposed as climate presets.

For example, the climate entity may report:

- HVAC mode: `cool`
- Preset: `Eco`
- Target temperature: `73°F`
- Fan speed: `low`

This represents an air conditioner that is powered on and operating in Eco mode.

### State restoration

The integration remembers its last reported state across Home Assistant restarts.

Restoring state does not transmit an IR command or automatically power on the air conditioner.

Because infrared communication is one-way, the restored state represents Home Assistant's last known settings, not necessarily the air conditioner's physical state.

### External temperature sensors

You can optionally select an existing Home Assistant temperature sensor during configuration.

The sensor provides the **current temperature** displayed by the climate entity.

It does not automatically regulate the air conditioner, change its setpoint, or provide closed-loop thermostat behavior.

## IR protocol and command generation

The integration sends Base64-encoded Broadlink IR packets through Home Assistant's `remote.send_command` service.

Its IR implementation is contained in:

- `custom_components/frigidaire_yx1f8f/ir.py` — Broadlink packet decoding and IR command generation.
- `custom_components/frigidaire_yx1f8f/references.json` — Recorded reference commands.
- `protocol/eco_low_captures.json` — Original Eco/Low captures across the 60–90°F range.

### Fan-speed generation

The IR generator starts with a temperature-specific recorded command for the selected operating mode.

It modifies the identified fan-speed bits while preserving the remaining packet data and timing.

For Cool mode, the base reference is `cool_<temperature>_auto`.

For Eco mode, the base reference is `eco_<temperature>_low`.

When an exact recorded command exists, the integration uses that reference directly instead of synthesizing a replacement.

This allows the integration to support a larger set of temperature and fan-speed combinations without storing an individual capture for every combination.

## Development

### Running tests

Install the development dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Run the IR test suite:

```bash
python3 -m pytest -q tests/test_ir.py
```

The tests cover IR command generation, temperature ranges, fan-speed bit modifications, and supported command formats.

Some known malformed direct-reference captures are currently skipped in the fan-generation tests. A passing test suite does not establish that every stored packet or generated command has been validated against physical hardware.

### Continuous integration

GitHub Actions runs automated checks on pushes and pull requests:

- **Python tests:** Execute the IR generation test suite.
- **HACS validation:** Check repository metadata and integration packaging requirements.

You can view the latest results in the [Actions tab](https://github.com/jlips24/ha-frigidaire-yx1f8f/actions).

## Known limitations

- **One-way communication:** Home Assistant cannot determine whether the AC actually received a command.
- **Assumed state:** Using the physical remote or another controller can cause Home Assistant to become out of sync with the AC.
- **Experimental IR generation:** Not every temperature, fan-speed, and operating-mode combination has been physically verified.
- **No Fan Only mode:** Fan Only operation is not currently implemented.
- **No closed-loop temperature control:** An external sensor provides temperature readings but does not automatically control the AC.
- **Eco/Cool representation:** Eco and Cool are exposed as climate presets rather than separate HVAC modes.
- **Known reference issues:** Certain previously recorded Cool fan-speed packets require further validation or recapture.

## Contributing

Contributions, bug reports, and additional verified IR recordings are welcome.

If you encounter an issue, please [open a GitHub issue](https://github.com/jlips24/ha-frigidaire-yx1f8f/issues) with the relevant Home Assistant version, Broadlink device model, AC behavior, and reproduction steps.

For IR-related issues, include the requested temperature, operating mode, fan speed, and whether the physical air conditioner responded correctly.

## Disclaimer

This project is an independent, community-developed Home Assistant integration.

It is not affiliated with, endorsed by, or supported by Frigidaire or Electrolux.

Use at your own risk, and verify operation on your air conditioner before relying on automations.
