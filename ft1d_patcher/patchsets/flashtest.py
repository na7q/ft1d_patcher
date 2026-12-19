"""Harmless patches that prove the flashing path on a real radio, for all four firmwares.

Only the title of set-menu item 5 changes. The titles are a table of a 16-bit entry width (12)
and 13 entries of ASCII with bit 7 set; entry 4 is " 5 SCAN".
"""
from ..profiles import PROFILES
from ..registry import patch

ALL = [p.id for p in PROFILES]
WIDTH, ENTRIES = 12, 13
TEXT = 2 + 4 * WIDTH + 3          # offset of the 9 text bytes of entry 4


def hi(s):
    return bytes(ord(c) | 0x80 for c in s)


@patch("test1-text", ALL, description='text only: set-menu item 5 reads "SCAN TEST" instead of "SCAN"')
def test1(img):
    img.write(img.addr["menu_titles"] + TEXT, hi("SCAN TEST").hex(), expect=hi("SCAN     ").hex(), what="menu title")


@patch("test2-code", ALL, description='new code in free flash: set-menu item 5 reads "SCAN CODE"')
def test2(img):
    src, load = img.addr["menu_titles"], img.addr["menu_titles_load"]
    img.expect(src + TEXT, hi("SCAN     ").hex())
    table = bytearray(img.read(src, 2 + WIDTH * ENTRIES))
    table[TEXT:TEXT + 9] = hi("SCAN CODE")
    copy = img.alloc(lambda a: a.raw(table.hex()), "menu title table copy")
    # mov.l #table,er5  ->  jmp to new code that loads the copy's address and jumps back
    img.hook(load, "7a05%08x" % src, lambda a: (a.raw("7a05%08x" % copy), a.jmp(load + 6)))
