"""Known firmware profiles.  `addr` names the same routine or table in every firmware, so a patch
written with img.addr[...] works on all of them.  Literal addresses never carry over between builds."""
from dataclasses import dataclass, field


@dataclass
class Profile:
    id: str
    title: str
    model: str                    # model / region / version: exact fields of the updater's trailer
    region: str
    version: str
    image_sha256: str             # SHA-256 of the decrypted 1 MiB image
    free_start: int               # first erased-flash address used for new code
    addr: dict = field(default_factory=dict)


# menu_titles       set-menu titles: 16-bit entry width, then 13 entries
# menu_titles_load  mov.l #menu_titles,er5
# table_copy        copies one table entry to the line buffer
# firm_error        draws "FIRM ERROR"
PROFILES = [
    Profile("ft1xd-main-1301-usa", "FT1XDR MAIN v13.01 (USA)", "FT1XDR", "USA", "13.01",
            "4d0731e2e9a017344419fb60e22c6133824fbe9c4b5aedb99d666e7ade82b47e", 0xAEAC0,
            dict(menu_titles=0xF57A, menu_titles_load=0x704A, table_copy=0xD6C8, firm_error=0xB9CA)),
    Profile("ft1xd-main-1301-exp", "FT1XDR/DE MAIN v13.01 (EXP)", "FT1XDR/E", "EXP", "13.01",
            "b03c968120213ad1677026dd73455dec031d567cbe5cc7d9f07d74bf7eecfbbf", 0xAEF60,
            dict(menu_titles=0xF56C, menu_titles_load=0x7038, table_copy=0xD6BA, firm_error=0xB9BC)),
    Profile("ft1d-main-301-usa", "FT1DR MAIN v3.01 (USA)", "FT1DR", "USA", "3.01",
            "9b680f0d0dae97b133b4133840caddeb3e226bcade05fedab395d490640aa386", 0xAE720,
            dict(menu_titles=0xF578, menu_titles_load=0x704A, table_copy=0xD6C6, firm_error=0xB9C8)),
    Profile("ft1d-main-301-exp", "FT1DR/DE MAIN v3.01 (EXP)", "FT1DR/E", "EXP", "3.01",
            "8108b0da80fda83a48bb73a7469251d2811c8e0513c398177fe4c9c4b45f0ef1", 0xAEBC0,
            dict(menu_titles=0xF56A, menu_titles_load=0x7038, table_copy=0xD6B8, firm_error=0xB9BA)),
]


def match(trailer):
    """Profile whose model, region and version all equal the trailer's fields exactly, else None."""
    fields = [f.decode("ascii", "replace") for f in trailer.split(b"\0") if f]
    for p in PROFILES:
        if all(x in fields for x in (p.model, p.region, p.version)):
            return p
    return None
