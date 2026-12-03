# SPDX-License-Identifier: GPL-2.0
import os
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BOOT = os.path.dirname(HERE)
sys.path.insert(0, BOOT)
import bootimg
import cpio
import fdt
import pack

PACK = os.path.join(BOOT, "pack.py")
MARKER = b"STATIONSHIMLIT01"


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
    st += struct.pack(">I", 1) + _pad4(b"\0")
    st += struct.pack(">I", 1) + _pad4(b"chosen\0")
    val = b"console=ttyS0"
    st += struct.pack(">III", 3, len(val), stroff("bootargs")) + _pad4(val)
    st += struct.pack(">I", 2)
    st += struct.pack(">I", 2)
    st += struct.pack(">I", 9)
    rsv = b"\0" * 16
    off_rsv, off_struct = 40, 56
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


def make_shim():
    shim = bytearray(0x10000)
    shim[0x38:0x3C] = b"ARM\x64"
    lit = 0x100
    shim[lit : lit + len(MARKER)] = MARKER
    p = lit + len(MARKER)
    struct.pack_into("<Q", shim, p + 8, 0x180000)  # image_off
    struct.pack_into("<Q", shim, p + 24, 0)  # slot
    return shim


def make_image():
    img = bytearray(0x1000)
    img[0x38:0x3C] = b"ARM\x64"
    struct.pack_into("<Q", img, 0x10, len(img))  # image_size
    return img


class TestCpioFromList(unittest.TestCase):
    def test_list(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "src")
            os.makedirs(os.path.join(src, "sub"))
            with open(os.path.join(src, "a.txt"), "w") as f:
                f.write("A")
            with open(os.path.join(src, "sub", "b.txt"), "w") as f:
                f.write("B")
            lst = os.path.join(d, "list")
            with open(lst, "w") as f:
                f.write("dir /dev 0755\n")
                f.write("file /a.txt ${SRC}/a.txt 0644\n")
                f.write("slink /link /a.txt 0777\n")
                f.write("nod /null 0666 0 0 c 1 3\n")
                f.write("tree /opt src\n")
            defs = {"SRC": src}
            entries = {e[0]: e for e in cpio.read(pack.cpio_from_list(lst, defs))}
            self.assertIn("dev", entries)
            self.assertEqual(entries["a.txt"][2], b"A")
            self.assertEqual(entries["link"][2], b"/a.txt")
            self.assertEqual(entries["null"][1], 0o020000 | 0o666)
            self.assertIn("opt/a.txt", entries)
            self.assertIn("opt/sub/b.txt", entries)


class TestPackIntegration(unittest.TestCase):
    def test_pack(self):
        with tempfile.TemporaryDirectory() as d:
            shim = os.path.join(d, "shim.bin")
            img = os.path.join(d, "Image")
            dtb = os.path.join(d, "station.dtb")
            lst = os.path.join(d, "initramfs.list")
            out = os.path.join(d, "recovery.img")
            with open(shim, "wb") as f:
                f.write(make_shim())
            with open(img, "wb") as f:
                f.write(make_image())
            with open(dtb, "wb") as f:
                f.write(make_dtb())
            with open(os.path.join(d, "src.txt"), "w") as f:
                f.write("hi")
            with open(lst, "w") as f:
                f.write("dir /bin 0755\n")
                f.write("file /hello src.txt 0644\n")
            r = subprocess.run(
                [
                    sys.executable,
                    PACK,
                    "--shim",
                    shim,
                    "--image",
                    img,
                    "--dtb",
                    dtb,
                    "--initramfs",
                    lst,
                    "-o",
                    out,
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(out, "rb") as f:
                p = bootimg.parse(f.read())
            pay = p["kernel"]
            self.assertIsNotNone(
                fdt.get_prop(pay[0x10000:], "/chosen", "linux,initrd-start")
            )


if __name__ == "__main__":
    unittest.main()
