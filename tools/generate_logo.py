"""Draw the C2 seal and portrait as a standalone SVG using only the standard library."""

from math import cos, radians, sin
from pathlib import Path
from random import Random

OUTPUT = Path(__file__).resolve().parents[1] / "bluerose/assets/blue-rose.svg"
INK = "#205ad2"
TILT = -16
LIFT = 32  # Move the seal up relative to the portrait while keeping its rim centered.

# Custom capitals on a 48 by 60 grid. Each letter rotates about the seal's center.
LETTERS = {
    "P": "M4 0H26Q47 0 47 20T26 40H18V60H4Z M18 12V28H26Q33 28 33 20T26 12Z",
    "R": "M3 0H25Q46 0 46 19Q46 32 35 36L49 60H33L21 39H17V60H3Z M17 12V27H25Q32 27 32 19T25 12Z",
    "O": "M24 -1C-11 -1 -11 61 24 61S59 -1 24 -1Z M24 11C40 11 40 49 24 49S8 11 24 11Z",
    "J": "M9 0H40V42Q40 66 5 60V48Q26 52 26 41V12H9Z",
    "E": "M5 0H44V12H19V24H42V36H19V48H44V60H5Z",
    "C": "M46 4V18C8 -8 8 68 46 42V56C-14 84 -14 -24 46 4Z",
    "T": "M0 0H48V12H31V60H17V12H0Z",
    "B": "M3 0H27Q45 0 45 15Q45 25 36 28Q48 31 48 43Q48 60 28 60H3Z "
    "M17 11V24H25Q31 24 31 17T25 11Z M17 35V49H26Q34 49 34 42T26 35Z",
    "L": "M6 0H20V48H45V60H6Z",
    "U": "M1 0H15V38Q15 49 24 49T33 38V0H47V38Q47 61 24 61T1 38Z",
    "S": "M44 4V17C25 7 6 15 24 22C65 31 48 73 3 57V43C28 56 44 43 25 37C-17 28 1 -12 44 4Z",
}

HEAD = "M0 -450C-205 -450 -379 -302 -379 -92C-379 120 -206 364 -30 443Q0 457 30 443C206 364 379 120 379 -92C379 -302 205 -450 0 -450Z"
EYE = "M-291 -67C-143 -80 -32 34 -45 177C-190 191 -303 82 -291 -67Z"

ROSE = """
M-87 -47 C-86 -67 -68 -83 -48 -81 C-28 -103 2 -104 19 -92 C47 -98 70 -81 76 -60 C97 -53 103 -30 98 -9 C110 17 95 45 77 53 C66 77 45 87 24 86 C1 104 -27 96 -41 85 C-68 83 -89 66 -88 41 C-106 25 -103 2 -96 -13 Q-101 -33 -87 -47Z
M-87 -47 C-65 -57 -25 -45 -12 -13 C-3 5 13 14 32 18
M-48 -81 Q-24 -79 -16 -67 C14 -89 55 -72 59 -37
M-71 -49 Q-39 -73 -16 -67
M-44 -44 C-31 -65 11 -62 29 -41 Q39 -30 32 -17

M-21 -26 C-19 -45 2 -51 21 -49
M-2 1 C11 -12 46 -15 59 -37 Q69 -50 76 -60
M98 -9 Q80 -22 61 -9 C43 2 36 23 12 28 C-18 35 -52 22 -65 49
M-96 -13 C-51 -22 -57 8 -13 31
M-88 41 Q-79 40 -65 49 Q-39 73 -41 85
M-65 49 C-51 25 -5 54 34 40 Q68 29 77 53
M24 86 Q21 51 -19 43
M-15 43 Q-31 57 -41 85
M68 -13 Q67 21 39 39
M-75 -52 Q-77 -26 -56 -4
"""


def lettering() -> str:
    name = "PROJECT BLUE ROSE"
    return "\n".join(
        f'<path transform="rotate({(i - len(name) // 2) * 11.45:.2f}) translate(-24 -460)" d="{LETTERS[ch]}"/>'
        for i, ch in enumerate(name)
        if ch != " "
    )


def rim() -> str:
    parts = [
        f'<circle r="{r}" stroke-width="{w}"/>'
        for r, w in [(507, 20), (482, 5), (372, 10)]
    ]
    x, y = 426 * sin(radians(119)), -426 * cos(radians(119))
    end_x, end_y = 426 * sin(radians(172)), -426 * cos(radians(172))
    for side in (-1, 1):
        parts.append(
            f'<path transform="scale({side} 1)" stroke-width="9" '
            f'd="M{x:.2f} {y:.2f}A426 426 0 0 1 {end_x:.2f} {end_y:.2f}"/>'
        )
    return "\n".join(parts)


def stars() -> str:
    return "\n".join(
        f'<path transform="rotate({angle}) translate(0 -426)" '
        'd="M0 -38Q5 -6 32 0Q5 5 0 38Q-5 5 -32 0Q-5 -6 0 -38Z"/>'
        for angle in (-111, 111, 180)
    )


def grain() -> str:
    """Repeat a small tile of dry ink marks, with a fixed seed for reproducible builds."""
    rng = Random(19135)
    return "".join(
        f"M{rng.randrange(128)} {rng.randrange(128)}l{rng.randrange(1, 4)} -1l-1 2Z"
        for _ in range(370)
    )


def render(*, transparent=False) -> str:
    background = (
        ""
        if transparent
        else '<rect x="-524" y="-524" width="1048" height="1048" fill="#000"/>'
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1048" height="1048"
     viewBox="-524 -524 1048 1048" role="img" aria-labelledby="title">
<title id="title">Project Blue Rose — a blue rose stamped across a Grey's face</title>
<defs>
  <pattern id="grain" width="128" height="128" patternUnits="userSpaceOnUse">
    <rect width="128" height="128" fill="white"/>
    <path d="{grain()}" fill="#444"/>
  </pattern>
  <mask id="ink"><rect x="-524" y="-524" width="1048" height="1048" fill="url(#grain)"/></mask>
</defs>
{background}
<g id="portrait" transform="translate(0 {LIFT - 41})">
  <path fill="#dfded9" d="{HEAD}"/>
  <path d="{EYE}"/>
  <path transform="scale(-1 1)" d="{EYE}"/>
</g>
<g id="seal" transform="rotate({TILT})" mask="url(#ink)">
  <g fill="none" stroke="{INK}" stroke-linecap="round" stroke-linejoin="round">
{rim()}
    <g transform="scale(3.27)" stroke-width="6.2">
      <path stroke-linecap="butt" d="{ROSE}"/>
      <path d="M-12 -13C-7 -35 19 -38 21 -24Q23 -17 9 -17"/>
    </g>
  </g>
  <g fill="{INK}" fill-rule="evenodd">
{lettering()}
{stars()}
  </g>
</g>
</svg>
"""


if __name__ == "__main__":
    OUTPUT.write_text(render(), encoding="utf-8", newline="\n")
    OUTPUT.with_name("blue-rose-web.svg").write_text(
        render(transparent=True), encoding="utf-8", newline="\n"
    )
