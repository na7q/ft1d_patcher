"""H8SX disassembly through GNU objdump (the code uses H8SX-only instructions).

Debian/Ubuntu (also WSL on Windows):  sudo apt install binutils-h8300-hms
or set H8_OBJDUMP to any objdump that supports `-m h8300sx`.
"""
import os, shutil, subprocess

NAMES = ("h8300-hms-objdump", "h8300-hitachi-coff-objdump", "h8300-elf-objdump")


def objdump():
    for n in (os.environ.get("H8_OBJDUMP"),) + NAMES:
        if n and shutil.which(n):
            return shutil.which(n)
    raise SystemExit("No H8SX objdump found. Install binutils-h8300-hms (Linux or WSL) or set H8_OBJDUMP.")


def run(image, start=None, end=None):
    cmd = [objdump(), "-D", "-z", "-b", "binary", "-m", "h8300sx"]
    if start is not None:
        cmd.append("--start-address=%#x" % start)
    if end is not None:
        cmd.append("--stop-address=%#x" % end)
    return subprocess.run(cmd + [image], capture_output=True, text=True, check=True).stdout


def listing(image, start, end):
    return "\n".join(line for line in run(image, start, end).splitlines() if ":\t" in line)
