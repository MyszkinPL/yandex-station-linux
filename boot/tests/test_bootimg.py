# SPDX-License-Identifier: GPL-2.0
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bootimg


def make_header(**over):
    h = dict(
        kernel=b"K" * 100,
        ramdisk=b"R" * 50,
        second=b"",
        kernel_addr=0x40080000,
        ramdisk_addr=0x4E400800,
        second_addr=0,
        tags_addr=0x40000100,
        page_size=2048,
        hdr_version=0,
        os_version=0,
        name=b"",
        cmdline=b"",
        extra=b"",
    )
    h.update(over)
    return h


class TestBootimg(unittest.TestCase):
    def test_roundtrip(self):
        h = make_header(second=b"S" * 10)
        p = bootimg.parse(bootimg.build(h))
        self.assertEqual(p["kernel"], h["kernel"])
        self.assertEqual(p["ramdisk"], h["ramdisk"])
        self.assertEqual(p["second"], h["second"])
        self.assertEqual(p["kernel_addr"], h["kernel_addr"])
        self.assertEqual(p["ramdisk_addr"], h["ramdisk_addr"])

    def test_page_aligned(self):
        out = bootimg.build(make_header())
        self.assertEqual(len(out) % 2048, 0)

    def test_id_is_32_bytes(self):
        p = bootimg.parse(bootimg.build(make_header()))
        self.assertEqual(len(p["id"]), 32)


if __name__ == "__main__":
    unittest.main()
