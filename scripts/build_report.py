"""Generate the Atlas Power BI report (PBIR): logo, glass backgrounds, pages, obs tables.
Run with Power BI Desktop CLOSED."""
import json
import shutil
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

PBI = Path(__file__).resolve().parents[1] / "powerbi"
REP, SEM = PBI / "Atlas Energy.Report", PBI / "Atlas Energy.SemanticModel"
RES, PAGES, ASSETS = REP / "StaticResources/RegisteredResources", REP / "definition/pages", PBI / "assets"
S = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
AMBER, TEAL, WHITE, NAVY = "#F2B551", "#4CC9C0", "#F1F5F9", "#0B2234"
shutil.copytree(REP, Path(tempfile.gettempdir()) / f"atlas_report_{int(time.time())}")
for p in (RES, ASSETS):
    p.mkdir(parents=True, exist_ok=True)

def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")

def font(size, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("seguisb.ttf" if bold else "segoeui.ttf"), size)

def make_logo(n=512):
    im = Image.new("RGBA", (1024, 1024)); d = ImageDraw.Draw(im)
    d.ellipse((40, 40, 984, 984), fill=NAVY, outline=AMBER, width=36)
    for box in ((190, 190, 834, 834), (360, 190, 664, 834)):
        d.ellipse(box, outline=TEAL, width=12)
    d.line((190, 512, 834, 512), fill=TEAL, width=12)
    d.line((322, 790, 512, 180, 702, 790), fill=WHITE, width=40, joint="curve")
    for a, b in (((370, 636), (610, 482)), ((414, 494), (654, 636)), ((414, 494), (610, 482)), ((370, 636), (654, 636))):
        d.line((a, b), fill=WHITE, width=22)
    d.polygon([(512, 90), (556, 190), (512, 228), (468, 190)], fill=AMBER)
    d.arc((170, 700, 854, 900), 20, 160, fill=AMBER, width=30)
    return im.resize((n, n), Image.LANCZOS)

LOGO = make_logo(); LOGO.save(ASSETS / "atlas_logo.png")

INK = "#12263F"
CARD = [("#1170E4", "#22B8F0"), ("#FF6A1A", "#FFA63D"), ("#00A58E", "#2FD3A5"), ("#7C4DFF", "#B27BFF"), ("#E0357A", "#FF6F91"), ("#0B4F8A", "#1C86C8")]

def gradient(w, h, colors):
    strip = Image.new("RGB", (len(colors), 1))
    for k, c in enumerate(colors):
        strip.putpixel((k, 0), tuple(int(c[j:j + 2], 16) for j in (1, 3, 5)))
    return strip.resize((w, h), Image.BILINEAR).convert("RGBA")

def base():
    bg = gradient(1920, 1080, ["#DCEFFF", "#F6F9FF", "#FFF0E0"])
    blobs = Image.new("RGBA", bg.size); d = ImageDraw.Draw(blobs)
    for box, c in (((-250, 650, 650, 1400), (255, 122, 26, 170)), ((1350, 500, 2150, 1300), (124, 77, 255, 110)),
                   ((500, 100, 1300, 800), (0, 184, 169, 110)), ((1500, -100, 2100, 500), (17, 112, 228, 130))):
        d.ellipse(box, fill=c)
    return Image.alpha_composite(bg, blobs.filter(ImageFilter.GaussianBlur(130)))

BASE = base()

def background(name, title, items):
    im = BASE.copy()
    im.paste(gradient(1920, 78, ["#06357A", "#1170E4", "#00A58E", "#FF7A1A"]), (0, 0))
    cards = 0
    for spec, (x, y, w, h) in items:
        box = (x, y, x + w, y + h)
        shade = Image.new("RGBA", im.size); ImageDraw.Draw(shade).rounded_rectangle((x, y + 6, x + w, y + h + 6), 18, fill=(18, 38, 63, 55))
        im = Image.alpha_composite(im, shade.filter(ImageFilter.GaussianBlur(9)))
        if spec[0] == "card":
            panel = gradient(w, h, CARD[cards % len(CARD)]); cards += 1
        else:
            panel = Image.alpha_composite(im.crop(box).filter(ImageFilter.GaussianBlur(30)), Image.new("RGBA", (w, h), (255, 255, 255, 205)))
        mask = Image.new("L", (w, h)); ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), 18, fill=255)
        im.paste(panel, (x, y), mask)
        edge = Image.new("RGBA", im.size); ImageDraw.Draw(edge).rounded_rectangle(box, 18, outline=(255, 255, 255, 230), width=2)
        im = Image.alpha_composite(im, edge)
    small = LOGO.resize((60, 60), Image.LANCZOS); im.paste(small, (24, 9), small)
    d = ImageDraw.Draw(im)
    d.text((98, 6), "ATLAS ENERGY", font=font(20, True), fill="#FFE1A8")
    d.text((98, 30), title, font=font(30, True), fill="#FFFFFF")
    im.convert("RGB").save(RES / name)

# ---- field + visual helpers ----
def col(t, c): return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}
def proj(f):
    if f[1:2] == ":":
        fn = int(f[0]); t, c = f[2:].rstrip("]").split("[")
        return {"field": {"Aggregation": {"Expression": col(t, c), "Function": fn}}, "queryRef": f"Agg{fn}({t}.{c})"}
    if "[" not in f:                                   # bare name = measure
        return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": f}}, "queryRef": f"_Measures.{f}"}
    t, c = f.rstrip("]").split("[")
    return {"field": col(t, c), "queryRef": f"{t}.{c}", "active": True}
def lit(v): return {"expr": {"Literal": {"Value": v}}}
def V(kind, title, **roles): return (kind, title, roles)
def card(m): return V("card", m[0], Values=[m[1]]) if isinstance(m, tuple) else V("card", m, Values=[m])
def bar(t, cat, *y): return V("clusteredBarChart", t, Category=[cat], Y=list(y))
def column(t, cat, *y): return V("clusteredColumnChart", t, Category=[cat], Y=list(y))
def line(t, cat, *y, series=None): return V("lineChart", t, Category=[cat], Y=list(y), **({"Series": [series]} if series else {}))
def donut(t, cat, y): return V("donutChart", t, Category=[cat], Y=[y])
def table(t, *f): return V("tableEx", t, Values=list(f))
def matrix(t, r, c, v): return V("pivotTable", t, Rows=[r], Columns=[c], Values=[v])

def visual(folder, i, kind, rect, title=None, roles=None, objects=None, container=None):
    x, y, w, h = rect
    vis = {"visualType": kind, "drillFilterOtherVisuals": True, "objects": objects or {}, "visualContainerObjects": dict(container or {})}
    if roles:
        vis["query"] = {"queryState": {k: {"projections": [proj(f) for f in v]} for k, v in roles.items()}}
    if title:
        vis["visualContainerObjects"]["title"] = [{"properties": {"show": lit("true"), "text": lit("'" + title.replace("'", "''") + "'")}}]
    if kind in ("tableEx", "pivotTable"):
        vis["objects"]["columnHeaders"] = [{"properties": {"autoSizeColumnWidth": lit("true"), "columnAdjustment": lit("'growToFit'")}}]
    if kind == "pageNavigator":
        ink = lambda c: {"solid": {"color": lit(f"'{c}'")}}
        states = (("default", "#FFFFFF", INK), ("hover", "#D8ECFF", INK), ("selected", "#1170E4", "#FFFFFF"))
        vis["objects"] = {"fill": [{"properties": {"show": lit("true")}}] + [{"properties": {"fillColor": ink(b), "transparency": lit("0D")}, "selector": {"id": k}} for k, b, f in states],
                          "text": [{"properties": {"show": lit("true")}}] + [{"properties": {"fontColor": ink(f), "fontSize": lit("11D")}, "selector": {"id": k}} for k, b, f in states]}
    vis["visualContainerObjects"]["visualHeader"] = [{"properties": {"show": lit("false")}}]
    if kind == "card":
        white = {"solid": {"color": lit("'#FFFFFF'")}}
        vis["objects"] = {"labels": [{"properties": {"color": white, "fontSize": lit("28D")}}], "categoryLabels": [{"properties": {"show": lit("false")}}]}
        vis["visualContainerObjects"]["title"][0]["properties"].update({"fontColor": white, "alignment": lit("'center'")})
    name = f"v{i:02d}"
    dump(folder / "visuals" / name / "visual.json", {"$schema": S + "visualContainer/2.4.0/schema.json", "name": name,
         "position": {"x": x, "y": y, "z": i, "width": w, "height": h, "tabOrder": i}, "visual": vis})

def grid(y, h, n):
    w = (1920 - 24 * 2 - 16 * (n - 1)) // n
    return [(24 + k * (w + 16), y, w, h) for k in range(n)]

FIELD, RIG, CAMP, WELL, PHASE = "dim_field[field_name]", "dim_drillship[drillship_name]", "dim_campaign[campaign_name]", "dim_well[well_name]", "dim_phase[phase_name]"
TYPE, SEQ, MONTH = "dim_well_type[well_type]", "dim_well[sequence_in_campaign]", "dim_date[month_start]"
COSTS = ("AFE Cost", "WCE Cost", "Actual Cost"); EFFECTS = ("Time Effect", "Rate Effect", "Other Effect"); HRS = ("Planned Hours", "Actual Hours")
STD = [FIELD, TYPE, CAMP]

# (title, slicers, KPI cards, rows of visuals, drillthrough field)
SPEC = [
 ("Executive Portfolio", STD, ["Wells Delivered", "Actual Cost", "Cost Variance ex Contingency %", "Hours Overrun %", "NPT %", "Recordable Incidents"],
  [[column("AFE vs WCE vs actual by field", FIELD, *COSTS), column("Planned vs actual hours by field", FIELD, *HRS), donut("Production BOE by field", FIELD, "Production BOE")],
   [table("Campaign portfolio (right-click to drill through)", CAMP, "Wells Delivered", "Hours Overrun %", "Actual Cost", "Cost Variance ex Contingency", "NPT %", "Cost of Delay (est.)"), donut("Actual cost by well type", TYPE, "Actual Cost")]], None),
 ("Campaign Performance", STD, ["Planned Hours", "Actual Hours", "Hours Overrun %", "AFE Cost", "Actual Cost"],
  [[column("Hours by campaign", CAMP, *HRS), column("Cost by campaign", CAMP, *COSTS)],
   [line("Learning curve: hours ratio by well sequence", SEQ, "Hours Ratio (Actual/Plan)"), table("Campaign scorecard", CAMP, "Hours Overrun %", "Cost Variance ex Contingency %", "NPT %", "P50 Attainment %"), column("Average delivery days", CAMP, "Avg Delivery Days")]], None),
 ("Phase Analysis", STD, ["P50 Attainment %", "P90 Attainment %", "Time Variance Hours", "NPT Hours", "Avg Injectivity Index"],
  [[bar("Hours lost or gained by phase", PHASE, "Time Variance Hours"), bar("Cost variance by phase", PHASE, "Cost Variance ex Contingency"), column("Injectivity index by field", FIELD, "Avg Injectivity Index")],
   [matrix("Overrun %: phase by well type", PHASE, TYPE, "Hours Overrun %"), table("Split by category and completion design", "dim_phase[category]", "dim_completion_design[design_name]", "Actual Hours", "Actual Cost")]], None),
 ("Rig Performance", STD, ["Hours Ratio (Actual/Plan)", "Hours Overrun %", "NPT %", "NPT Hours", "Avg Engine Health Index"],
  [[column("Hours ratio by drillship", RIG, "Hours Ratio (Actual/Plan)"), column("NPT hours by drillship", RIG, "NPT Hours"), column("Cost variance by drillship", RIG, "Cost Variance ex Contingency")],
   [line("Learning curve by drillship", SEQ, "Hours Ratio (Actual/Plan)", series=RIG), matrix("Hours ratio: drillship by field", RIG, FIELD, "Hours Ratio (Actual/Plan)")]], None),
 ("Cost: AFE, WCE, Actual", STD, ["AFE Cost", "WCE Cost", "Actual Cost", "Cost Variance", "WCE Abs % Error", "Cost Variance Reconciliation"],
  [[V("waterfallChart", "Cost variance bridge by phase", Category=[PHASE], Y=["Cost Variance"]), column("Time, rate and other effects by field", FIELD, *EFFECTS)],
   [column("WCE error by completion stage", "fact_wce_snapshot[completion_bucket]", "WCE Abs % Error"), matrix("Actual cost: category by field", "dim_cost_category[cost_category]", FIELD, "Actual Cost"), column("Cost of delay (est.) by field", FIELD, "Cost of Delay (est.)")]], None),
 ("NPT and Reliability", [FIELD, RIG, CAMP], ["NPT Hours", "NPT Events", "NPT %", "NPT Cost Impact (est.)", "Avg Engine Health Index"],
  [[bar("NPT hours by cause", "dim_npt_cause[cause_category]", "NPT Hours"), bar("NPT hours by phase", PHASE, "NPT Hours"), column("NPT by field", FIELD, "NPT Hours")],
   [line("Engine health index over time", MONTH, "Avg Engine Health Index", series=RIG), table("Work orders", RIG, "fact_work_order[wo_type]", "fact_work_order[priority]", "fact_work_order[status]", "fact_work_order[duration_hours]")]], None),
 ("Production and Injection", STD, ["Production BOE", "Revenue (est.)", "Delay Days", "Avg Delivery Days", "Cost of Delay (est.)"],
  [[line("Monthly production BOE by field", MONTH, "Production BOE", series=FIELD), line("Brent price", MONTH, "Avg Brent")],
   [bar("Delay days by well", WELL, "Delay Days"), table("Well delivery and value (right-click to drill through)", WELL, "dim_well[planned_first_rate_date]", "dim_well[actual_first_rate_date]", "Delay Days", "Production BOE", "Revenue (est.)")]], None),
 ("Well Integrity and Events", STD, ["Overdue Inspections", ("Inspections", "5:fact_integrity_inspection[inspection_id]"), ("Wells inspected", "2:fact_integrity_inspection[well_id]"), ("Wells with flow data", "2:fact_well_event[well_id]")],
  [[column("Overdue inspections by field", FIELD, "Overdue Inspections"), table("Inspections", WELL, "fact_integrity_inspection[inspection_type]", "fact_integrity_inspection[due_date]", "fact_integrity_inspection[result]", "fact_integrity_inspection[overdue_flag]")],
   [table("Flow events", WELL, "fact_well_event[event_date]", "fact_well_event[event_class]", "fact_well_event[event_state]", "fact_well_event[detection_lead_time_minutes]"), donut("Flow records by state", "fact_well_event[event_state]", "5:fact_well_event[event_minute_utc]")]], None),
 ("HSE", [FIELD, RIG], ["HSE Incidents", "Recordable Incidents", ("Hours lost", "0:fact_hse_incident[hours_lost]"), ("Rigs affected", "2:fact_hse_incident[drillship_id]")],
  [[column("Incidents by drillship", RIG, "HSE Incidents"), bar("Incidents by phase", PHASE, "HSE Incidents"), donut("Incidents by category", "dim_hse_category[hse_category]", "HSE Incidents")],
   [line("Incident trend", MONTH, "HSE Incidents"), matrix("Field by severity", FIELD, "fact_hse_incident[severity]", "HSE Incidents"), column("Hours lost by category", "dim_hse_category[hse_category]", "0:fact_hse_incident[hours_lost]")]], None),
 ("Data Trust", [], [("Sources monitored", "5:obs_freshness[source]"), ("Quality checks", "5:obs_dq_results[check_name]"), ("Pipeline runs", "5:obs_pipeline_runs[dag_id]"), ("Incidents logged", "5:obs_incidents[incident_id]")],
  [[donut("Quality checks by status", "obs_dq_results[status]", "5:obs_dq_results[check_name]"), column("Pipeline runs by DAG", "obs_pipeline_runs[dag_id]", "5:obs_pipeline_runs[task_id]"), column("Freshness lag (seconds)", "obs_freshness[source]", "0:obs_freshness[lag_seconds]")],
   [table("Source freshness", "obs_freshness[source]", "obs_freshness[status]", "obs_freshness[last_event_ts]", "obs_freshness[lag_seconds]", "obs_freshness[checked_at]"),
    table("Data quality results", "obs_dq_results[layer]", "obs_dq_results[dataset]", "obs_dq_results[check_name]", "obs_dq_results[status]", "obs_dq_results[checked_at]")],
   [table("Pipeline runs", "obs_pipeline_runs[dag_id]", "obs_pipeline_runs[task_id]", "obs_pipeline_runs[status]", "obs_pipeline_runs[start_ts]", "obs_pipeline_runs[rows_out]"),
    table("Incidents", "obs_incidents[incident_id]", "obs_incidents[title]", "obs_incidents[time_to_detect_seconds]", "obs_incidents[time_to_resolve_seconds]")]], None),
 ("Campaign Detail", [], ["Wells Delivered", "Actual Cost", "Cost Variance ex Contingency", "Hours Overrun %", "NPT Hours"],
  [[column("Cost by well", WELL, *COSTS), column("Hours by well", WELL, *HRS)],
   [table("Wells (right-click to drill to well)", WELL, TYPE, RIG, "Actual Hours", "Hours Overrun %", "Actual Cost", "NPT Hours"), donut("NPT by cause", "dim_npt_cause[cause_category]", "NPT Hours")]], CAMP),
 ("Well Detail", [], ["Actual Hours", "Hours Overrun %", "Actual Cost", "Cost Variance ex Contingency", "NPT Hours", "Production BOE"],
  [[bar("Planned vs actual hours by phase", PHASE, *HRS), bar("AFE vs WCE vs actual by phase", PHASE, *COSTS)],
   [table("Phases (right-click to drill to phase)", PHASE, "Actual Hours", "Time Variance Hours", "Actual Cost", "NPT Hours"), line("Production BOE", MONTH, "Production BOE")]], WELL),
 ("Phase Detail", [], ["Planned Hours", "Actual Hours", "Actual Cost", "Cost Variance ex Contingency", "NPT Hours"],
  [[column("Cost by category", "dim_cost_category[cost_category]", "Actual Cost"), bar("NPT by cause", "dim_npt_cause[cause_category]", "NPT Hours")],
   [table("Daily operations", WELL, "fact_daily_operations[report_date]", "fact_daily_operations[activity_code]", "fact_daily_operations[activity_state]", "fact_daily_operations[activity_hours]"), column("Actual hours by drillship", RIG, "Actual Hours")]], PHASE),
]

order = []
shutil.rmtree(PAGES)
for n, (title, slicers, cards, rows, drill) in enumerate(SPEC, 1):
    pid = f"page{n:02d}"; order.append(pid); folder = PAGES / pid
    items, top = [], 132
    if cards:
        items += [(card(m), r) for m, r in zip(cards, grid(top, 116, len(cards)))]; top += 130
    height = (1066 - top - 16 * (len(rows) - 1)) // len(rows)
    for k, row in enumerate(rows):
        items += list(zip(row, grid(top + k * (height + 16), height, len(row))))
    background(f"bg{n:02d}.png", title, items)
    for i, ((kind, vtitle, roles), (x, y, w, h)) in enumerate(items):
        visual(folder, i, kind, (x + 6, y + 6, w - 12, h - 12), vtitle, roles)
    i = len(items)
    for k, f in enumerate(slicers):
        visual(folder, i, "slicer", (1920 - 24 - 250 * (len(slicers) - k), 6, 240, 68), None, {"Values": [f]},
               {"data": [{"properties": {"mode": lit("'Dropdown'")}}]},
               {"background": [{"properties": {"show": lit("true"), "color": {"solid": {"color": lit("'#FFFFFF'")}}, "transparency": lit("5D")}}]}); i += 1
    if drill:
        visual(folder, i, "actionButton", (1790, 20, 100, 44), objects={"icon": [{"properties": {"shapeType": lit("'back'"), "lineColor": {"solid": {"color": lit("'#FFFFFF'")}}}, "selector": {"id": "default"}}]},
               container={"visualLink": [{"properties": {"show": lit("true"), "type": lit("'Back'")}}]}); i += 1
    else:
        visual(folder, i, "pageNavigator", (24, 84, 1872, 40))
    page = {"$schema": S + "page/2.1.0/schema.json", "name": pid, "displayName": title, "displayOption": "FitToPage", "width": 1920, "height": 1080,
            "objects": {"background": [{"properties": {"transparency": lit("0D"), "image": {"image": {"name": lit(f"'bg{n:02d}.png'"),
                "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": f"bg{n:02d}.png"}}},
                "scaling": lit("'Fit'")}}}}]}}
    if drill:
        expr = col(*drill.rstrip("]").split("["))
        page["visibility"] = "HiddenInViewMode"
        page["filterConfig"] = {"filters": [{"name": f"f{pid}", "field": expr, "type": "Categorical", "howCreated": "Drillthrough"}]}
        page["pageBinding"] = {"name": f"b{pid}", "type": "Drillthrough", "parameters": [{"name": f"p{pid}", "boundFilter": f"f{pid}", "fieldExpr": expr}]}
    dump(folder / "page.json", page)
dump(PAGES / "pages.json", {"$schema": S + "pagesMetadata/1.0.0/schema.json", "pageOrder": order, "activePageName": order[0]})

# ---- theme ----
def solid(c): return {"solid": {"color": c}}
axis = [{"labelColor": solid(INK), "titleColor": solid(INK), "fontSize": 11}]
tables = {"columnHeaders": [{"backColor": solid("#0B5FA5"), "fontColor": solid("#FFFFFF"), "fontSize": 12}],
          "rowHeaders": [{"fontColor": solid(INK), "backColor": solid("#FFFFFF"), "fontSize": 12}],
          "values": [{"backColorPrimary": solid("#FFFFFF"), "backColorSecondary": solid("#EEF6FF"), "fontColorPrimary": solid(INK), "fontColorSecondary": solid(INK), "fontSize": 12}],
          "grid": [{"rowPadding": 7, "gridHorizontalColor": solid("#D5E3F2")}]}
dump(RES / "atlas_glass.json", {"name": "Atlas Glass", "dataColors": ["#1170E4", "#FF7A1A", "#00B8A9", "#E83E8C", "#7C4DFF", "#FFB000", "#2EC27E", "#5C6B7A"],
    "foreground": INK, "background": "#FFFFFF", "tableAccent": "#1170E4", "good": "#0E8F5B", "neutral": "#FFB000", "bad": "#D62D48",
    "textClasses": {"title": {"fontFace": "Segoe UI Semibold", "fontSize": 13, "color": INK}, "label": {"fontFace": "Segoe UI", "fontSize": 11, "color": INK}, "callout": {"fontSize": 28, "color": INK}},
    "visualStyles": {"*": {"*": {"background": [{"show": False}], "border": [{"show": False}], "categoryAxis": axis, "valueAxis": axis, "legend": [{"labelColor": solid(INK), "fontSize": 11}]}},
        "tableEx": {"*": tables}, "pivotTable": {"*": tables},
        "slicer": {"*": {"items": [{"fontColor": solid(INK), "background": solid("#FFFFFF"), "textSize": 11}], "header": [{"fontColor": solid(INK), "textSize": 11}]}}}})
rj = REP / "definition/report.json"; r = json.loads(rj.read_text(encoding="utf-8-sig"))
r["themeCollection"]["customTheme"] = {"name": "atlas_glass.json", "reportVersionAtImport": r["themeCollection"]["baseTheme"]["reportVersionAtImport"], "type": "RegisteredResources"}
items = [{"name": "atlas_glass.json", "path": "atlas_glass.json", "type": "CustomTheme"}] + [{"name": p.name, "path": p.name, "type": "Image"} for p in sorted(RES.glob("bg*.png"))]
r["resourcePackages"] = [x for x in r["resourcePackages"] if x["name"] != "RegisteredResources"] + [{"name": "RegisteredResources", "type": "RegisteredResources", "items": items}]
dump(rj, r)

# ---- obs tables for Data Trust ----
OBS = {"freshness": "source:string,last_event_ts:dateTime,lag_seconds:int64,status:string,checked_at:dateTime",
       "dq_results": "dataset:string,layer:string,check_name:string,status:string,checked_at:dateTime",
       "pipeline_runs": "dag_id:string,task_id:string,status:string,start_ts:dateTime,rows_out:int64",
       "incidents": "incident_id:string,title:string,time_to_detect_seconds:int64,time_to_resolve_seconds:int64"}
for t, spec in OBS.items():
    cols = [c.split(":") for c in spec.split(",")]
    body = f"table obs_{t}\n\n" + "".join(f"\tcolumn {c}\n\t\tdataType: {d}\n\t\tsummarizeBy: none\n\t\tsourceColumn: {c}\n\n" for c, d in cols)
    names = ",".join(f'"{c}"' for c, _ in cols)
    body += (f"\tpartition obs_{t} = m\n\t\tmode: import\n\t\tsource = let S = PostgreSQL.Database(PgServer, PgDatabase), "
             f'T = S{{[Schema="obs",Item="{t}"]}}[Data], R = Table.SelectColumns(T,{{{names}}}) in R\n')
    tmdl = SEM / f"definition/tables/obs_{t}.tmdl"
    if not tmdl.exists():
        tmdl.write_text(body, encoding="utf-8")
    model = SEM / "definition/model.tmdl"; text = model.read_text(encoding="utf-8-sig")
    if f"ref table obs_{t}" not in text:
        model.write_text(text.rstrip() + f"\nref table obs_{t}\n", encoding="utf-8")
print("pages:", len(order), "visuals:", len(list(PAGES.rglob("visual.json"))))
