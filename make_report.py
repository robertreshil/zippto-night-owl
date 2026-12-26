#!/usr/bin/env python3
"""Build report.pdf (and docs/report.pdf) from data/summary.json.
Uses matplotlib only, so the report is reproducible without extra installs."""
import json, os, shutil, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(ROOT, "data", "summary.json")))
NAVY, ACC, BAD, GOOD, MUT = "#14213d", "#2456c8", "#c0392b", "#1e8449", "#5b6b82"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#ccd4e0",
                     "axes.labelcolor": NAVY, "text.color": NAVY,
                     "xtick.color": MUT, "ytick.color": MUT})


def inr(v, dec=2):
    sign = "-" if v < 0 else ""
    s = f"{abs(v):.{dec}f}"
    if "." in s:
        whole, frac = s.split(".")
    else:
        whole, frac = s, ""
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return f"{sign}Rs {whole}" + (f".{frac}" if dec else "")


def page(pdf, title, subtitle=None):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.patch.set_facecolor("white")
    fig.text(0.07, 0.95, title, fontsize=17, fontweight="bold", color=NAVY, va="top")
    if subtitle:
        fig.text(0.07, 0.918, subtitle, fontsize=9.5, color=MUT, va="top")
    fig.text(0.07, 0.035, "Zippto Night Owl · India AI Open Round 2 · Data Analyst (Gen AI), Build",
             fontsize=7.5, color=MUT)
    return fig


def body(fig, text, y=0.885, size=10, lh=0.0215, x=0.07, width=96):
    for para in text.strip().split("\n"):
        if para.startswith("## "):
            y -= 0.012
            fig.text(x, y, para[3:], fontsize=12, fontweight="bold", color=NAVY, va="top")
            y -= lh * 1.35
        elif para.strip() == "":
            y -= lh * 0.55
        else:
            for line in textwrap.wrap(para, width=width):
                fig.text(x, y, line, fontsize=size, va="top", color=NAVY)
                y -= lh
    return y


def table(fig, rows, col_widths, y, fontsize=8.6, header=True, row_h=0.026):
    x0 = 0.07
    for i, row in enumerate(rows):
        x = x0
        if i == 0 and header:
            fig.patches.append(plt.Rectangle((x0, y - row_h + 0.006),
                               sum(col_widths), row_h, transform=fig.transFigure,
                               facecolor="#e9eef8", edgecolor="none", zorder=0))
        for j, cell in enumerate(row):
            fig.text(x + 0.006, y, str(cell), fontsize=fontsize, va="top",
                     fontweight="bold" if (i == 0 and header) else "normal",
                     color=NAVY)
            x += col_widths[j]
        y -= row_h
    return y


def finish(pdf, fig):
    pdf.savefig(fig); plt.close(fig)


mn, md = S["margin_night"], S["margin_day"]
exp, G = S["experiment"], S["experiment"]["groups"]
city = S["city_night_margin"]

with PdfPages(os.path.join(ROOT, "report.pdf")) as pdf:
    # ---------- cover ----------
    fig = plt.figure(figsize=(8.27, 11.69)); fig.patch.set_facecolor(NAVY)
    fig.text(0.08, 0.88, "Zippto Night Owl", fontsize=34, fontweight="bold", color="white")
    fig.text(0.08, 0.835, "Are late-night orders making or losing money?",
             fontsize=16, color="#ffd166")
    fig.text(0.08, 0.78, "India AI Open · Round 2 · Data Analyst (Gen AI) · Build\n"
             "Midnight–4 AM delivery in 4 cities, 8 weeks since launch (28 Sep–22 Nov 2026)",
             fontsize=11, color="#c9d6f2", linespacing=1.7)
    fig.text(0.08, 0.63, "VERDICT", fontsize=12, fontweight="bold", color="#ffd166")
    fig.text(0.08, 0.60,
             "Night orders lose Rs 21.52 per order.\n"
             "Day orders make Rs 97.17 per order.\n\n"
             "Bengaluru is almost break-even (-Rs 1.77/order). Hyderabad (-Rs 52.14)\n"
             "and Gurugram (-Rs 50.65) lose heavily because 4 night stores stay open\n"
             "for roughly half Bengaluru's night volume.\n\n"
             "Free night delivery lifted orders +14.85%, but it bought frequency\n"
             "from existing night users, not new users, the lift faded to ~0% by\n"
             "week 8, and margin per assigned user fell. Do not roll it out as-is.",
             fontsize=12.5, color="white", linespacing=1.65, va="top")
    fig.text(0.08, 0.10, "316,981 cleaned delivered orders (16 weeks) · 173,726 since launch · "
             "29,343 night orders\nDashboard and reproducible code/SQL are in the linked repository.",
             fontsize=9.5, color="#c9d6f2", linespacing=1.6)
    finish(pdf, fig)

    # ---------- M6 CFO memo (1 page) ----------
    fig = page(pdf, "CFO memo (M6) — one page", "Decision, three pieces of evidence, and the risks")
    y = body(fig, """
## Decision
Do not keep midnight–4 AM delivery in all 4 cities in its current form. Keep Bengaluru (and Mumbai only with a fee/volume fix), pause or shrink night stores in Hyderabad and Gurugram, and stop blanket free night delivery. Re-test only with a targeted offer and a hard margin gate.
## Evidence 1 — Night unit economics are negative, day is strongly positive
Since launch, night contribution is -Rs 21.52/order on 29,343 orders (a Rs 6.32 lakh loss over 8 weeks), while day contribution is +Rs 97.17/order. Night orders earn Rs 48.71/order before store cost, but keeping 16 stores open costs Rs 70.23/night order. Break-even needs about 755 night orders/night versus 524 actual (+44%), or +Rs 21.52/order from fees, basket size or cost cuts.
## Evidence 2 — The loss is a fixed-cost / density problem, not a basket problem
Night AOV is similar across cities (Rs 471–478) and margin before store cost is Rs 47.68–49.65/order everywhere. What differs is orders per store-night: Bengaluru 10,070 night orders spread Rs 5,15,200 of store cost thinly (-Rs 1.77/order); Hyderabad 5,061 and Gurugram 5,239 orders carry the same Rs 5,15,200 each (-Rs 52.14 and -Rs 50.65/order). Fewer night stores in thin cities attacks the actual cause.
## Evidence 3 — Free delivery buys fading frequency, at a margin cost
Free delivery raised night orders per assigned user from 0.6501 to 0.7467 (+14.85%, 95% CI +9.99% to +19.72%). But conversion was flat (21.53% vs 21.18%, p = 0.38), weekly lift fell from +36.6% in week 1 to about 0% in week 8, and margin before store cost per assigned user was Rs 27.82 versus Rs 40.30 in control. We paid Rs 25 on every free-group night order to get extra orders that were already coming from habitual users (85.72% of night customers ordered 2+ times).
## Risks and what would change my mind
Night users show no daytime halo: they order in the day at the same rate as non-night users (3.44 vs 3.44 day orders/customer since launch), so churn/retention claims need direct evidence, not assumption. Refunds are worse at night (2.72% of GMV vs 1.81% day); refund-adjusted night margin is about -Rs 24.36/order. Closing stores could hurt the 80.31% night on-time rate and the habit base. I would reverse this if a city sustains break-even orders/night for 4 weeks, or a targeted fee/minimum-basket test holds volume while adding at least Rs 22/order.
""")
    finish(pdf, fig)

    # ---------- M1 ----------
    fig = page(pdf, "M1 · Data quality", "Every issue found, rows affected, the fix, counts before and after")
    y = body(fig, """
Raw orders.csv has 340,249 rows (3 Aug–22 Nov 2026): 321,328 DELIVERED, 10,128 REFUNDED and 8,793 CANCELLED. Cleaning removes duplicates and test orders, standardises city, and converts every timestamp to IST. Cancelled orders are excluded from delivered answers; refunds are kept as separate negative rows linked to their base order.
""", y=0.885)
    rows = [["Issue", "Rows affected", "Fix"],
            ["Duplicate order_id rows", "3,702 extra rows", "Keep 1 copy (app row preferred)"],
            ["  of which DELIVERED / REFUNDED / CANCELLED", "3,477 / 123 / 102", "Same amounts; 1,547 pairs cross-system"],
            ["UTC timestamps (legacy_pos, 'Z')", "102,224 raw rows", "Convert UTC to IST (+5:30)"],
            ["Non-canonical city spellings", "102,359 raw rows", "Map 13 spellings to 4 cities"],
            ["Test orders (is_test, GMV = Rs 1)", "917 raw / 900 unique", "Remove; customer not in customers"],
            ["Refunds as negative rows", "10,128 raw / 10,005 clean", "Link by order_id minus '-R'"],
            ["Cancelled orders", "8,793 raw / 8,661 clean", "Exclude from delivered answers"]]
    y = table(fig, rows, [0.36, 0.24, 0.30], y - 0.01)
    y = body(fig, """
## Why each fix matters
Duplicates: the same order often appears once from the app (IST) and once from legacy_pos (UTC) for the same instant, sometimes with a different city spelling. Counting both inflates orders and GMV. After de-duplication: 336,547 rows. After removing 900 test orders: 335,647 rows = 316,981 delivered + 10,005 refunds + 8,661 cancelled.
UTC/IST mix: 102,224 legacy_pos rows are stamped in UTC. For a midnight–4 AM window this is decisive: an unconverted 19:00 UTC order is really 00:30 IST (night), and an unconverted 00:30 UTC order is really 06:00 IST (day). All timestamps were converted to IST before any night/day split.
City spellings: Bombay/mumbai, Bangalore/BLR/'bengaluru ' (trailing space), Gurgaon/gurugram and Hyd/'hyderabad ' map to Mumbai, Bengaluru, Gurugram and Hyderabad. Without this, city GMV and city margin split into 13 fake cities.
Refunds: every refund row's order_id is the base order_id + '-R', the amount is negative (20–100% of base GMV, median 60%), and the refund timestamp is exactly base time + 6 hours. So refunds are classified by the base order's city, night/day and launch period. Classifying by the refund's own timestamp would count 1,485 night refunds since launch instead of the correct 1,357, and would push late-evening refunds into the night bucket.
Test orders: GMV is exactly Rs 1, is_test is true, and the customer_id does not exist in customers.csv. All 900 unique test orders are removed before every answer.
Sanity checks: no night orders exist before launch; there are zero orders between 04:00 and 06:00 IST since launch (a dead gap between night close and day open); every clean refund links to a delivered base order (0 unmatched).
""", y=y - 0.015)
    finish(pdf, fig)

    # ---------- M2 ----------
    fig = page(pdf, "M2 · Unit economics", "Contribution margin per order by hour band and city, since launch")
    y = body(fig, """
Formula (cost sheet): net revenue = 22% x (GMV - discount) + delivery fee. Contribution = net revenue - rider cost by IST hour (night Rs 58, day mostly Rs 34) - Rs 7 packaging - night store cost. Night store cost is 16 night-enabled stores x Rs 2,300 x 56 nights = Rs 20,60,800, including store-nights with no orders. In the dashboard it is allocated over each city-night's orders; no city-night had zero orders, so allocated and total views reconcile exactly.
""", y=0.885)
    rows = [["Per order (Rs)", "Night 00-04", "Day (all other)"],
            ["Orders", "29,343", "1,44,383"],
            ["AOV (GMV)", "475.08", "575.30"],
            ["Net revenue", f"{mn['net_revenue']/mn['orders']:.2f}", f"{md['net_revenue']/md['orders']:.2f}"],
            ["Rider cost", f"-{mn['rider_cost']/mn['orders']:.2f}", f"-{md['rider_cost']/md['orders']:.2f}"],
            ["Packaging", "-7.00", "-7.00"],
            ["Margin before store cost", f"{mn['margin_before_store_per_order']:.2f}", f"{md['margin_before_store_per_order']:.2f}"],
            ["Night store cost", f"-{mn['store_cost_per_order']:.2f}", "0.00"],
            ["CONTRIBUTION MARGIN", f"{mn['margin_per_order']:.2f}", f"{md['margin_per_order']:.2f}"],
            ["Refund-adjusted sensitivity*", f"{S['margin_per_order_refund_adj_night']:.2f}", f"{S['margin_per_order_refund_adj_day']:.2f}"]]
    y = table(fig, rows, [0.42, 0.24, 0.24], y - 0.01)
    y = body(fig, """
*Sensitivity, not the headline: headline margin follows the cost-sheet formula on delivered orders. The sensitivity also reverses the 22% goods margin on refunded GMV (night refunds Rs 3,78,904; day refunds Rs 15,03,964 since launch). It does not deduct the full refund, because GMV itself was never counted as revenue - only the 22% margin was.
## Are night orders margin-positive? No.
Each night order contributes Rs 48.71 before store cost, so the marginal order is profitable; the night operation is not, because fixed store cost adds Rs 70.23/order. Total night contribution since launch is -Rs 6,31,513. Three equivalent break-even statements: +44% night orders/night (524 to ~755), +Rs 21.52/order in fees or cost savings, or night AOV rising by about Rs 98 to roughly day level (Rs 573) at the same discount/fee mix. Charging every night order the Rs 25 control-group fee (ending free delivery) would add about Rs 13.42/order and still leave night at about -Rs 8.10/order, before any volume loss.
""", y=y - 0.015)
    ax = fig.add_axes([0.10, 0.085, 0.80, 0.12])
    cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    vals = [city[c]["margin_per_order"] for c in cities]
    ax.bar(cities, vals, color=[BAD if v < -20 else "#e67e22" for v in vals])
    ax.axhline(0, color=NAVY, lw=1)
    ax.set_ylabel("Night margin Rs/order"); ax.set_title("Night margin by city: density, not basket, is the problem", fontsize=10)
    for i, v in enumerate(vals):
        ax.text(i, v - 2.5, f"{v:.2f}", ha="center", fontsize=9, color=BAD)
    finish(pdf, fig)

    # ---------- M2b city/hour ----------
    fig = page(pdf, "M2 (continued) · Where the loss sits", "City density and hour-band margin")
    rows = [["City", "Night orders", "Orders/night", "AOV", "Before store", "Store/order", "Margin/order"],
            *[[c, f"{city[c]['orders']:,}", f"{city[c]['orders']/56:.0f}", f"{city[c]['aov']:.0f}",
               f"{city[c]['margin_before_store_per_order']:.2f}",
               f"{city[c]['store_cost_per_order']:.2f}",
               f"{city[c]['margin_per_order']:.2f}"] for c in cities]]
    y = table(fig, rows, [0.15, 0.14, 0.13, 0.09, 0.14, 0.12, 0.13], 0.885)
    y = body(fig, """
Every city has 4 night-enabled stores, so every city carries the same Rs 5,15,200 store cost over 56 nights. Bengaluru needs about 186 night orders/night to break even and does 180; Mumbai needs about 192 and does 160; Gurugram needs about 193 and does 94; Hyderabad needs about 185 and does 90. Halving night stores in Hyderabad/Gurugram (if service levels held) would roughly halve their store cost per order and move them close to Mumbai's position; keeping only Bengaluru + Mumbai at night would cut the 8-week night loss from Rs 6.32 lakh to about Rs 1.02 lakh before any demand transfer.
## Hour bands
Margin before store cost is Rs 48.71/order in the night band (00-04, rider Rs 58), about Rs 97-98/order in the main day band (06-22, rider Rs 34) and about Rs 90/order late evening (22-24, rider Rs 42). There are no orders at all between 04:00 and 06:00. Night AOV is flat by hour (Rs 473-477) and night volume decays through the night (12,281 orders in hour 00 versus 2,963 in hour 03), which raises the question of whether the last hour(s) earn their store cost: hour 03 contributes only about 53 orders/night across all 16 stores.
""", y=y - 0.02)
    hourly = pd.DataFrame(S["hourly"])
    ax = fig.add_axes([0.09, 0.06, 0.83, 0.30])
    ax.bar(hourly.hour, hourly.orders, color=[BAD if h < 4 else ACC for h in hourly.hour])
    ax.set_xlabel("Hour of day (IST)"); ax.set_ylabel("Orders since launch")
    ax.set_title("Orders by hour since launch (red = night; no orders 04:00-06:00)", fontsize=10)
    ax.set_xticks(range(0, 24, 2))
    finish(pdf, fig)

    # ---------- M3 answers ----------
    fig = page(pdf, "M3 · The 12 questions — answer table",
               "Each answer with its query in queries.sql (Q1-Q12) and in answers.csv / answers.md")
    ans = pd.read_csv(os.path.join(ROOT, "answers.csv"))
    rows = [["Q", "Question", "Answer"]]
    for _, r in ans.iterrows():
        q = "\n".join(textwrap.wrap(str(r.question), 34))
        a = "\n".join(textwrap.wrap(str(r.answer), 52))
        rows.append([int(r.q), q, a])
    y = 0.885
    for i, row in enumerate(rows):
        lines = max(str(row[1]).count("\n"), str(row[2]).count("\n")) + 1
        h = 0.020 * lines + 0.008
        if i == 0:
            fig.patches.append(plt.Rectangle((0.07, y - h + 0.012), 0.86, h,
                               transform=fig.transFigure, facecolor="#e9eef8",
                               edgecolor="none", zorder=0))
        fig.text(0.076, y, str(row[0]), fontsize=8.6, va="top",
                 fontweight="bold" if i == 0 else "normal")
        fig.text(0.115, y, str(row[1]), fontsize=8.6, va="top", linespacing=1.45)
        fig.text(0.455, y, str(row[2]), fontsize=8.6, va="top", linespacing=1.45,
                 fontweight="bold" if i > 0 else "bold")
        y -= h
    y = body(fig, """
Reading notes: Q2 net GMV subtracts refunds linked to base orders since launch. Q5 on-time is not like-for-like: the night promise is 15 minutes and the day promise is 10 minutes; actual average delivery is slower at night (12.51 vs 9.12 minutes) yet more often inside the looser promise. Q9 refund rate classifies refunds by the base order. Q12 divides by all assigned users, including users who never ordered at night.
""", y=y - 0.01, size=9)
    finish(pdf, fig)

    # ---------- M4 experiment ----------
    fig = page(pdf, "M4 · Experiment readout", "Free night delivery vs control, since launch")
    f, c = G["free_delivery"], G["control"]
    rows = [["Metric", "Free delivery", "Control", "Effect"],
            ["Assigned users", f"{f['assigned']:,}", f"{c['assigned']:,}", "—"],
            ["Night orders", f"{f['night_orders']:,}", f"{c['night_orders']:,}", "—"],
            ["Night orders / assigned user", f"{f['per_user']:.4f}", f"{c['per_user']:.4f}",
             f"+{exp['lift_pct']:.2f}% lift"],
            ["95% CI (per user)", f"{f['ci95'][0]:.3f}–{f['ci95'][1]:.3f}",
             f"{c['ci95'][0]:.3f}–{c['ci95'][1]:.3f}",
             f"lift CI +{exp['lift_ci95'][0]:.1f}% to +{exp['lift_ci95'][1]:.1f}%"],
            ["Conversion (>=1 night order)", f"{f['conversion_pct']:.2f}%", f"{c['conversion_pct']:.2f}%",
             f"+{exp['conversion_diff_pp']:.2f} pp, p={exp['conversion_p']:.2f}"],
            ["Orders per converter", f"{f['orders_per_converter']:.2f}", f"{c['orders_per_converter']:.2f}", "frequency drives lift"],
            ["Night AOV (Rs)", f"{f['aov']:.2f}", f"{c['aov']:.2f}", "no basket effect"],
            ["Delivery fee / night order", "Rs 0", "Rs 25", "cost of the offer"],
            ["Margin before store / order", f"Rs {f['margin_before_store_per_order']:.2f}",
             f"Rs {c['margin_before_store_per_order']:.2f}", ""],
            ["Margin before store / assigned user", f"Rs {f['margin_per_assigned_user']:.2f}",
             f"Rs {c['margin_per_assigned_user']:.2f}", "free delivery loses"]]
    y = table(fig, rows, [0.34, 0.20, 0.18, 0.24], 0.885, fontsize=8.4)
    bal = S["experiment_balance"]
    y = body(fig, f"""
## Randomisation check
Groups are balanced: 21,098 free-delivery versus 20,902 control users; city mix is near-identical (chi-square p = {bal['city_chi2_p']:.2f}); pre-launch orders per user were {bal['pre_period']['free_delivery']['pre_orders_per_user']:.2f} versus {bal['pre_period']['control']['pre_orders_per_user']:.2f} (p = {bal['pre_orders_t_p']:.2f}) with similar pre-launch AOV. There is no evidence the assignment was broken.
## What the effect really is
The headline lift is real (difference {exp['diff_per_user']:.4f} orders/user, 95% CI {exp['diff_ci95'][0]:.4f} to {exp['diff_ci95'][1]:.4f}; Welch t p < 0.001), but it is a frequency effect, not an adoption effect: conversion barely moved, AOV did not move, and converters simply ordered more often (3.47 vs 3.07). Store cost is fixed across groups, so margin per assigned user before store cost is the right incremental comparison - and it falls by about Rs 12.48/user under free delivery.
## Novelty effect
Weekly lift decays from +36.6% (week of 28 Sep) to about 0% (week of 16 Nov); first-4-weeks lift is +{exp['lift_first_4_weeks_pct']:.1f}% versus +{exp['lift_last_4_weeks_pct']:.1f}% in the last 4 weeks. A decision based on week 1 would overstate the steady-state effect several-fold.
""", y=y - 0.015, size=9.6)
    weekly = pd.DataFrame(S["weekly"])
    ax = fig.add_axes([0.10, 0.09, 0.80, 0.115])
    ax.plot(weekly.week_start.str[5:], weekly.lift_pct, marker="o", color=ACC)
    ax.axhline(0, color=NAVY, lw=1)
    ax.set_ylabel("Lift %"); ax.set_title("Weekly experiment lift: novelty fades to ~0%", fontsize=10)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right", fontsize=8)
    finish(pdf, fig)

    # ---------- M5 + bonus ----------
    fig = page(pdf, "M5 · Dashboard and bonus analysis",
               "Live dashboard: docs/index.html in the repository (GitHub Pages, no login)")
    y = body(fig, """
## Dashboard (M5)
The dashboard is a single static HTML file with embedded aggregated data (no external CDN, no login), so it opens from GitHub Pages and offline. It shows orders, GMV, AOV, margin/order, repeat rate and on-time %, with filters for city, hour band, week and experiment group, click-to-drill-down by city, a city drill-down table, orders-by-week and orders-by-hour-band charts, and a simple ask-the-data lookup (margin, worst city, experiment lift, refunds, repeat rate, forecast, break-even). Repeat rate is precomputed for every filter combination as the share of customers in that segment with 2+ orders in the segment. Dashboard totals reconcile to this report: 173,726 orders since launch; night margin -Rs 21.52/order; day +Rs 97.17/order.
## Bonus 1 — Do night users order more during the day too? No.
Since launch, night users placed 3.44 day orders per customer and 86.31% ordered in the day at least once; non-night users placed 3.44 day orders per customer and 86.62% ordered in the day. Day AOV is also the same (Rs 574.72 vs Rs 575.46). Night users were only slightly heavier before launch (3.45 vs 3.40 orders/customer), so there is no measurable daytime halo to offset the night loss. This is observational, not causal: it rules out a large halo, it does not prove night service has zero retention value.
## Bonus 2 — 4-week night demand forecast
Weekly night orders fell from 3,946 (week of 28 Sep) to about 3,540-3,570 in the last two weeks, a trend of roughly -52 orders/week. A linear-trend forecast gives about 3,436, 3,384, 3,332 and 3,281 night orders over the next 4 weeks (rough 95% band about +/-173/week from residual variation). At current economics that implies night margin/order stays around -Rs 22 to -Rs 24 as fixed store cost spreads over fewer orders. Caveat: 8 weekly points, novelty decay in the experiment, and no seasonality/promotion controls - treat this as a planning signal, not a precise prediction.
## Bonus 3 — Ask the data
Implemented in the dashboard as a keyword lookup over the verified answers and the current filter selection, so every response traces to the same numbers as this report.
""", y=0.885)
    ax = fig.add_axes([0.10, 0.085, 0.80, 0.135])
    w = weekly.copy()
    ax.bar(w.week_start.str[5:], w.night_orders, color=ACC, label="Actual night orders/week")
    fc = S["bonus_forecast"]["next_4_weeks"]
    ax.bar([f"+{i}wk" for i in range(1, 5)],
           [r["forecast_night_orders"] for r in fc], color="#f39c12", label="Forecast")
    ax.set_ylabel("Night orders/week"); ax.legend(fontsize=8)
    ax.set_title("Night demand is drifting down; forecast continues the trend", fontsize=10)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right", fontsize=8)
    finish(pdf, fig)

    # ---------- M7 ----------
    fig = page(pdf, "M7 · AI judgment", "Where AI helped, how it was checked, and one place it was wrong")
    y = body(fig, """
## Where AI helped
I used an AI assistant (Muse) as allowed by the brief ('any stack, any AI tool'): to profile the raw files, draft the cleaning and analysis code, write the SQL, build the static dashboard, and draft this report. I directed the definitions, checked the outputs, and own every number below.
## How I checked it
Every headline number was recomputed from the raw CSVs by a single reproducible script (analysis.py) and cross-checked three ways: the answer table, the dashboard aggregates and this report must agree exactly (for example 173,726 orders since launch, night margin -Rs 21.52/order in all three). Cleaning counts reconcile arithmetically (340,249 raw - 3,702 duplicates - 900 test = 316,981 delivered + 10,005 refunds + 8,661 cancelled). Experiment results include balance checks, confidence intervals and a novelty split, not just the headline lift. SQL in queries.sql independently expresses each of the 12 answers.
## One place AI was wrong
The first dashboard build assumed every hour band contains orders and crashed on the 04:00-06:00 band. Checking the hourly counts showed there are literally zero orders between 04:00 and 06:00 - the AI's assumption, not the data, was wrong. A second near-miss: classifying refunds by the refund row's own timestamp (the obvious first approach) overstates night refunds since launch as 1,485 instead of 1,357, because refund timestamps are base time + 6 hours. Both were caught by inspecting the data rather than trusting the first output, and the fixes are documented in M1.
## Assumptions and limits
Margin follows the cost sheet exactly; refund-adjusted margin is shown only as a labelled sensitivity. Night store cost is treated as fixed per night-enabled store per night since launch (56 nights, 28 Sep-22 Nov), including store-nights with no orders; city allocation pools a city's 4 stores, which does not change any total. The experiment readout assumes assignment in experiment_assignment.csv is the randomised assignment and that all 42,000 customers were eligible all 8 weeks. Bonus day-ordering and forecast analyses are observational/descriptive, with caveats stated where they appear.
## Reproducibility
Repository contains analysis.py, queries.sql, answers.csv/answers.md, aggregated data, the dashboard (docs/index.html) and this report. The raw dataset is not committed; point analysis.py at the extracted dataset folder to regenerate every number.
""", y=0.885)
    finish(pdf, fig)

shutil.copy(os.path.join(ROOT, "report.pdf"), os.path.join(ROOT, "docs", "report.pdf"))
print("report.pdf bytes:", os.path.getsize(os.path.join(ROOT, "report.pdf")))
