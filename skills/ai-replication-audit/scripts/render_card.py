"""Draw a local, accessible PNG from the same reviewed extract as the dashboard."""
import argparse
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

from card_data import (LABELS, MATERIALS_PREFIX, QUESTIONS, SCOPE_NOTE, TOOL_LABEL, TOOL_URL,
                       assessment_counts, checked, masthead, materials, scorecard_groups)
from check_trace import read

WIDTH = 1456
SCALE = 2
ASSETS = Path(__file__).resolve().parents[1] / "assets"
WORDMARK = ASSETS / "pbd.png"
INK, MUTED, HAIR = "#2E2E2E", "#6B6960", "#E7E3DA"
CENTERS = (702, 992, 1281)
CELL_WIDTHS = (222, 335, 214)
TITLE_SIZE = 22


@lru_cache(maxsize=128)
def _font(size, style):
    bold = ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf")
    candidates = {
        "normal": ("segoeui.ttf", "arial.ttf", "Arial.ttf", "DejaVuSans.ttf"),
        "bold": ("segoeuib.ttf", *bold),
        "medium": ("seguisb.ttf", "arial.ttf", "Arial.ttf", "DejaVuSans.ttf"),
        "headline": ("georgiab.ttf", "Georgia Bold.ttf", "DejaVuSerif-Bold.ttf", *bold),
    }
    for name in candidates[style]:
        try:
            return ImageFont.truetype(name, SCALE * size)
        except OSError:
            pass
    raise RuntimeError("Install Arial or DejaVu Sans in regular and bold for Pillow.")


def _width(value, size, style="normal"):
    return _font(size, style).getlength(value) / SCALE


def _fit(value, size, style, width, minimum=16):
    for pts in range(size, minimum - 1, -1):
        if _width(value, pts, style) <= width:
            return pts
    raise ValueError("Shorten the reviewed label so it fits the scorecard.")


def _title_lines(title):
    """Wrap long titles at a common size, including unbroken strings."""
    width = 424
    lines = []
    for word in title.split():
        if lines and _width(lines[-1] + " " + word, TITLE_SIZE, "bold") <= width:
            lines[-1] += " " + word
            continue
        while _width(word, TITLE_SIZE, "bold") > width:
            end = 1
            while _width(word[:end+1], TITLE_SIZE, "bold") <= width:
                end += 1
            lines.append(word[:end])
            word = word[end:]
        lines.append(word)
    return lines, TITLE_SIZE


def _pixels(*xy):
    return tuple(round(v * SCALE) for v in xy)


def _cell_height(cells):
    return 32 + 30 * max(map(len, cells))


class ImageTooTall(ValueError):
    """The requested PNG would exceed the safe single-image dimensions."""


def footer_lines(data, roomy):
    """Keep the invitation on the last line and reserve space for the logo."""
    left = 58 if roomy else 40
    rows = []
    source = materials(data)
    if source:
        name, url = source
        label = [(MATERIALS_PREFIX, "normal"), (name, "bold"), (":", "normal")]
        address = url[8:]
        # The logo extends above the last baseline. Keep wrapped links clear of it.
        width = WIDTH - 2 * left - 295
        # Give long addresses their own line instead of clipping them in the PNG.
        if (sum(_width(s, 16, style) for s, style in label) > 566 - left - 15
                or _width(address, 16) > WIDTH - left - 566 - 295):
            rows.append((label, ""))
            while address:
                end = min(len(address), 150)
                while _width(address[:end], 16) > width:
                    end -= 1
                rows.append(([], address[:end]))
                address = address[end:]
        else:
            rows.append((label, address))
    if data.get("review") == "external-pilot":
        rows.append(([("External pilot · No author review", "medium")], ""))
    rows.append(([(TOOL_LABEL, "medium")], TOOL_URL[8:]))
    return rows


class _Card:
    def __init__(self, height, roomy):
        if height > 32767:
            raise ImageTooTall("This PNG would exceed 32,767 pixels. Use the five most recent titles.")
        self.roomy = roomy
        self.left = 58 if roomy else 40
        self.right = WIDTH - self.left
        self.span = self.right - self.left
        self.image = Image.new("RGB", (WIDTH, height), "white")
        self.y = 0

    def start(self, height):
        # Supersample one section at a time so long portfolios use bounded scratch space.
        self.block = Image.new("RGB", _pixels(WIDTH, height), "white")
        self.pen = ImageDraw.Draw(self.block)

    def finish(self, rule=None):
        height = self.block.height // SCALE
        if rule:
            self.line(self.left, height-1, self.right, height-1, rule, 2 if rule == INK else 1)
        self.image.paste(self.block.resize((WIDTH, height), Image.Resampling.LANCZOS), (0, self.y))
        self.y += height

    def line(self, x1, y1, x2, y2, color, width):
        self.pen.line(_pixels(x1, y1, x2, y2), fill=color, width=round(width * SCALE))

    def write(self, x, y, value, size, style="normal", fill=INK, align="l", width=None, center=False):
        if width:
            size = _fit(value, size, style, width)
        font = _font(size, style)
        if center:
            _, top, _, bottom = font.getbbox(value, anchor="ls")
            y -= (top + bottom) / (2*SCALE)
        self.pen.text(_pixels(x, y), value, font=font, fill=fill, anchor=align+"s")
        return _width(value, size, style)

    def questions(self, height):
        self.start(height)
        center = height/2
        fields = [(name, question) for name, question in zip(LABELS[:3], QUESTIONS, strict=True)]
        for size in range(21, 14, -1):
            widths = [_width(name, size, "bold") + 6 + _width(q, size) for name, q in fields]
            gap = (self.span - sum(widths)) / 4
            if gap >= 6:
                break
        else:
            raise ValueError("The three questions must fit on a single line.")
        x = self.left
        baseline = center + size*.33
        for i, ((name, q), width) in enumerate(zip(fields, widths)):
            end = x + self.write(x, baseline, name, size, "bold")
            self.write(end+6, baseline, q, size)
            if i < 2:
                sep = x + width + gap
                self.line(sep, center-13, sep, center+13, MUTED, 1)
                x = sep + gap
        self.finish()

    def header(self, height, byline, author):
        self.start(height)
        x, y = self.left, height/2 + 14
        with Image.open(ASSETS / "venn.png") as mark:
            logo = mark.convert("RGB").resize(_pixels(50, 47), Image.Resampling.LANCZOS)
            self.block.paste(logo, _pixels(x, height/2 - 24))
        x += 65
        x += self.write(x, y, "Does It Hold Up?", 42, "headline") + 38
        right = self.right
        prefix = byline.removesuffix(author) if author else byline
        for size in range(27, 15, -1):
            if _width(prefix, size) + _width(author, size, "bold") <= right - x:
                break
        else:
            raise ValueError("Shorten the author line to fit the scorecard.")
        self.write(right - _width(author, size, "bold"), y, prefix, size, fill=MUTED, align="r")
        if author:
            self.write(right, y, author, size, "bold", align="r")
        self.finish(INK)

    def headline(self, height, text):
        self.start(height)
        self.write(self.left, height/2-1, text, 46, "headline", width=self.span-4, center=True)
        self.finish(HAIR)

    def table_header(self, height):
        self.start(height)
        y = height/2
        self.write(self.left, y+9, "Assessments by claim", 28, "headline", width=528)
        for x, name, space in zip(CENTERS, LABELS, CELL_WIDTHS, strict=True):
            self.write(x, y+9, name, 23, "medium", MUTED, "m", width=space)
        self.finish(INK)

    def assessments(self, y, cells):
        for x, values, width in zip(CENTERS, cells, CELL_WIDTHS, strict=True):
            top = y - (len(values)-1)*15
            for i, value in enumerate(values):
                self.write(x, top+i*30, value, 22, "medium", INK, "m", width=width, center=True)

    def group(self, height, group, recent=""):
        self.start(height)
        # The solo summary doubles as the heading for the paper rows below it.
        solo = group["label"] == "Solo-authored"
        mid = height/2 - (14 if solo and recent else 0)
        end = self.left + self.write(self.left, mid, group["label"], 28, "bold",
                                     width=(236 if solo else 256)-self.left, center=True)
        if solo:
            x = end + 10
            self.pen.line(_pixels(x, mid-4, x+7, mid+3, x+14, mid-4), MUTED, 3*SCALE, joint="curve")
            if recent:
                self.write(self.left, mid+32, recent, 19, "medium", MUTED, width=218, center=True)
        self.assessments(height/2, group["cells"])
        self.finish(HAIR)

    def section(self, height, label, recent):
        self.start(height)
        y = height/2+10
        self.write(self.left, y, label, 31, "headline")
        if recent:
            self.write(self.right, y, recent, 24, "medium", MUTED, "r")
        self.finish(INK)

    def paper(self, height, paper, cells, lines, size, last, *, year_under_journal=False):
        self.start(height)
        base = height/2 - 8 - (len(lines)-1)*15
        journal = self.left
        if year_under_journal:
            # Reduce the indent if a wider journal abbreviation would touch the title.
            width = max(_width(paper.get("abbrev", ""), 21, "medium"),
                        _width(paper["year"], 20, "medium"))
            journal = min(self.left+24, 139-min(79, width))
        if paper.get("abbrev"):
            self.write(journal, base, paper["abbrev"], 21, "medium", MUTED, width=79)
        for i, line in enumerate(lines):
            y = base + 30*i
            x = 146 + self.write(146, y, line, size, "bold") + 11
        self.pen.line(_pixels(x, y-15, x+7, y-8, x, y-1), MUTED, 3*SCALE, joint="curve")
        self.write(journal if year_under_journal else 146, (base if year_under_journal else y)+32.5,
                   paper["year"], 20, "medium", MUTED, width=70, center=True)
        self.assessments(height/2, cells)
        self.finish(INK if last else HAIR)

    def definition(self, height):
        self.start(height)
        self.write(self.left, height/2, SCOPE_NOTE, 22, width=self.span, center=True)
        self.finish(HAIR)

    def footer(self, height, lines):
        self.start(height)
        for i, (label, address) in enumerate(lines):
            y = 51 + 44*i
            x = self.left
            if label:
                space = self.span
                if address:
                    space = 504 if i == len(lines) - 1 else 566 - x - 15
                for size in range(22, 15, -1):
                    if sum(_width(s, size, style) for s, style in label) <= space:
                        break
                else:
                    raise ValueError("Use a shorter approved materials_name for the scorecard.")
                for s, style in label:
                    x += self.write(x, y, s, size, style)
            if address:
                x = 566 if label else self.left
                space = self.right - x - 295
                length = self.write(x, y, address, 23, fill=MUTED, width=space)
                self.line(x, y+9, x+length, y+9, MUTED, 1)
        with Image.open(WORDMARK) as source:
            mark = source.convert("RGBA")
            mark.thumbnail(_pixels(260, 46), Image.Resampling.LANCZOS)
            self.block.paste(mark, (self.right*SCALE-mark.width, y*SCALE-mark.height), mark)
        self.finish()


def _alt(name, cells):
    checks = ", ".join(f"{label} {' / '.join(values)}"
                       for label, values in zip(LABELS, cells, strict=True))
    stop = "" if name.endswith((".", "!", "?")) else "."
    return f"{name}{stop} {checks}."


def render(data, *, locations="", solo=False, recent=False, roomy=False):
    """Use the same scope and claim counts as the interactive scorecard."""
    rows = checked(data)
    visible, summaries = scorecard_groups(data, rows, solo=solo)
    pilot = data.get("review") == "external-pilot"
    # A title limit never changes the inputs used for the group summaries.
    papers = visible[:5] if recent and not pilot else visible
    hint = "Most recent papers" if len(papers) < len(visible) else ""
    title = summaries[0]["headline"]
    byline = masthead(data)
    author = data.get("author", "")
    header = 116 if roomy else 98
    table = 94 if roomy else 78
    section = (88 if roomy else 71) if papers and pilot else 0
    display, checks, band = (106, 78, 74) if roomy else (92, 66, 64)
    footer_rows = footer_lines(data, roomy)
    footer = (84 if roomy else 74) + 44*(len(footer_rows)-1)
    heights = [max(112 if roomy else 94, _cell_height(g["cells"])) for g in summaries]
    layout = []
    for p, _ in papers:
        lines, pts = _title_lines(p["name"])
        cells = assessment_counts(p["claims"])
        height = max((116 if roomy else 101) + 30*(len(lines)-1), _cell_height(cells))
        layout.append((height, p, cells, lines, pts))
    size = (header + display + checks + band + table + sum(heights) + section
            + sum(row[0] for row in layout) + footer)
    card = _Card(size, roomy)
    card.header(header, byline, author if author and byline.endswith(author) else "")
    card.headline(display, title)
    card.questions(checks)
    card.definition(band)
    card.table_header(table)
    alt = [f"Does It Hold Up? {byline}.", title + "."]
    alt.extend(f"{label}. {q}" for label, q in zip(LABELS[:3], QUESTIONS, strict=True))
    alt.extend((SCOPE_NOTE, "Assessments by claim."))
    for height, group in zip(heights, summaries, strict=True):
        card.group(height, group, hint)
        alt.append(_alt(group["label"], group["cells"]))
    if papers:
        if pilot:
            card.section(section, "Selected papers", "")
            alt.append("Selected papers.")
        else:
            alt.append(hint + "." if hint else "")
        for i, row in enumerate(layout):
            card.paper(*row, i == len(layout)-1, year_under_journal=True)
            _, p, cells, _, _ = row
            name = " ".join(part for part in (p["year"], p.get("abbrev"), p["name"]) if part)
            alt.append(_alt(name, cells))
    if not any(summary["overall"]["assessed"] for _, summary in (visible if solo else rows)):
        alt.append("Awaiting evidence.")
    card.footer(footer, footer_rows)
    source = materials(data)
    if source:
        alt.append(f"{MATERIALS_PREFIX}{source[0]}: {source[1]}")
    if pilot:
        alt.append("External pilot · No author review")
    alt.append(f"{TOOL_LABEL} {TOOL_URL}")
    card.image.info["Audit date"] = data["date"]
    return card.image, "\n".join(alt)


def save_png(image, alt, destination):
    """Carry the same Unicode description in saved and downloadable scorecards."""
    metadata = PngInfo()
    metadata.add_itxt("Description", alt)
    if "Audit date" in image.info:
        metadata.add_text("Audit date", image.info["Audit date"])
    image.save(destination, format="PNG", pnginfo=metadata)


def save_card(image, alt, path):
    path = Path(path)
    if path.suffix.lower() != ".png" or path.exists():
        raise ValueError("Provide a fresh PNG output path.")
    with path.open("xb") as f:
        save_png(image, alt, f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extract", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--solo", action="store_true", help="Show only the solo paper summary")
    parser.add_argument("--recent", action="store_true", help="List only the five most recent solo papers")
    parser.add_argument("--roomy", action="store_true", help="Increase margins and row spacing")
    args = parser.parse_args()
    save_card(*render(read(args.extract), solo=args.solo, recent=args.recent, roomy=args.roomy),
              args.output)
