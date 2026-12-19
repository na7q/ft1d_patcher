# Technical notes

## Updater exe
32-bit Windows PE. The firmware is resource type 23, `RES_UPDATE_INFO`, 1,048,656 bytes:
`[4-byte LE Unix timestamp][0x100000 bytes ciphertext][0x4C-byte plaintext trailer]`.
The trailer holds the image size and ASCII model / region / version (FT-5D and FT-3D updaters use a 0x5C trailer).

## Cipher (`cipher.py`)
* ECB, 8-byte blocks, DES-style 16-round Feistel without initial/final permutation.
* Key string = timestamp as `YYYYMMDDHHMMSS` (UTC), run through a chain of four fixed 56-bit keys.
* Same tables and keys as the FT-70D, FT-3D and FT-5D updaters.

## Image
* 1 MiB flash, address = file offset, big-endian H8SX (an FT1D hardware project names the CPU as R5F61668).
* Vectors at 0, reset 0x1cb2. Set-menu and most screen text is ASCII with bit 7 set; file paths, APRS/GPS and
  WIRES-X text is plain ASCII.
* Text tables start with a 16-bit entry width.

| | FT1XD 13.01 USA | FT1XD 13.01 EXP | FT1D 3.01 USA | FT1D 3.01 EXP |
|---|---|---|---|---|
| end of code and data | aeaae | aef4c | ae710 | aebae |
| code traced (bytes) | 454426 | 454758 | 453778 | 454094 |
| set-menu titles (13 x 12) | f57a | f56c | f578 | f56a |
| title load instruction | 704a | 7038 | 704a | 7038 |
| table entry copy routine | d6c8 | d6ba | d6c6 | d6b8 |
| "FIRM ERROR" draw routine | b9ca | b9bc | b9c8 | b9ba |

## Trace results
All bytes are classified as code or data and nothing is undecodable. 85 indirect calls per image go through
registers or RAM pointers, so their targets are inferred, not proven.

* FT1XD USA, checked in detail: no firmware integrity check found. Summing loops cover RAM copies of settings,
  serial/GPS packets and SD data. The CRC unit (0xffea4c-4f) is used only by the SD card driver.
* The other three have the same structure at shifted addresses; their loops were not reviewed one by one.
* In all four, the flash self-programming registers (0xfffde8-ef) are never referenced, and "FIRM ERROR" has a
  single caller. On FT1XD USA that path depends on a saved settings flag (0x8113), not on the firmware contents.
* Not covered: the CPU's built-in boot ROM and the separate DSP firmware.
