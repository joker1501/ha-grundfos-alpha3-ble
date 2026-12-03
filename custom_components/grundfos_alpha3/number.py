"""Set the head of the active manual pressure curve."""
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfLength

from .entity import PumpEntity
from .pump import MIN_HEAD, MAX_HEAD


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([HeadSetpoint(entry, "head_setpoint")])


class HeadSetpoint(PumpEntity, NumberEntity):
    _attr_name = "Soll-Förderhöhe"
    _attr_native_unit_of_measurement = UnitOfLength.METERS
    _attr_native_min_value = MIN_HEAD
    _attr_native_max_value = MAX_HEAD
    _attr_native_step = 0.1
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:gauge"

    @property
    def available(self):
        return super().available and self.coordinator.data.head is not None

    @property
    def native_value(self):
        head = getattr(self.coordinator.data, "head", None)
        return None if head is None else round(head, 1)

    async def async_set_native_value(self, value):
        await self.coordinator.apply(head=value)
