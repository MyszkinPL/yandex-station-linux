# SPDX-License-Identifier: GPL-2.0
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fdt


def _pad4(b):
    return b + b"\0" * ((-len(b)) % 4)


def make_dtb():
    strings = bytearray()

    def stroff(name):
        key = name.encode() + b"\0"
        off = strings.find(key)
        if off < 0:
            off = len(strings)
            strings.extend(key)
        return off

    st = bytearray()
    st += struct.pack(">I", 1) + _pad4(b"\0")  # root ""
    st += struct.pack(">I", 1) + _pad4(b"chosen\0")  # /chosen
    val = b"console=ttyS0"
    st += struct.pack(">III", 3, len(val), stroff("bootargs")) + _pad4(val)
    st += struct.pack(">I", 2)  # end /chosen
    st += struct.pack(">I", 2)  # end root
    st += struct.pack(">I", 9)  # end

    rsv = b"\0" * 16
    off_rsv = 40
    off_struct = off_rsv + len(rsv)
    off_strings = off_struct + len(st)
    total = off_strings + len(strings)
    hdr = struct.pack(
        ">10I",
        fdt.MAGIC,
        total,
        off_struct,
        off_strings,
        off_rsv,
        17,
        16,
        0,
        len(strings),
        len(st),
    )
    return hdr + rsv + bytes(st) + bytes(strings)


class TestFdt(unittest.TestCase):
    def test_get_existing(self):
        self.assertEqual(
            fdt.get_prop(make_dtb(), "/chosen", "bootargs"), b"console=ttyS0"
        )

    def test_set_new_and_replace(self):
        blob = fdt.set_props(
            make_dtb(),
            "/chosen",
            {
                "bootargs": b"quiet",
                "linux,initrd-start": struct.pack(">Q", 0x41000000),
            },
        )
        self.assertEqual(fdt.get_prop(blob, "/chosen", "bootargs"), b"quiet")
        self.assertEqual(
            fdt.get_prop(blob, "/chosen", "linux,initrd-start"),
            struct.pack(">Q", 0x41000000),
        )

    def test_missing_node(self):
        with self.assertRaises(KeyError):
            fdt.set_props(make_dtb(), "/nope", {"x": b"y"})


if __name__ == "__main__":
    unittest.main()
