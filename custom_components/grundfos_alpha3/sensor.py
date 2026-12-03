"""Hydraulic and electrical measurements from the pump."""
from homeassistant.components.sensor import SensorDeviceClass as Class, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory

from .entity import PumpEntity

# The original power entity keeps its registry key across upgrades.
SENSORS = (
    ("power", "watts", "Leistungsaufnahme", "W", Class.POWER, 1),
    ("flow", "flow", "Volumenstrom", "m³/h", Class.VOLUME_FLOW_RATE, 2),
    ("measured_head", "measured_head", "Ist-Förderhöhe", "m", None, 2),
    ("rpm", "rpm", "Drehzahl", "rpm", None, 0),
    ("liquid_temperature", "liquid_temperature", "Geschätzte Medientemperatur", "°C", Class.TEMPERATURE, 1),
    ("energy", "energy", "Energiezähler", "kWh", Class.ENERGY, 2),
    ("control_mode", "control_mode", "Regelungsart", None, None, None),
    ("alarm_code", "alarm_code", "Alarmcode", None, None, None),
    ("voltage", "voltage", "Netzspannung", "V", Class.VOLTAGE, 1),
    ("current", "current", "Motorstrom", "A", Class.CURRENT, 2),
    ("shaft_power", "shaft_power", "Wellenleistung", "W", Class.POWER, 1),
    ("electronics_temperature", "electronics_temperature", "Elektroniktemperatur", "°C", Class.TEMPERATURE, 1),
    ("motor_temperature", "motor_temperature", "Motortemperatur", "°C", Class.TEMPERATURE, 1),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(PumpSensor(entry, *spec) for spec in SENSORS)


class PumpSensor(PumpEntity, SensorEntity):
    def __init__(self, entry, key, field, name, unit, device_class, precision):
        super().__init__(entry, key)
        self.field = field
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._attr_suggested_display_precision = precision
        if unit is not None:
            self._attr_state_class = (SensorStateClass.TOTAL_INCREASING if key == "energy"
                                      else SensorStateClass.MEASUREMENT)
        if key in {"voltage", "current", "shaft_power", "motor_temperature", "electronics_temperature", "alarm_code"}:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return getattr(self.coordinator.data, self.field, None)
