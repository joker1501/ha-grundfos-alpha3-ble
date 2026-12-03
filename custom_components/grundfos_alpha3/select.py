"""Expose the operating mode returned by the pump."""
from homeassistant.components.select import SelectEntity
from .entity import PumpEntity
from .protocol import MODES


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([OperatingMode(entry, "operating_mode")])


class OperatingMode(PumpEntity, SelectEntity):
    _attr_has_entity_name = True
    _attr_name = "Betriebsart"
    _attr_options = list(MODES)
    _attr_icon = "mdi:pump"

    @property
    def available(self):
        return super().available and self.coordinator.data.mode is not None

    @property
    def current_option(self):
        snapshot = self.coordinator.data
        return MODES[snapshot.mode] if snapshot is not None and snapshot.mode is not None else None

    async def async_select_option(self, option):
        await self.coordinator.apply(mode=MODES.index(option))
