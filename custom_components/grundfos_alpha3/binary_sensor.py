"""Actual motor status from electrical telemetry."""
from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .entity import PumpEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([MotorRunning(entry, "motor_running")])


class MotorRunning(PumpEntity, BinarySensorEntity):
    _attr_name = "Motor läuft"
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    @property
    def is_on(self):
        return getattr(self.coordinator.data, "running", None)
