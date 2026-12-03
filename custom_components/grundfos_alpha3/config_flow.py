"""Find the pump on a connectable Bluetooth adapter before pairing."""
import logging
import re

try:
    import probatio as vol
except ImportError:  # Older Home Assistant releases use Voluptuous.
    import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth

from . import DOMAIN
from .pump import Pump, PumpError

_LOGGER = logging.getLogger(__name__)
GRUNDFOS_SERVICES = {
    "0000fe5d-0000-1000-8000-00805f9b34fb",
    "859cffd0-036e-432a-aa28-1a0085b87ba9",
}


def is_candidate(info):
    name = re.sub(r"[\s_-]", "", (info.name or "").lower())
    return ("alpha3" in name or "grundfos" in name
            or bool(GRUNDFOS_SERVICES.intersection(info.service_uuids))
            or bool(GRUNDFOS_SERVICES.intersection(info.service_data)))


class AlphaFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        address = ((user_input or {}).get("address") or "").strip().upper().replace("-", ":")
        scanners = bluetooth.async_scanner_count(self.hass, connectable=True)
        if not scanners:
            errors["base"] = "no_adapter"
        elif user_input is not None:
            if address and not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", address):
                errors["address"] = "invalid_address"
            else:
                await self._find_and_confirm(address, errors)
                if address and not errors:
                    return self.async_create_entry(title="Grundfos ALPHA3", data={})

        found = {info.address: info.name for info in
                 bluetooth.async_discovered_service_info(self.hass, connectable=True)
                 if is_candidate(info)}
        default = address or (next(iter(found)) if len(found) == 1 else "")
        schema = vol.Schema({vol.Optional("address", default=default): str})
        devices = ", ".join(f"{name} ({mac})" for mac, name in found.items())
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors,
                                    description_placeholders={"devices": devices or "–"})

    async def _find_and_confirm(self, address, errors):
        if not address or bluetooth.async_ble_device_from_address(self.hass, address, connectable=True) is None:
            matcher = {"connectable": True}
            if address:
                matcher["address"] = address
            try:
                await bluetooth.async_process_advertisements(
                    self.hass, lambda info: info.address == address if address else is_candidate(info),
                    matcher, bluetooth.BluetoothScanningMode.ACTIVE, 20,
                )
            except TimeoutError:
                errors["base"] = "address_not_seen" if address else "no_candidate"
                return
        if not address:
            return  # Show the scan results for the user to confirm before connecting.
        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()
        try:
            await Pump(self.hass, address).exchange(setup_only=True)
        except PumpError as err:
            _LOGGER.warning("ALPHA3 setup failed for %s: %s", address, err, exc_info=True)
            errors["base"] = err.reason
