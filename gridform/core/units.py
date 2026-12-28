"""The scene always stores studs. A unit is a display and entry convention."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Unit:
    symbol: str
    name: str
    meters: float
    digits: int

    def display(self, studs: float) -> float:
        return float(studs) * (0.28 / self.meters)

    def studs(self, value: float) -> float:
        return float(value) / (0.28 / self.meters)

    def text(self, studs: float) -> str:
        result = f"{self.display(studs):.{self.digits}f}".rstrip("0").rstrip(".")
        return "0" if result == "-0" else result

    def dimensions(self, size) -> str:
        return " × ".join(self.text(x) for x in size) + " " + self.symbol


UNITS = {
    u.symbol: u
    for u in (
        Unit("studs", "Roblox Studs", 0.28, 3),
        Unit("m", "Meters", 1.0, 5),
        Unit("cm", "Centimeters", 0.01, 3),
        Unit("mm", "Millimeters", 0.001, 2),
        Unit("ft", "Feet", 0.3048, 5),
        Unit("in", "Inches", 0.0254, 4),
        Unit("HU", "Hammer Units (16 HU = 1 ft)", 0.3048 / 16, 4),
    )
}


def steps(unit: Unit, current: float):
    from .scene import GRID

    if unit.symbol == "studs":
        base = GRID
    elif unit.symbol in ("m", "cm", "mm"):
        base = tuple(
            v / 0.28
            for v in (
                0.005,
                0.01,
                0.025,
                0.05,
                0.1,
                0.2,
                0.25,
                0.5,
                1,
                2,
                4,
                5,
                8,
                10,
                16,
                20,
                32,
                50,
            )
        )
    else:
        base = tuple(
            unit.studs(v)
            for v in (*GRID, 256, 512, 1024)
            if 0.01 <= unit.studs(v) <= 256
        )
    return sorted({current, *[v for v in base if abs(v - current) > 1e-10]})
