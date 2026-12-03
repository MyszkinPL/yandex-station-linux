# SPDX-License-Identifier: GPL-2.0
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cpio


class TestCpio(unittest.TestCase):
    def test_entry_roundtrip(self):
        raw = cpio.entry("dir/file", 0o100644, b"hello", ino=5)
        self.assertTrue(raw.startswith(b"070701"))
        entries = cpio.read(cpio.finish(raw))
        self.assertEqual(len(entries), 1)
        name, mode, data, _ = entries[0]
        self.assertEqual(name, "dir/file")
        self.assertEqual(mode, 0o100644)
        self.assertEqual(data, b"hello")

    def test_finish_pads_to_512(self):
        out = cpio.finish(cpio.entry("a", 0o100644, b"x"))
        self.assertEqual(len(out) % 512, 0)

    def test_read_stops_at_trailer(self):
        body = cpio.entry("a", 0o100644, b"1") + cpio.entry("b", 0o100644, b"2")
        entries = cpio.read(cpio.finish(body))
        self.assertEqual([e[0] for e in entries], ["a", "b"])

    def test_empty(self):
        self.assertEqual(cpio.read(cpio.finish(b"")), [])


if __name__ == "__main__":
    unittest.main()
