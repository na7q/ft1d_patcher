r"""Template for your own patch.  Run:

    python3 -m ft1d_patcher patch "FT1XD_ver1301(USA).exe" --patch-file examples/example_patch.py --apply example-passthrough -o out.exe

It changes no behaviour: it moves one instruction into new code that does the same thing and jumps back.
  1. find the code with `dump` + `tools/trace.py` / `disasm`
  2. copy the original bytes you replace (the tool refuses to patch if they differ)
  3. write the replacement; it must do what the removed code did, then jump back
"""
from ft1d_patcher.profiles import PROFILES
from ft1d_patcher.registry import patch


@patch("example-passthrough", [p.id for p in PROFILES], description="no-op demo of a hook")
def passthrough(img):
    at, table = img.addr["menu_titles_load"], img.addr["menu_titles"]
    original = "7a05%08x" % table                     # mov.l #table,er5
    img.hook(at, original, lambda a: (a.raw(original), a.jmp(at + 6)))
