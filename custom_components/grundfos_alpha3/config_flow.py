"""Set up a physically identified ALPHA3 by Bluetooth address."""
import re

try:
    import probatio as vol
except ImportError:  # Older Home Assistant releases use Voluptuous.
    import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth

from . import DOMAIN
from .pump import Pump, PumpError


class AlphaFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            address = user_input["address"].strip().upper().replace("-", ":")
            if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", address):
                errors["address"] = "invalid_address"
            else:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                try:
                    await Pump(self.hass, address).exchange()
                except PumpError:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(title="Grundfos ALPHA3", data={})

        found = [f"{info.name} ({info.address})" for info in
                 bluetooth.async_discovered_service_info(self.hass, connectable=True)
                 if "alpha3" in (info.name or "").lower().replace(" ", "")
                 or "0000fe5d-0000-1000-8000-00805f9b34fb" in info.service_uuids]
        schema = vol.Schema({vol.Required("address", default=(user_input or {}).get("address", "")): str})
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors,
                                    description_placeholders={"devices": ", ".join(found) or "–"})
