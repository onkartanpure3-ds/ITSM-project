"""
Independent check of the dashboard numbers + a static preview image.

Reads ITSM_Tickets_Log.xlsx, recomputes the same metrics the Power BI report uses
(Resolution Hours, SLA Status, KPIs), asserts they match the expected values, and
renders screenshots/preview_python_rendered.png.

NOTE: the PNG is rendered with matplotlib. It is a preview of the data and layout,
NOT a screenshot of Power BI.

Usage (from the project folder):  python scripts/validate_kpis_and_preview.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
df = pd.read_excel(ROOT / "ITSM_Tickets_Log.xlsx", sheet_name="Tickets")

# ---- Same logic as the Power Query custom columns ----
df["Resolution Hours"] = (df["Resolved_Date"] - df["Created_Date"]).dt.total_seconds() / 3600
def sla(r):
    if pd.isna(r["Resolution Hours"]):
        return "Pending"
    return "Met SLA" if r["Resolution Hours"] <= r["SLA_Target_Hours"] else "Breached SLA"
df["SLA Status"] = df.apply(sla, axis=1)

# ---- Same logic as the DAX measures ----
total = len(df)
open_t = int((df["Status"] == "Open").sum())
in_prog = int((df["Status"] == "In Progress").sum())
closed = int((df["Status"] == "Closed").sum())
met = int((df["SLA Status"] == "Met SLA").sum())
compliance = met / closed if closed else 0.0
avg_by_cat = (df.dropna(subset=["Resolution Hours"])
                .groupby("Category")["Resolution Hours"].mean().sort_values())

# ---- Validation against the numbers documented in the README ----
assert total == 8 and open_t == 1 and in_prog == 1 and closed == 6
assert met == 3 and abs(compliance - 0.5) < 1e-9
assert df.loc[df.Ticket_ID == "INC-102", "Resolution Hours"].iloc[0] == 27.75
assert df.loc[df.Ticket_ID == "INC-108", "SLA Status"].iloc[0] == "Met SLA"
print("All KPI checks passed")
print(df[["Ticket_ID", "Resolution Hours", "SLA_Target_Hours", "SLA Status"]].to_string(index=False))
print(f"Total={total} Open={open_t} InProgress={in_prog} Closed={closed} SLA compliance={compliance:.0%}")

# ---- Preview rendering (palette: blue/orange/aqua, validated slots 1-3) ----
INK, INK2, GRID, SURF = "#191919", "#666666", "#e7e7e7", "#ffffff"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
plt.rcParams["font.family"] = "DejaVu Sans"

fig = plt.figure(figsize=(16, 9), facecolor=SURF)
fig.text(0.04, 0.945, "ITSM Operational Governance Dashboard", fontsize=22, fontweight="bold", color=INK)
fig.text(0.04, 0.905, "Preview rendered with Python from ITSM_Tickets_Log.xlsx (not a Power BI screenshot)",
         fontsize=11, color=INK2)

# KPI tiles
tiles = [("Total Tickets", f"{total}"), ("Open Tickets", f"{open_t}"), ("% SLA Compliance", f"{compliance:.0%}")]
for i, (label, value) in enumerate(tiles):
    ax = fig.add_axes([0.04 + i * 0.235, 0.74, 0.22, 0.13]); ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, fc="#f9f9f9", ec=GRID, lw=1))
    ax.text(0.08, 0.68, label, fontsize=12, color=INK2, transform=ax.transAxes)
    ax.text(0.08, 0.18, value, fontsize=30, fontweight="bold", color=INK, transform=ax.transAxes)

# Donut: tickets by status, direct labels
ax = fig.add_axes([0.04, 0.36, 0.22, 0.32])
vals = [open_t, in_prog, closed]; names = ["Open", "In Progress", "Closed"]
wedges, _ = ax.pie(vals, colors=[ORANGE, AQUA, BLUE], startangle=90, counterclock=False,
                   wedgeprops=dict(width=0.38, edgecolor=SURF, linewidth=3))
ax.text(0, 0, f"{total}\ntickets", ha="center", va="center", fontsize=14, color=INK)
ax.set_title("Tickets by Status", fontsize=14, fontweight="bold", color=INK, loc="left")
ax.legend(wedges, [f"{n}: {v}" for n, v in zip(names, vals)], loc="center left",
          bbox_to_anchor=(1.12, 0.5), frameon=False, fontsize=12, labelcolor=INK)

# Bar: average resolution hours by category (single series, direct labels)
ax = fig.add_axes([0.64, 0.37, 0.33, 0.30])
bars = ax.barh(avg_by_cat.index, avg_by_cat.values, color=BLUE, height=0.55)
for b, v in zip(bars, avg_by_cat.values):
    ax.text(v + 0.5, b.get_y() + b.get_height() / 2, f"{v:.1f}", va="center", fontsize=10, color=INK)
ax.set_title("Avg Resolution Hours by Category", fontsize=14, fontweight="bold", color=INK, loc="left")
ax.tick_params(colors=INK2, labelsize=9); ax.set_xlim(0, avg_by_cat.max() * 1.18)
for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#c2c2c2"); ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)

# Table: ticket log
ax = fig.add_axes([0.04, 0.02, 0.93, 0.31]); ax.axis("off")
ax.set_title("Ticket Log (slicers: Priority, Assigned_To)", fontsize=14, fontweight="bold", color=INK, loc="left")
cols = ["Ticket_ID", "Category", "Priority", "Assigned_To", "Status", "Resolution Hours", "SLA Target", "SLA Status"]
cells = [[r["Ticket_ID"], r["Category"], r["Priority"], r["Assigned_To"], r["Status"],
          "-" if pd.isna(r["Resolution Hours"]) else f"{r['Resolution Hours']:.2f}",
          r["SLA_Target_Hours"], r["SLA Status"]]
         for _, r in df.iterrows()]
tbl = ax.table(cellText=cells, colLabels=cols, loc="upper center", cellLoc="left")
tbl.auto_set_font_size(False); tbl.set_fontsize(11); tbl.scale(1, 1.5)
tbl.auto_set_column_width(col=list(range(8)))
for (r, c), cell in tbl.get_celld().items():
    cell.set_edgecolor(GRID)
    if r == 0:
        cell.set_facecolor("#f1f1f1"); cell.set_text_props(fontweight="bold", color=INK)
    else:
        cell.set_text_props(color=INK)

out = ROOT / "screenshots" / "preview_python_rendered.png"
fig.savefig(out, dpi=110, facecolor=SURF)
print("Saved", out)
