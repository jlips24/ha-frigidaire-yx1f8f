"""Assumed-state IR climate control for Frigidaire YX1F8F."""
import logging
from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.const import UnitOfTemperature, ATTR_ENTITY_ID
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util.unit_conversion import TemperatureConverter
from .const import CONF_REMOTE, CONF_SENSOR, CONF_DEVICE

_LOGGER = logging.getLogger(__name__)
from .ir import generate
FAN = {"auto": "auto", "low": "low", "medium": "med", "high": "high"}

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([FrigidaireClimate(entry)])

class FrigidaireClimate(ClimateEntity, RestoreEntity):
    _attr_has_entity_name = False
    _attr_name = "Frigidaire AC"
    _attr_temperature_unit = UnitOfTemperature.FAHRENHEIT
    _attr_min_temp = 60
    _attr_max_temp = 90
    _attr_target_temperature_step = 1
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.COOL]
    _attr_fan_modes = ["auto", "low", "medium", "high"]
    _attr_preset_modes = ["Eco", "Cool"]
    _attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE | ClimateEntityFeature.FAN_MODE | ClimateEntityFeature.PRESET_MODE | ClimateEntityFeature.TURN_ON | ClimateEntityFeature.TURN_OFF

    def __init__(self, entry):
        self._attr_unique_id = entry.entry_id
        self._attr_hvac_mode = HVACMode.OFF
        self._attr_target_temperature = 72
        self._attr_fan_mode = "auto"
        self._operating_mode = "eco"
        self._entry = entry
        self._sensor = entry.data.get(CONF_SENSOR)
        self._attr_extra_state_attributes = {"ir_operating_mode": "eco", "state_source": "assumed"}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        state = await self.async_get_last_state()
        if state:
            self._attr_hvac_mode = HVACMode.COOL if state.state == HVACMode.COOL else HVACMode.OFF
            try:
                temp = float(state.attributes.get("temperature", 72))
                if 60 <= temp <= 90: self._attr_target_temperature = temp
            except (TypeError, ValueError): pass
            fan = state.attributes.get("fan_mode", "auto")
            if fan in FAN: self._attr_fan_mode = fan
            mode = state.attributes.get("ir_operating_mode", "eco")
            self._operating_mode = mode if mode in ("eco", "cool") else "eco"
        if self._sensor:
            @callback
            def on_sensor_change(event):
                self.async_write_ha_state()
            self.async_on_remove(async_track_state_change_event(self.hass, [self._sensor], on_sensor_change))
        self._update_attrs()

    @property
    def preset_mode(self):
        return self._operating_mode.title()

    async def async_set_preset_mode(self, preset_mode):
        if self._attr_hvac_mode == HVACMode.OFF:
            raise ValueError("Turn on the AC before changing operating mode")
        if preset_mode not in self._attr_preset_modes:
            raise ValueError("Unsupported operating mode")
        mode = preset_mode.lower()
        if mode == self._operating_mode: return
        command = f"{mode}_{int(self._attr_target_temperature)}_{FAN[self._attr_fan_mode]}"
        await self._send(command)
        self._operating_mode = mode
        self._update_attrs()

    @property
    def current_temperature(self):
        if not self._sensor: return None
        state = self.hass.states.get(self._sensor)
        if state is None or state.state in ("unknown", "unavailable"): return None
        try:
            temp = float(state.state)
            unit = state.attributes.get("unit_of_measurement")
            if unit == UnitOfTemperature.CELSIUS:
                return TemperatureConverter.convert(temp, UnitOfTemperature.CELSIUS, UnitOfTemperature.FAHRENHEIT)
            return temp
        except (TypeError, ValueError): return None

    def _update_attrs(self):
        self._attr_extra_state_attributes = {"ir_operating_mode": self._operating_mode, "state_source": "assumed"}
        self.async_write_ha_state() if self.hass and self.entity_id else None

    async def _send(self, command):
        await self.hass.services.async_call("remote", "send_command", {
            ATTR_ENTITY_ID: self._entry.data[CONF_REMOTE],
            "device": self._entry.data[CONF_DEVICE],
            "command": "b64:" + generate(command),
        }, blocking=True)

    async def async_turn_on(self):
        if self._attr_hvac_mode != HVACMode.OFF: return
        # First settings transmission wakes the AC into Eco; no second transmission.
        await self._send("eco_72_auto")
        self._attr_hvac_mode = HVACMode.COOL
        self._attr_target_temperature = 72
        self._attr_fan_mode = "auto"
        self._operating_mode = "eco"
        self._update_attrs()

    async def async_turn_off(self):
        if self._attr_hvac_mode == HVACMode.OFF: return
        await self._send("power_off")
        self._attr_hvac_mode = HVACMode.OFF
        self._update_attrs()

    async def async_set_hvac_mode(self, hvac_mode):
        if hvac_mode == HVACMode.OFF:
            await self.async_turn_off()
        elif hvac_mode == HVACMode.COOL:
            if self._attr_hvac_mode == HVACMode.OFF: await self.async_turn_on()
        else:
            raise ValueError(f"Unsupported HVAC mode: {hvac_mode}")

    async def async_set_temperature(self, **kwargs):
        if self._attr_hvac_mode == HVACMode.OFF:
            raise ValueError("Turn on the AC before changing temperature")
        if "temperature" not in kwargs: return
        temp = float(kwargs["temperature"])
        if temp != int(temp) or not 60 <= temp <= 90:
            raise ValueError("Temperature must be an integer from 60 to 90°F")
        command = f"{self._operating_mode}_{int(temp)}_{FAN[self._attr_fan_mode]}"
        await self._send(command)
        self._attr_target_temperature = int(temp)
        self._update_attrs()

    async def async_set_fan_mode(self, fan_mode):
        if self._attr_hvac_mode == HVACMode.OFF:
            raise ValueError("Turn on the AC before changing fan speed")
        if fan_mode not in FAN: raise ValueError("Unsupported fan speed")
        command = f"{self._operating_mode}_{int(self._attr_target_temperature)}_{FAN[fan_mode]}"
        await self._send(command)
        self._attr_fan_mode = fan_mode
        self._update_attrs()
