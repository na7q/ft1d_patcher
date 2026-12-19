"""Patch registry.  A patch is a function `fn(img: Image)` registered for one or more firmware profiles.

    from ft1d_patcher.registry import patch

    @patch("my-feature", profiles=["ft1xd-main-1301-usa"], requires=["other-patch"],
           description="what it does")
    def my_feature(img):
        img.hook(0x1234, "...original bytes...", lambda a: (a.jsr(0x5678), a.jmp(0x123c)))

Use `img.addr["name"]` instead of literal addresses to make one patch work on every firmware.
"""
PATCHES = {}      # profile id -> {name: Patch}


class Patch:
    def __init__(self, name, fn, profile, requires, description):
        self.name, self.fn, self.profile = name, fn, profile
        self.requires, self.description = list(requires), description


def patch(name, profiles, requires=(), description=""):
    if isinstance(profiles, str):
        profiles = [profiles]

    def deco(fn):
        for pid in profiles:
            PATCHES.setdefault(pid, {})[name] = Patch(name, fn, pid, requires, description or (fn.__doc__ or "").strip())
        return fn
    return deco


def resolve(profile, names):
    """Expand names to an ordered list (requirements first, no duplicates)."""
    avail = PATCHES.get(profile, {})
    order = []

    def visit(n, stack=()):
        if n not in avail:
            raise KeyError("no patch %r for profile %s (available: %s)" % (n, profile, ", ".join(sorted(avail)) or "none"))
        if n in stack:
            raise ValueError("circular requires: %s" % " -> ".join(stack + (n,)))
        for r in avail[n].requires:
            visit(r, stack + (n,))
        if n not in order:
            order.append(n)

    for n in names:
        visit(n)
    return [avail[n] for n in order]
