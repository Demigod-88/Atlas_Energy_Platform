"""Apply the light-glass left-nav design. Reads the backup, so reruns are safe."""
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[1]
SRC = REPO.parent / "atlas_powerbi_backup_20270101" / "Atlas Energy.Report"
DST = REPO / "powerbi" / "Atlas Energy.Report"
RES = "StaticResources/RegisteredResources"
W, H = 1920, 1080
INK, SUB = "#0F2438", "#334E68"

def load(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def save(p, d): p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
def lit(v): return {"expr": {"Literal": {"Value": v}}}
def col(c): return {"solid": {"color": lit(f"'{c}'")}}
def font(name, size): return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)

def backdrop():
    base = Image.new("RGB", (W, H), "#CFE3EE")
    for x, y, r, c in [(150, 100, 520, "#0B3C5D"), (1750, 80, 480, "#3FA9D6"),
                       (900, 1050, 560, "#2BB3A3"), (1800, 1000, 400, "#1B6CA8"),
                       (760, 250, 320, "#8FD3F4"), (150, 950, 450, "#0E6E78")]:
        layer = Image.new("RGB", (W, H), c)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse([x - r, y - r, x + r, y + r], fill=235)
        base.paste(layer, (0, 0), mask.filter(ImageFilter.GaussianBlur(140)))
    return base

def rounded(box, r):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
    return m

def glass(img, blur, box, tint, alpha, r=22, clay=False):
    x0, y0, x1, y1 = box
    shadow = rounded((x0, y0 + 8, x1, y1 + 8), r).filter(ImageFilter.GaussianBlur(12))
    img.paste(Image.new("RGB", (W, H), "#0A2A40"), (0, 0), shadow.point(lambda v: v * 70 // 255))
    mask = rounded(box, r)
    img.paste(Image.blend(blur, Image.new("RGB", (W, H), tint), alpha), (0, 0), mask)
    if clay:  # soft inner light on top-left, inner shade on bottom-right
        for dx, dy, c in [(6, 6, "#FFFFFF"), (-6, -6, "#7FA8C4")]:
            edge = ImageChops.subtract(mask, ImageChops.offset(mask, dx, dy))
            edge = ImageChops.multiply(edge.filter(ImageFilter.GaussianBlur(4)), mask)
            img.paste(Image.new("RGB", (W, H), c), (0, 0), edge)
    ImageDraw.Draw(img, "RGBA").rounded_rectangle(box, r, outline=(255, 255, 255, 190), width=2)

def move(p):
    if p["y"] < 138:
        return
    p["x"] = round(260 + (p["x"] - 30) * 1630 / 1860)
    p["width"] = round(p["width"] * 1630 / 1860)
    p["y"] = round(96 + (p["y"] - 138) * 964 / 922)
    p["height"] = round(p["height"] * 964 / 922)

def icon(img, n, x, y):
    big = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    c, k = "#FFFFFF", 7
    line = lambda *pts: d.line(pts, fill=c, width=k, joint="curve")
    if n == 1:    # house
        line((10, 46), (48, 12), (86, 46)); line((22, 42), (22, 82), (74, 82), (74, 42))
    elif n == 2:  # flag
        line((22, 86), (22, 12)); line((22, 16), (76, 16), (62, 34), (76, 52), (22, 52))
    elif n == 3:  # stacked phases
        for i, w in enumerate((46, 68, 56)):
            line((14, 24 + i * 24), (14 + w, 24 + i * 24))
    elif n == 4:  # drillship
        line((10, 62), (86, 62), (74, 82), (22, 82), (10, 62)); line((34, 62), (48, 12), (62, 62)); line((40, 40), (56, 40))
    elif n == 5:  # cost
        d.ellipse((10, 10, 86, 86), outline=c, width=k)
        d.text((48, 48), "$", font=font("seguisb.ttf", 52), fill=c, anchor="mm")
    elif n == 6:  # warning
        line((48, 12), (88, 82), (8, 82), (48, 12)); line((48, 38), (48, 58)); line((48, 69), (48, 71))
    elif n == 7:  # droplet
        line((24, 52), (48, 12), (72, 52)); d.arc((22, 36, 74, 86), -20, 200, fill=c, width=k)
    elif n == 8:  # shield
        line((48, 10), (82, 22), (78, 60), (48, 86), (18, 60), (14, 22), (48, 10)); line((32, 46), (44, 58), (66, 34))
    elif n == 9:  # safety cross
        line((36, 12), (60, 12), (60, 36), (84, 36), (84, 60), (60, 60), (60, 84), (36, 84), (36, 60), (12, 60), (12, 36), (36, 36), (36, 12))
    else:         # database
        d.ellipse((18, 10, 78, 32), outline=c, width=k)
        line((18, 21), (18, 74)); line((78, 21), (78, 74))
        d.arc((18, 36, 78, 58), 0, 180, fill=c, width=k); d.arc((18, 63, 78, 85), 0, 180, fill=c, width=k)
    small = big.resize((24, 24), Image.LANCZOS)
    img.paste(small, (x, y), small)

def nav(img, current, schema):
    d = ImageDraw.Draw(img)
    for n in range(1, 11):
        y = 108 + (n - 1) * 52
        if n == current:
            d.rounded_rectangle((16, y, 224, y + 46), 14, fill="#0F6FB0")
        icon(img, n, 28, y + 11)
        target = f"page{n:02d}"
        label = load(SRC / "definition/pages" / target / "page.json")["displayName"]
        button = {"$schema": schema, "name": f"nav{n:02d}",
            "position": {"x": 56, "y": y, "z": 100 + n, "width": 172, "height": 46, "tabOrder": 100 + n},
            "visual": {"visualType": "actionButton", "drillFilterOtherVisuals": True,
                "objects": {
                    "icon": [{"properties": {"show": lit("false")}}],
                    "outline": [{"properties": {"show": lit("false")}}],
                    "fill": [{"properties": {"show": lit("false")}}],
                    "text": [{"properties": {"show": lit("true")}},
                             {"properties": {"text": lit(f"'{label}'"), "fontColor": col("#FFFFFF"), "fontSize": lit("9D"),
                                             "horizontalAlignment": lit("'left'")}, "selector": {"id": "default"}}]},
                "visualContainerObjects": {
                    "background": [{"properties": {"show": lit("false")}}],
                    "visualHeader": [{"properties": {"show": lit("false")}}],
                    "visualLink": [{"properties": {"show": lit("true"), "type": lit("'PageNavigation'"),
                                                   "navigationSection": lit(f"'{target}'")}}]}}}
        folder = DST / f"definition/pages/page{current:02d}/visuals/nav{n:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        save(folder / "visual.json", button)

def style_visual(v):
    vis = v["visual"]
    box = vis.setdefault("visualContainerObjects", {})
    box["background"] = [{"properties": {"show": lit("false")}}]
    box["border"] = [{"properties": {"show": lit("false")}}]
    box["visualHeader"] = [{"properties": {"show": lit("false")}}]
    for t in box.get("title", []):
        t["properties"]["fontColor"] = col(SUB)
        if vis["visualType"] == "card":
            t["properties"].update(fontSize=lit("11D"), titleWrap=lit("false"))
            text = t["properties"].get("text", {}).get("expr", {}).get("Literal", {})
            if "Cost Variance ex Contingency" in text.get("Value", ""):
                text["Value"] = text["Value"].replace("Cost Variance ex Contingency", "Cost Var. ex Cont.")
    if vis["visualType"] == "card":
        for item in vis.get("objects", {}).get("labels", []):
            item["properties"].update(color=col(INK), fontSize=lit("24D"))

SLICERS = {"field_name": "Field", "well_type": "Well type", "campaign_name": "Campaign"}

def style_slicer(v, x):
    vis = v["visual"]
    name = vis["query"]["queryState"]["Values"]["projections"][0]["field"]["Column"]["Property"]
    v["position"].update(x=x + 8, y=38, width=220, height=38)
    vis["visualContainerObjects"]["title"] = [{"properties": {"show": lit("false")}}]
    vis["visualContainerObjects"]["padding"] = [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}]
    return SLICERS.get(name, name.replace("_", " ").title())

def fpso(img):
    """Original FPSO silhouette, drawn here so there is no image licence to track."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = (190, 230, 245, 255)
    d.polygon([(22, 955), (218, 955), (202, 996), (44, 996)], fill=c)  # hull
    d.rectangle([36, 910, 62, 955], fill=c)  # accommodation
    d.rectangle([40, 896, 70, 904], fill=c)  # helideck
    for x, top in [(76, 924), (104, 912), (132, 930), (158, 918)]:  # topside modules
        d.rectangle([x, top, x + 20, 951], fill=c)
    d.line([(190, 955), (214, 848)], fill=c, width=4)  # flare boom
    d.ellipse([208, 834, 220, 850], fill=(255, 190, 90, 255))
    for x in (114, 166):  # cranes
        d.line([(x, 918), (x, 878), (x + 30, 892)], fill=c, width=3)
    for y in (1008, 1022, 1036):  # water
        d.line([(30 + y % 40, y), (200 - y % 30, y)], fill=c, width=2)
    fade = Image.new("L", (W, H), 0)
    f = ImageDraw.Draw(fade)
    for y in range(820, H):
        f.line([(0, y), (240, y)], fill=int(min(1, (y - 820) / 130) * 105))
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), fade))
    img.paste(layer, (0, 0), layer)

def main():
    logo = Image.open(SRC / RES / "bg01.png").convert("RGB").crop((24, 8, 84, 68))
    back = backdrop()
    blur = back.filter(ImageFilter.GaussianBlur(45))
    for n in range(1, 14):
        page = f"definition/pages/page{n:02d}"
        img = back.copy()
        glass(img, blur, (8, 8, 232, 1070), "#06263D", 0.72, 28)
        img.paste(logo, (20, 24), rounded((0, 0, 60, 60), 30).crop((0, 0, 60, 60)))
        fpso(img)
        d = ImageDraw.Draw(img)
        d.text((90, 40), "ATLAS ENERGY", font=font("seguisb.ttf", 17), fill="#FFFFFF")
        glass(img, blur, (252, 12, 1116, 80), "#FFFFFF", 0.68)
        d = ImageDraw.Draw(img)
        d.text((276, 24), load(SRC / page / "page.json")["displayName"], font=font("seguisb.ttf", 30), fill=INK)
        slicers = sorted((q for q in (SRC / page / "visuals").glob("*/visual.json")
                          if load(q)["visual"]["visualType"] == "slicer"), key=lambda q: load(q)["position"]["x"])
        slot = {q: 1886 - (len(slicers) - i) * 252 + 16 for i, q in enumerate(slicers)}
        for src in sorted((SRC / page / "visuals").glob("*/visual.json")):
            v = load(src)
            kind = v.get("visual", {}).get("visualType")
            if kind is None:
                continue
            if kind == "pageNavigator":
                nav(img, n, v["$schema"])
                old = DST / src.relative_to(SRC)
                old.unlink(missing_ok=True)
                if old.parent.exists():
                    old.parent.rmdir()
                continue
            else:
                move(v["position"])
                if kind != "actionButton":
                    style_visual(v)
                    if kind == "slicer":
                        label = style_slicer(v, slot[src])
                    p = v["position"]
                    card = kind == "card"
                    if kind == "slicer":
                        x = slot[src]
                        glass(img, blur, (x, 12, x + 236, 80), "#FFFFFF", 0.82, 16)
                        ImageDraw.Draw(img).text((x + 14, 16), label, font=font("seguisb.ttf", 16), fill=SUB)
                        save(DST / src.relative_to(SRC), v)
                        continue
                    glass(img, blur, (p["x"], p["y"], p["x"] + p["width"], p["y"] + p["height"]),
                          "#FFFFFF", 0.82 if card else 0.74, 26 if card else 20, clay=card)
            save(DST / src.relative_to(SRC), v)
        img.save(DST / RES / f"bg{n:02d}.png")
    theme = load(SRC / RES / "atlas_glass.json")
    theme.update(foreground=INK, foregroundNeutralSecondary=SUB)
    star = theme.setdefault("visualStyles", {}).setdefault("*", {}).setdefault("*", {})
    star["background"] = [{"show": False}]
    star["visualHeader"] = [{"show": False}]
    save(DST / RES / "atlas_glass.json", theme)
    print("restyled 13 pages")

if __name__ == "__main__":
    main()
