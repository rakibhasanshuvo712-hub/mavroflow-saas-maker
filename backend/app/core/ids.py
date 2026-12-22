"""RFC 9562 UUIDv7 generator for time-ordered, non-enumerable primary keys."""

from __future__ import annotations

import os
import time
import uuid


def uuid7() -> uuid.UUID:
    """Generate a time-ordered UUIDv7 (RFC 9562) using only Python's standard library.

    Time-ordering prevents B-tree index fragmentation on PostgreSQL while avoiding
    predictable sequential ID enumeration across tenants.
    """
    timestamp_ms = time.time_ns() // 1_000_000
    rand_bytes = os.urandom(10)

    # 48-bit big-endian Unix epoch timestamp in milliseconds
    ts_bytes = timestamp_ms.to_bytes(6, byteorder="big")

    # 12-bit rand_a with version 7 (0b0111) in top 4 bits of byte 6
    b6 = (rand_bytes[0] & 0x0F) | 0x70
    b7 = rand_bytes[1]

    # 62-bit rand_b with RFC 4122/9562 variant (0b10) in top 2 bits of byte 8
    b8 = (rand_bytes[2] & 0x3F) | 0x80
    tail = rand_bytes[3:10]

    raw = ts_bytes + bytes([b6, b7, b8]) + tail
    return uuid.UUID(bytes=raw)
