"""Turn measured footprints into a true-scale sheet and clearance register."""

import argparse
import csv
import json
import math
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree as ET


PAPER_MM = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594)}
COLORS = {
    "tank": "#c9e8e2", "process": "#f6deb3", "logistics": "#dbe5f2",
    "utility": "#dfead0", "building": "#ebe2f2", "road": "#e2e5e8",
}
DRAFT = "ENGINEERING DRAFT - FOR INDEPENDENT REVIEW; NOT FOR CONSTRUCTION"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, field, *, positive=False):
    require(type(value) in (int, float) and math.isfinite(value),
            f"{field} must be a finite number")
    require(not positive or value > 0, f"{field} must be greater than zero")
    return value


def nonempty(value, field):
    require(isinstance(value, str) and bool(value.strip()), f"{field} must be a non-empty string")
    return value.strip()


@dataclass(frozen=True)
class Shape:
    x: float
    y: float
    width: float
    height: float
    radius: float = 0

    @property
    def centre(self):
        return self.x + self.width / 2, self.y + self.height / 2

    @property
    def bounds(self):
        return self.x, self.y, self.x + self.width, self.y + self.height


def read_shape(raw, field, circle=False):
    require(isinstance(raw, dict), f"{field} must be an object")
    x = number(raw["x_m"], field + ".x_m")
    y = number(raw["y_m"], field + ".y_m")
    if circle:
        diameter = number(raw["diameter_m"], field + ".diameter_m", positive=True)
        radius = diameter / 2
        return Shape(x - radius, y - radius, diameter, diameter, radius)
    return Shape(x, y, number(raw["width_m"], field + ".width_m", positive=True),
                 number(raw["height_m"], field + ".height_m", positive=True))


def load(path):
    plan = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(plan, dict), "The input must be a JSON object")
    require(type(plan.get("schema_version")) is int and plan["schema_version"] == 1,
            "schema_version must be 1")
    nonempty(plan["title"], "title")
    nonempty(plan["coordinate_reference"], "coordinate_reference")
    require(isinstance(plan["sheet"], dict), "sheet must be an object")
    require(plan["sheet"]["paper"] in PAPER_MM, "sheet.paper must be A4, A3, A2 or A1")
    number(plan["sheet"]["scale"], "sheet.scale", positive=True)
    site = read_shape(plan["site"], "site")
    require(isinstance(plan["facilities"], list) and plan["facilities"], "facilities must be a non-empty array")
    facilities = {}
    for entry in plan["facilities"]:
        require(isinstance(entry, dict), "Each facility must be an object")
        ident = nonempty(entry["id"], "facility.id")
        require(ident == entry["id"] and ident != "SITE" and ident not in facilities,
                f"Invalid, reserved, or duplicate facility ID: {ident}")
        nonempty(entry["label"], f"{ident}.label")
        kind = entry["type"]
        require(kind in COLORS, f"{ident}.type must be one of {', '.join(COLORS)}")
        geometry = entry["geometry"]
        shape = None if geometry is None else read_shape(geometry, ident, circle=kind == "tank")
        facilities[ident] = (entry, shape)

    require(isinstance(plan["checks"], list), "checks must be an array")
    ids = set()
    for check in plan["checks"]:
        require(isinstance(check, dict), "Each check must be an object")
        ident = nonempty(check["id"], "check.id")
        require(ident not in ids, f"Duplicate check ID: {ident}")
        ids.add(ident)
        pair = [check["from"], check["to"]]
        require(pair[0] != pair[1] and all(key == "SITE" or key in facilities for key in pair),
                f"{ident} must refer to two distinct known IDs or a facility and SITE")
        require(check["basis"] == "nearest_edges", f"{ident} supports only nearest_edges")
        nonempty(check["source"], f"{ident}.source")
        if check["minimum_m"] is not None:
            require(number(check["minimum_m"], f"{ident}.minimum_m") >= 0,
                    f"{ident}.minimum_m cannot be negative")
    return plan, site, facilities


def clearance(a, b):
    """Positive outside, zero at contact, negative for an overlap."""
    if a.radius and b.radius:
        return math.dist(a.centre, b.centre) - a.radius - b.radius
    if a.radius or b.radius:
        circle, rect = (a, b) if a.radius else (b, a)
        x, y = circle.centre
        left, bottom, right, top = rect.bounds
        dx = max(left - x, x - right)
        dy = max(bottom - y, y - top)
        return math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - circle.radius
    al, ab, ar, at = a.bounds
    bl, bb, br, bt = b.bounds
    dx, dy = max(bl - ar, al - br), max(bb - at, ab - bt)
    return math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0)


def site_clearance(site, shape):
    """Nearest inside edge clearance, or negative maximum boundary overrun."""
    left, bottom, right, top = site.bounds
    x0, y0, x1, y1 = shape.bounds
    return min(x0 - left, y0 - bottom, right - x1, top - y1)


def evaluate(plan, site, facilities):
    def row(kind, ident, a, b, source, minimum, actual, note=""):
        status = "HOLD"
        if minimum is not None and actual is not None:
            status = "PASS" if actual >= minimum else "FAIL"
        margin = None if status == "HOLD" else actual - minimum
        # Compare before formatting so a sub-minimum measurement cannot round up to PASS.
        return (kind, ident, a, b, source, "nearest_edges", minimum, actual, margin, status, note)

    for ident, (_, shape) in facilities.items():
        actual = site_clearance(site, shape) if shape else None
        yield row("containment", "", ident, "SITE", "Geometry only", 0, actual,
                  "" if shape else "Facility footprint missing")

    for (a, (_, sa)), (b, (_, sb)) in combinations(facilities.items(), 2):
        if sa is not None and sb is not None:
            actual = clearance(sa, sb)
            if actual < 0:
                yield row("overlap", "", a, b, "Geometry only", 0, actual, "Footprints overlap")

    for check in plan["checks"]:
        a, b = check["from"], check["to"]
        sa, sb = facilities.get(a, (None, site))[1], facilities.get(b, (None, site))[1]
        actual = None
        notes = []
        if sa is None or sb is None:
            notes.append("Facility footprint missing")
        elif a == "SITE" or b == "SITE":
            actual = site_clearance(site, sb if a == "SITE" else sa)
        else:
            actual = clearance(sa, sb)
        minimum = check["minimum_m"]
        if minimum is None:
            notes.append("Minimum pending")
        yield row("criterion", check["id"], a, b, check["source"], minimum, actual, ", ".join(notes))


def render(plan, site, facilities):
    paper = plan["sheet"]["paper"]
    scale = plan["sheet"]["scale"]
    w, h = PAPER_MM[paper]
    factor = 1000 / scale  # Paper millimetres per ground metre.
    margin, header, footer = 13, 42, 43
    footprints = [shape for _, shape in facilities.values() if shape is not None]
    left = min(shape.bounds[0] for shape in [site, *footprints])
    bottom = min(shape.bounds[1] for shape in [site, *footprints])
    right = max(shape.bounds[2] for shape in [site, *footprints])
    top = max(shape.bounds[3] for shape in [site, *footprints])
    span_x, span_y = (right - left) * factor, (top - bottom) * factor
    require(span_x <= w - 2 * margin and span_y <= h - header - footer,
            f"Layout does not fit {paper} at 1:{scale:g}. Choose a larger sheet or a larger scale denominator.")
    ox = (w - span_x) / 2
    oy = header + (h - header - footer - span_y) / 2
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=f"{w}mm",
                     height=f"{h}mm", viewBox=f"0 0 {w} {h}", role="img")
    ET.SubElement(svg, "title").text = plan["title"]

    def draw(tag, **attrs):
        return ET.SubElement(svg, tag, {key.replace("_", "-"): str(value) for key, value in attrs.items()})

    def label(x, y, words, size=3, **attrs):
        draw("text", x=x, y=y, fill="#142c3b", font_family="Arial, sans-serif",
             font_size=size, **attrs).text = words

    def point(x, y):
        return ox + (x - left) * factor, oy + (top - y) * factor

    def rectangle(shape, **attrs):
        x, y = point(shape.x, shape.y + shape.height)
        return draw("rect", x=x, y=y, width=shape.width * factor, height=shape.height * factor, **attrs)

    draw("rect", x=0, y=0, width=w, height=h, fill="#fff")
    draw("rect", x=8, y=8, width=w - 16, height=h - 16, fill="none",
         stroke="#b4c1c6", stroke_width=0.28)
    label(margin, 20, plan["title"], 6, font_weight="700")
    label(margin, 29, f"{paper} landscape   |   1:{scale:g}   |   {plan['coordinate_reference']}", 3.2)
    label(w - margin - 5, 18, "N", 4, text_anchor="middle", font_weight="700")
    draw("path", d=f"M {w-margin-5} 20 l 3 8 l -3 -2 l -3 2 z", fill="#142c3b")
    rectangle(site, fill="#f7faf9", stroke="#355a62", stroke_width=0.62, stroke_dasharray="2 1")
    sx, sy = point(site.x, site.y + site.height)
    label(sx + 2, sy - 2, "Site boundary", 2.6)
    for entry, shape in facilities.values():
        if shape is None:
            continue
        color = COLORS[entry["type"]]
        cx, cy = point(*shape.centre)
        if shape.radius:
            draw("circle", cx=cx, cy=cy, r=shape.radius * factor, fill=color,
                 stroke="#355a62", stroke_width=0.38)
        else:
            rectangle(shape, fill=color, stroke="#355a62", stroke_width=0.38)
        label(cx, cy - 0.6, entry["id"], 2.8, text_anchor="middle", font_weight="700")
        label(cx, cy + 3.0, entry["label"], 2.5, text_anchor="middle")

    # Choose a labelled scale bar that fits even at unusually large/small denominators.
    max_ground = 65 / factor
    power = 10 ** math.floor(math.log10(max_ground))
    bar_ground = max(mult * power for mult in (1, 2, 5) if mult * power <= max_ground)
    bar_width = bar_ground * factor
    for index in range(4):
        draw("rect", x=margin + index * bar_width / 4, y=h - 31, width=bar_width / 4,
             height=2.4, fill="#142c3b" if index % 2 == 0 else "#fff",
             stroke="#142c3b", stroke_width=0.2)
    label(margin, h - 25, "0", 2.5)
    label(margin + bar_width, h - 25, f"{bar_ground:g} m", 2.5, text_anchor="end")
    missing = sum(shape is None for _, shape in facilities.values())
    label(w - margin, h - 26, f"{missing} unplaced facilities   |   See review.csv", 3, text_anchor="end")
    label(margin, h - 14, DRAFT, 3.2, font_weight="700")
    label(w - margin, h - 14, "SHEET 01 / 01", 3, text_anchor="end")
    return ET.ElementTree(svg)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Path to the plot-plan JSON")
    parser.add_argument("--out", type=Path, default=Path("out"), help="Output directory")
    parser.add_argument("--schematic-only", action="store_true", help="Explicitly opt in to legacy non-CAD illustration")
    args = parser.parse_args()
    if not args.schematic_only: parser.error("Legacy SVG only. Professional plot plans require native CAD; see SKILL.md and scripts/study.py.")
    try:
        plan, site, facilities = load(args.input)
        sheet = render(plan, site, facilities)
        results = list(evaluate(plan, site, facilities))
        require(args.input.resolve() not in {(args.out / name).resolve()
                                            for name in ("plot-plan.svg", "review.csv")},
                "Output path would overwrite the input")
        args.out.mkdir(parents=True, exist_ok=True)
        sheet.write(args.out / "plot-plan.svg", encoding="utf-8", xml_declaration=True)
        with (args.out / "review.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(("check_type", "check_id", "from", "to", "source", "measurement_basis",
                             "minimum_m", "actual_m", "margin_m", "status", "note"))
            for result in results:
                # Spreadsheet software treats certain string prefixes as formulas.
                writer.writerow("'" + item if isinstance(item, str) and
                                item.lstrip().startswith(("=", "+", "-", "@")) else item for item in result)
    except (OSError, KeyError, ValueError, TypeError, OverflowError) as error:
        parser.exit(2, f"Input/output error: {error}\n")
    totals = {status: sum(row[9] == status for row in results) for status in ("PASS", "FAIL", "HOLD")}
    print(f"Wrote {args.out / 'plot-plan.svg'} and {args.out / 'review.csv'}")
    print(" | ".join(f"{status} {count}" for status, count in totals.items()))


if __name__ == "__main__":
    main()
