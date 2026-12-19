# ft1d-patcher

Unpack, patch and repack the **MAIN firmware inside Yaesu FT1DR/DE and FT1XDR/DE updater exes**.

> **Unofficial, use at your own risk.** A bad firmware can leave a radio unusable. This repo contains no Yaesu
> firmware: you supply your own official updater, which the tool modifies. Patched exes keep Yaesu's original
> (now invalid) code signature if there was one, so Windows may warn.

**Status: no patched build has been confirmed on a radio yet.** The included patches are harmless flash tests.

| radio | region | MAIN version | updater |
|---|---|---|---|
| FT1XDR | USA | 13.01 | `FT1XD_ver1301(USA).exe` |
| FT1XDR/DE | EXP | 13.01 | `FT1XD_ver1301(EXP).exe` |
| FT1DR | USA | 3.01 | `FT1D_ver301(USA).exe` |
| FT1DR/DE | EXP | 3.01 | `FT1D_ver301(EXP).exe` |

The updaters are in `FT1D_Firmware_Update_0908.zip` and `FT1XD_Firmware_Update_0908.zip` on Yaesu's FT1DR/XDR page.

**FT1D and FT1XD firmware are not interchangeable, and neither are USA and EXP.** Only flash a build made from the
updater for your exact radio. The tool identifies the updater you give it, but it cannot see your radio.

## Use

Requires Python 3.8+, no packages. On Windows use `py` instead of `python3`.

```
python3 -m ft1d_patcher list
python3 -m ft1d_patcher info  "FT1XD_ver1301(USA).exe"
python3 -m ft1d_patcher patch "FT1XD_ver1301(USA).exe" --apply test1-text -o FT1XD_USA_test1.exe
```

| patch | effect |
|---|---|
| `test1-text` | set-menu item 5 reads "SCAN TEST": proves a modified image flashes and boots |
| `test2-code` | set-menu item 5 reads "SCAN CODE": proves new code runs from empty flash |

Apply one or the other, not both. A run takes about a minute (pure-Python cipher). The tool checks that the input is
the exact expected firmware (SHA-256 of the decrypted image), that every patched location holds the expected
original bytes, that edits don't overlap, and that the result decrypts back to the patched image.

## Flashing

1. Make sure the radio already runs the MAIN version in the table. If not, flash the stock updater first.
2. Back up memories and settings to microSD: **every MAIN update resets the radio**.
3. Keep the stock updater for recovery.
4. Run the patched exe exactly like the official one (SCU-19 cable, AC adapter, battery out, program switch under
   the rubber cap moved up). Do not interrupt it.
5. Move the switch back down, power on and enter your callsign.

If the radio does not start normally, put the switch back up and flash the stock updater.
Do not connect Renesas' own flash tool to look around: connecting is reported to erase the chip.

## Commands

| command | purpose |
|---|---|
| `info EXE` | firmware resource, key, detected profile |
| `dump EXE out.bin` | decrypt the 1 MiB image (flash address = file offset) |
| `patch EXE --apply NAME... [--patch-file my.py] [-o out.exe]` | apply patches, write a new exe |
| `pack EXE image.bin -o out.exe` | encrypt **any** 1 MiB image into a copy of the updater (no safety checks) |
| `disasm image.bin START END` | H8SX disassembly (hex addresses) |
| `list` | available patches |
| `python3 tools/trace.py image.bin listing.txt` | trace all code, write an annotated listing |

`disasm` and `trace.py` need GNU objdump with H8SX support: `sudo apt install binutils-h8300-hms` on Debian/Ubuntu,
or the same inside WSL on Windows. Patching does not need it.

## Writing a patch

See `examples/example_patch.py` and `ft1d_patcher/patchsets/flashtest.py`. Addresses differ in every firmware, so
name them in `Profile.addr` (`profiles.py`) and use `img.addr["name"]`; one patch then covers all four.

* `img.write(addr, hex, expect=hex)`: same-size edit
* `img.alloc(build)`: new code or data in empty flash, returns its address
* `img.hook(addr, original_hex, build)`: replace at least 4 bytes with a jump to new code. No branch may target the
  inside of the replaced run.

Reverse-engineering notes are in `docs/NOTES.md`.

## Tests

`python3 -m unittest -v` needs no firmware. With the four official exes in one folder, also run
`FT1D_EXES=/path/to/folder python3 -m unittest -v`.

## Credits

The updater cipher was first documented by Lander Brandt for the FT-70D: <https://landaire.net/reversing-yaesu-firmware-encryption/>
([porkchop](https://github.com/landaire/porkchop)).
