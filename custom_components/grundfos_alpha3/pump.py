"""One paired Bluetooth session per read or confirmed control operation."""
import asyncio
from dataclasses import dataclass
import logging
import math
import struct

from bleak import BleakClient, BleakError
from bleak_retry_connector import establish_connection
from homeassistant.components import bluetooth

from .protocol import CHARACTERISTIC, OBJECT, TYPE_HEADER, change_mode, operating_state, replies, request

_LOGGER = logging.getLogger(__name__)

POWER_OBJECT = bytes.fromhex("57 00 45")
HYDRAULIC_OBJECT = bytes.fromhex("5d 01 21")
HYDRAULIC_TYPE = bytes.fromhex("01 30 01 00 00 18")
ENERGY_OBJECT = bytes.fromhex("57 00 01")
ENERGY_TYPE = bytes.fromhex("00 e8 01 00 00 08")
CONTROL_MODES = {
    0: "Konstantdruck", 1: "Proportionaldruck", 2: "Konstante Kennlinie",
    13: "Heizkörper", 14: "Fußbodenheizung", 15: "Heizkörper und Fußbodenheizung",
}
REGISTER = bytes.fromhex("56 00 10")
REGISTER_TYPE = bytes.fromhex("01 2e 01 00 00 12")
POWER_TYPE = bytes.fromhex("01 00 01 00 00 25")
MIN_HEAD = 0.5
MAX_HEAD = 5.0
PA_PER_METER = 9806.65


class PumpError(Exception):
    """A connection or pump response could not be verified."""

    def __init__(self, message, *, reason="cannot_connect"):
        super().__init__(message)
        self.reason = reason


def head_value(state):
    if state[1] != 0 or state[2] not in (0, 1):
        return None
    meters = struct.unpack(">f", state[3:7])[0] / PA_PER_METER
    return meters if math.isfinite(meters) and meters > 0 else None


@dataclass(frozen=True)
class Snapshot:
    mode: int
    head: float | None
    watts: float | None
    flow: float | None
    measured_head: float | None
    rpm: float | None
    liquid_temperature: float | None
    current: float | None
    voltage: float | None
    shaft_power: float | None
    electronics_temperature: float | None
    motor_temperature: float | None
    running: bool | None
    energy: float | None
    alarm_code: int | None
    control_mode: str


def measurement(block, offset=0, *, factor=1.0, signed=False, fmt=">f"):
    if block is None:
        return None
    value = struct.unpack_from(fmt, block, offset)[0] * factor
    return value if math.isfinite(value) and (signed or value >= 0) else None


def alarm_value(frame):
    if len(frame) == 9 and frame[4:6] == bytes((5, 1)):
        return frame[6]
    return None


def typed_payload(frame, header):
    if (frame[0] == 0x24 and frame[4:13] == bytes((10, len(header) + 1 + header[-1], 0)) + header
            and len(frame) == 15 + header[-1]):
        return frame[13:-2]
    return None


class Session:
    def __init__(self, client):
        self.client = client
        self.queue = asyncio.Queue()
        self.buffer = bytearray()

    def notified(self, _characteristic, fragment):
        self.buffer.extend(fragment)
        for frame in replies(self.buffer):
            self.queue.put_nowait(frame)

    async def send(self, frame):
        await asyncio.sleep(0.16)
        for start in range(0, len(frame), 20):
            if start:
                await asyncio.sleep(0.02)
            await self.client.write_gatt_char(CHARACTERISTIC, frame[start:start + 20], response=False)

    async def read(self, obj, decode, *, apdu_class=10):
        # Drop earlier state echoes and propagate an outstanding negative acknowledgement.
        while not self.queue.empty():
            if self.queue.get_nowait()[0] == 0x25:
                raise PumpError("Die Pumpe hat eine Anfrage abgelehnt.")
        await self.send(request(obj, apdu_class=apdu_class))
        async with asyncio.timeout(4):
            while True:
                frame = await self.queue.get()
                if frame[0] == 0x25:
                    raise PumpError("Die Pumpe hat die Anfrage abgelehnt.")
                value = decode(frame)
                if value is not None:
                    return value

    async def read_optional(self, obj, header):
        try:
            return await self.read(obj, lambda f: typed_payload(f, header))
        except (PumpError, TimeoutError):
            return None

    async def write_setting(self, state, mode, head):
        if head is not None:
            current = head_value(state)
            if current is None:
                raise PumpError("Förderhöhe erfordert Normalbetrieb und Konstant- oder Proportionaldruck.")
            if abs(current - head) < 0.01:
                return state
        elif mode is None or mode == state[1]:
            return state

        register = None
        if head is not None:
            register = await self.read_optional(REGISTER, REGISTER_TYPE)
        before = state
        if head is not None:
            state = await self.read(OBJECT, operating_state)
            if state[:3] != before[:3]:
                raise PumpError("Die Regelungsart hat sich geändert.")
        # Claim remote control only for an explicit edit.
        await self.send(change_mode(state, state[1]))
        state = await self.read(OBJECT, operating_state)
        if head is None:
            await self.send(change_mode(state, mode))
        else:
            if state[:3] != before[:3] or head_value(state) is None:
                raise PumpError("Die Regelungsart hat sich geändert.")
            raw = struct.pack(">f", head * PA_PER_METER)
            await self.send(request(OBJECT + TYPE_HEADER + state[:3] + raw, write=True))
            # Some variants also expose a saved setpoint register. Preserve its limits.
            if register is not None and register[:2] == bytes.fromhex("00 04"):
                await self.send(request(REGISTER + REGISTER_TYPE + register[:2] + raw + register[6:], write=True))

        for _ in range(3):
            await asyncio.sleep(0.4)
            actual = await self.read(OBJECT, operating_state)
            if head is None and actual[1] == mode:
                return actual
            actual_head = head_value(actual)
            if head is not None and actual[:3] == state[:3] and actual_head is not None and abs(actual_head - head) < 0.01:
                return actual
        raise PumpError("Die Pumpe hat die Änderung nicht bestätigt. Bitte den Istwert prüfen.")

    async def initial_state(self):
        try:
            await self.client.start_notify(CHARACTERISTIC, self.notified)
        except (BleakError, TimeoutError, OSError, NotImplementedError) as err:
            raise PumpError(f"GENI-Benachrichtigungen: {err!r}", reason="notify_failed") from err
        try:
            return await self.read(OBJECT, operating_state)
        except (BleakError, TimeoutError, OSError, PumpError) as err:
            raise PumpError(f"Lesen des Betriebszustands: {err!r}", reason="state_read_failed") from err

    async def exchange(self, mode, head, *, setup_only=False):
        state = await self.initial_state()
        if setup_only:
            return

        state = await self.write_setting(state, mode, head)
        block = await self.read_optional(POWER_OBJECT, POWER_TYPE)
        hydraulic = await self.read_optional(HYDRAULIC_OBJECT, HYDRAULIC_TYPE)
        energy = await self.read_optional(ENERGY_OBJECT, ENERGY_TYPE)
        try:
            alarm = await self.read(bytes((0x4B,)), alarm_value, apdu_class=5)
        except (PumpError, TimeoutError):
            alarm = None
        return Snapshot(
            mode=state[1], head=head_value(state), watts=measurement(block, 12),
            flow=measurement(hydraulic, factor=3600),
            measured_head=measurement(hydraulic, 4, factor=1 / PA_PER_METER),
            rpm=measurement(block, 20),
            liquid_temperature=measurement(hydraulic, 16, signed=True),
            current=measurement(block, 8), voltage=measurement(block),
            shaft_power=measurement(block, 16),
            electronics_temperature=measurement(block, 28, signed=True),
            motor_temperature=measurement(block, 32, signed=True),
            running=bool(block[36]) if block is not None and block[36] in (0, 1) else None,
            energy=measurement(energy, fmt=">d", factor=1 / 3600000),
            alarm_code=alarm, control_mode=CONTROL_MODES.get(state[2], f"Code {state[2]}"),
        )


class Pump:
    def __init__(self, hass, address):
        self.hass = hass
        self.address = address
        self.lock = asyncio.Lock()

    async def exchange(self, mode=None, *, head=None, setup_only=False):
        if head is not None and (mode is not None or not MIN_HEAD <= head <= MAX_HEAD
                                 or abs(round(head, 1) - head) > 0.000001):
            raise PumpError("Förderhöhe in 0,1-m-Schritten zwischen 0,5 m und 5,0 m eingeben.")
        async with self.lock:
            device = bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True)
            if device is None:
                raise PumpError("Pumpe außer Reichweite oder Bluetooth-Stick nicht verfügbar.", reason="address_not_seen")
            stage = "connect_failed"
            try:
                async with asyncio.timeout(85):
                    client = await establish_connection(BleakClient, device, "Grundfos ALPHA3",
                                                        max_attempts=2, timeout=60)
                    try:
                        stage = "pair_failed"
                        await client.pair()
                        stage = "exchange_failed"
                        result = await Session(client).exchange(mode, head, setup_only=setup_only)
                    except BaseException:
                        # Keep the pairing/read error if cleanup also fails.
                        try:
                            await client.disconnect()
                        except (BleakError, TimeoutError, OSError, NotImplementedError):
                            _LOGGER.debug("Bluetooth cleanup failed", exc_info=True)
                        raise
                    stage = "disconnect_failed"
                    await client.disconnect()
                    return result
            except (BleakError, TimeoutError, OSError, NotImplementedError) as err:
                raise PumpError(f"{stage}: {err!r}", reason=stage) from err
