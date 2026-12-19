"""Run:  python3 -m unittest -v        (no firmware needed)

To also test against real updaters, put the four official exes in one folder and set FT1D_EXES to it.
"""
import glob, os, struct, unittest

from ft1d_patcher import cipher, cli, pe, profiles, registry
from ft1d_patcher.image import Image

DIR = os.environ.get("FT1D_EXES")


def trailer(model, region, version):
    return (struct.pack("<II", 0x100000, 0) + model.encode().ljust(25, b"\0") + region.encode().ljust(11, b"\0")
            + version.encode().ljust(16, b"\0")).ljust(pe.TRAILER, b"\0")


class NoFirmware(unittest.TestCase):
    def test_cipher_roundtrip(self):
        data = bytes(range(256)) * 2
        self.assertEqual(cipher.decrypt(cipher.encrypt(data, "20170908081134"), "20170908081134"), data)

    def test_each_profile_matches_only_itself(self):
        for p in profiles.PROFILES:
            self.assertIs(profiles.match(trailer(p.model, p.region, p.version)), p)
        self.assertIsNone(profiles.match(trailer("FT1XDR", "USA", "12.07")))
        self.assertIsNone(profiles.match(trailer("FT1DR", "JPN", "3.01")))

    def test_every_profile_has_the_test_patches(self):
        for p in profiles.PROFILES:
            self.assertEqual(len(registry.resolve(p.id, ["test1-text", "test2-code"])), 2)

    def test_refuses_wrong_bytes_and_used_flash(self):
        im = Image(b"\0" * 64 + b"\xff" * 64, 64)
        with self.assertRaises(ValueError):
            im.write(0, "01", expect="02")
        im.cursor = 0
        with self.assertRaises(ValueError):
            im.alloc(lambda a: a.rts())


@unittest.skipUnless(DIR, "set FT1D_EXES")
class RealUpdaters(unittest.TestCase):
    def test_all(self):
        seen = set()
        for path in sorted(glob.glob(os.path.join(DIR, "*.exe"))):
            with self.subTest(os.path.basename(path)):
                exe, off, blob, key, prof = cli.load(path)
                self.assertIsNotNone(prof)
                seen.add(prof.id)
                img = cli.verified_image(blob, key, prof)
                self.assertEqual(cipher.encrypt(img, key), blob[4:4 + 0x100000])
                free, t, load = prof.free_start, prof.addr["menu_titles"], prof.addr["menu_titles_load"]
                self.assertEqual(img[free:], b"\xff" * (0x100000 - free))
                want = {"test1-text": [(t + 58, t + 62)], "test2-code": [(load, load + 6), (free, free + 168)]}
                for name, ok in want.items():
                    im = Image(img, free, prof.addr)
                    for p in registry.resolve(prof.id, [name]):
                        p.fn(im)
                    got = im.changed_runs()
                    self.assertTrue(got)
                    self.assertTrue(all(any(a <= s and e <= b for a, b in ok) for s, e in got), (name, got))
        self.assertEqual(seen, {p.id for p in profiles.PROFILES})


if __name__ == "__main__":
    unittest.main()
