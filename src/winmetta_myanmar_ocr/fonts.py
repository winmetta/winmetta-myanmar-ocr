"""The fonts the synthetic benchmark pages are drawn with.

Paths are relative to the myanmar-burmese-legacy-fonts checkout (see paths.LEGACY_FONTS). `kind` says
how a font expects its text: `unicode` (Myanmar block, logical order), `zawgyi` (Myanmar block, visual
order and Zawgyi glyph code points) or `win-innwa` (Latin keyboard characters drawn as Burmese glyphs).
"""

from dataclasses import dataclass
from pathlib import Path

from .paths import LEGACY_FONTS


@dataclass(frozen=True)
class Font:
    id: str
    kind: str  # unicode | zawgyi | win-innwa
    path: str  # relative to LEGACY_FONTS

    @property
    def file(self) -> Path:
        return LEGACY_FONTS / self.path


FONTS: tuple[Font, ...] = (
    # Unicode
    Font("noto-sans", "unicode", "KhunHtetzNaing-AllZawgyiFont/z/Myanmar/Unicode/NotoSansMyanmar-Regular.ttf"),
    Font("myanmar-text", "unicode", "moekyawsoe-Myanmar-Fonts/MMRTEXT.TTF"),
    Font("padauk", "unicode", "aungthumoe5-zawgyi-on-mac/Fonts/Padauk/padauk-3.003/Padauk-Regular.ttf"),
    Font("pyidaungsu", "unicode", "moekyawsoe-Myanmar-Fonts/PYIDAUNGSU-2.5.2_REGULAR.TTF"),
    # Zawgyi
    Font("zawgyi-one-v4", "zawgyi", "aungthumoe5-zawgyi-on-mac/Fonts/Zawgyi/Zawgyi-One_v4.ttf"),
    Font("zawgyi-one-2007", "zawgyi", "swanbros-free-myanmar-burmese-fonts/ZawgyiOne20071230.ttf"),
    Font("zawgyi-one-3.1", "zawgyi", "moekyawsoe-Myanmar-Fonts/ZAWGYI-ONE_V3.1.TTF"),
    Font("padauk-zawgyi", "zawgyi", "KhunHtetzNaing-AllZawgyiFont/z/Myanmar/Zawgyi/padauk.ttf"),
    # Win Innwa family
    Font("win-innwa", "win-innwa", "swanbros-free-myanmar-burmese-fonts/Wininnwa.ttf"),
    Font("win-innwa-1995", "win-innwa", "swanbros-free-myanmar-burmese-fonts/winnwa.ttf"),
    Font("win-innwa-090", "win-innwa", "dafontfree.net/wiw090.ttf"),
    Font("win-researcher", "win-innwa", "dafontfree.net/winresear.ttf"),
)

KINDS = ("unicode", "zawgyi", "win-innwa")
