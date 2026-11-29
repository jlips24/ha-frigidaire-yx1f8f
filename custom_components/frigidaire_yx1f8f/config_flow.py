"""Configuration flow for Frigidaire YX1F8F."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN, CONF_REMOTE, CONF_SENSOR, CONF_DEVICE

class FrigidaireConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_REMOTE] + ":" + user_input[CONF_DEVICE])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="Frigidaire YX1F8F", data=user_input)
        schema = vol.Schema({
            vol.Required(CONF_REMOTE): selector.EntitySelector(selector.EntitySelectorConfig(domain="remote")),
            vol.Required(CONF_DEVICE, default="frigidaire_test"): str,
            vol.Optional(CONF_SENSOR): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
        })
        return self.async_show_form(step_id="user", data_schema=schema)
