"""Small GENIbus codec for the ALPHA3 operating-state object."""
import binascii

CHARACTERISTIC = "859cffd1-036e-432a-aa28-1a0085b87ba9"
CONTROL_ADDRESS = 0x20
ESPHOME_ADDRESS = 0xE7
OBJECT = bytes.fromhex("56 00 06")
# Type 0x012F, version 1, seven bytes of operating state.
TYPE_HEADER = bytes.fromhex("01 2f 01 00 00 07")
MODES = ("Normal", "Stopp", "Minimum", "Maximum")


def checksum(body: bytes) -> bytes:
    return (binascii.crc_hqx(body, 0xFFFF) ^ 0xFFFF).to_bytes(2, "big")


def request(payload: bytes, *, write: bool = False, apdu_class: int = 10, destination: int = CONTROL_ADDRESS) -> bytes:
    operation = (0x80 if write else 0) | len(payload)
    body = bytes((4 + len(payload), destination, 0xF8, apdu_class, operation)) + payload
    return b"\x27" + body + checksum(body)


def change_mode(state: bytes, mode: int, *, destination: int = CONTROL_ADDRESS) -> bytes:
    if len(state) != 7 or state[0] != 0 or state[1] >= len(MODES) or mode not in range(len(MODES)):
        raise ValueError("Unbekannte ALPHA3-Betriebsart")
    return request(OBJECT + TYPE_HEADER + bytes((0, mode)) + state[2:], write=True, destination=destination)


def replies(buffer: bytearray):
    """Extract complete, correctly addressed and checksummed replies across notifications."""
    while len(buffer) >= 2:
        if buffer[0] not in (0x24, 0x25) or buffer[1] < 2:
            del buffer[0]
            continue
        size = buffer[1] + 4
        if len(buffer) < size:
            return
        frame = bytes(buffer[:size])
        if checksum(frame[1:-2]) != frame[-2:]:
            del buffer[0]
            continue
        del buffer[:size]
        if frame[2] == 0xF8:
            yield frame


def operating_state(frame: bytes) -> bytes | None:
    if (len(frame) == 22 and frame[0] == 0x24 and frame[4:13] ==
            bytes((10, 14, 0)) + TYPE_HEADER and frame[13] == 0 and frame[14] < len(MODES)):
        return frame[13:-2]
    return None
