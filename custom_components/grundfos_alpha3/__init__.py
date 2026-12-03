"""Local Bluetooth control of a Grundfos ALPHA3."""
from datetime import timedelta
import logging

from homeassistant.const import Platform
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .pump import Pump, PumpError

DOMAIN = "grundfos_alpha3"
PLATFORMS = [Platform.SELECT, Platform.NUMBER, Platform.SENSOR, Platform.BINARY_SENSOR]


class AlphaCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, logging.getLogger(__name__), name="Grundfos ALPHA3",
                         config_entry=entry, update_interval=timedelta(seconds=60))
        self.pump = Pump(hass, entry.unique_id)

    async def apply(self, **setting):
        try:
            confirmed = await self.pump.exchange(**setting)
        except PumpError as err:
            self.async_set_update_error(err)
            raise HomeAssistantError(str(err)) from err
        self.async_set_updated_data(confirmed)

    async def _async_update_data(self):
        try:
            return await self.pump.exchange()
        except PumpError as err:
            raise UpdateFailed(f"ALPHA3-Abfrage ({err.reason}): {err}") from err


async def async_setup_entry(hass, entry):
    coordinator = AlphaCoordinator(hass, entry)
    # Register known entities even when the pump is temporarily out of range.
    # The first entity listener starts the regular 60-second polling cycle.
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
