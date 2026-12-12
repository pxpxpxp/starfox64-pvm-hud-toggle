from __future__ import annotations

import hashlib
from pathlib import Path
import struct
import zlib


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_u32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def cic_checksums(data: bytes, cic: int) -> tuple[int, int]:
    seed = {6102: 0xF8CA4DDC, 6105: 0xDF26F436}[cic]
    mask = 0xFFFFFFFF
    total = carry = xor = rotate_total = rotate_xor = mix = seed
    for index, (word,) in enumerate(struct.iter_unpack(">I", memoryview(data)[0x1000:0x101000])):
        next_total = (total + word) & mask
        carry += next_total < total
        total = next_total
        xor ^= word
        by = word & 31
        rotated = ((word << by) | (word >> (32 - by))) & mask
        rotate_total = (rotate_total + rotated) & mask
        rotate_xor ^= (total ^ word) if rotate_xor < word else rotated
        mixed = read_u32(data, 0x750 + (index * 4 & 0xFF)) if cic == 6105 else rotate_total
        mix = (mix + (word ^ mixed)) & mask
    return total ^ carry ^ xor, rotate_total ^ rotate_xor ^ mix


def set_rom_checksum(edited: bytearray, original: bytes, cic: int) -> None:
    if edited[:0x10] != original[:0x10] or edited[0x18:0x1000] != original[0x18:0x1000]:
        raise ValueError("Unexpected ROM header or IPL3 mutation")
    if cic_checksums(original, cic) != struct.unpack_from(">II", original, 0x10):
        raise ValueError("Original CIC checksum mismatch")
    struct.pack_into(">II", edited, 0x10, *cic_checksums(edited, cic))


def write_checked(data: bytearray, offset: int, before: bytes, after: bytes) -> None:
    if len(before) != len(after) or data[offset:offset + len(before)] != before:
        raise ValueError(f"Unexpected bytes at ROM offset {offset:#x}")
    data[offset:offset + len(after)] = after


def read_bps(source: bytes, patch: bytes) -> bytes:
    if not patch.startswith(b"BPS1") or len(patch) < 19:
        raise ValueError("Invalid BPS header")
    end = len(patch) - 12
    source_crc, target_crc, patch_crc = struct.unpack_from("<III", patch, end)
    if source_crc != zlib.crc32(source) or patch_crc != zlib.crc32(patch[:-4]):
        raise ValueError("BPS source or patch CRC mismatch")
    cursor = 4

    def number() -> int:
        nonlocal cursor
        result, shift = 0, 1
        while cursor < end:
            value = patch[cursor]
            cursor += 1
            result += (value & 127) * shift
            if value & 128:
                return result
            shift <<= 7
            result += shift
        raise ValueError("Truncated BPS number")

    if number() != len(source):
        raise ValueError("BPS input length mismatch")
    size, metadata = number(), number()
    cursor += metadata
    output = bytearray()
    read_pos = write_pos = 0
    while len(output) < size:
        word = number()
        mode, length = word & 3, (word >> 2) + 1
        if len(output) + length > size:
            raise ValueError("BPS command writes past target end")
        if mode == 0:
            end_pos = len(output) + length
            if end_pos > len(source):
                raise ValueError("BPS source read out of range")
            output.extend(source[len(output):end_pos])
        elif mode == 1:
            if cursor + length > end:
                raise ValueError("BPS literal out of range")
            output.extend(patch[cursor:cursor + length])
            cursor += length
        else:
            encoded = number()
            delta = -(encoded >> 1) if encoded & 1 else encoded >> 1
            if mode == 2:
                read_pos += delta
                if read_pos < 0 or read_pos + length > len(source):
                    raise ValueError("BPS source copy out of range")
                output.extend(source[read_pos:read_pos + length])
                read_pos += length
            else:
                write_pos += delta
                if write_pos < 0 or write_pos >= len(output):
                    raise ValueError("BPS target copy out of range")
                for _ in range(length):
                    output.append(output[write_pos])
                    write_pos += 1
    if cursor != end or zlib.crc32(output) != target_crc:
        raise ValueError("BPS target CRC or length mismatch")
    return bytes(output)


def _number(value: int) -> bytes:
    output = bytearray()
    while value >= 128:
        output.append(value & 127)
        value = (value >> 7) - 1
    output.append(value | 128)
    return bytes(output)


def encode_bps(source: bytes, target: bytes, description: str) -> bytes:
    target = bytes(target)
    metadata = description.encode()
    out = bytearray(b"BPS1" + _number(len(source)) + _number(len(target)) + _number(len(metadata)) + metadata)
    index = {}
    anchor = 24
    for offset in range(0, len(source) - anchor + 1, anchor):
        index.setdefault(source[offset:offset + anchor], offset)
    pos = literal = relative = 0
    while pos < len(target):
        key = target[pos:pos + anchor]
        start = pos if source[pos:pos + anchor] == key else index.get(key)
        if start is None:
            pos += 1
            continue
        if pos > literal:
            out += _number(((pos - literal - 1) << 2) | 1) + target[literal:pos]
        size = len(key)
        max_size = min(len(target) - pos, len(source) - start)
        while size + 4096 <= max_size and target[pos + size:pos + size + 4096] == source[start + size:start + size + 4096]:
            size += 4096
        while size < max_size and target[pos + size] == source[start + size]:
            size += 1
        if start == pos:
            out += _number((size - 1) << 2)
        else:
            delta = start - relative
            out += _number(((size - 1) << 2) | 2) + _number((abs(delta) << 1) | (delta < 0))
            relative = start + size
        pos += size
        literal = pos
    if literal < len(target):
        out += _number(((len(target) - literal - 1) << 2) | 1) + target[literal:]
    out += struct.pack("<II", zlib.crc32(source), zlib.crc32(target))
    out += struct.pack("<I", zlib.crc32(out))
    patch = bytes(out)
    if read_bps(source, patch) != target:
        raise ValueError("Generated BPS failed round-trip verification")
    return patch


def verify_diff(data: bytes, original: bytes, allowed: list[tuple[int, int]]) -> None:
    if len(data) != len(original):
        raise ValueError("Unexpected ROM size change")
    start = 0
    for lo, hi in sorted([*allowed, (0x10, 0x18)]):
        if lo < start or hi < lo or data[start:lo] != original[start:lo]:
            raise ValueError(f"Unexpected ROM changes before {lo:#x}")
        start = hi
    if data[start:] != original[start:]:
        raise ValueError("Unexpected ROM changes after final allowed range")
