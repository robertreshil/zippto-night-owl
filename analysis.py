#!/usr/bin/env python3
"""
Zippto Night Owl — India AI Open Round 2 (Data Analyst, Build)
Reproducible analysis. Reads the raw dataset (NOT committed to the repo),
cleans it, answers the 12 questions, runs the experiment readout, and
writes aggregated outputs to data/ + answers.csv.

Usage:
    python3 analysis.py --data-dir /path/to/extracted_dataset
    # default: ../data_raw/extracted  (local layout used while building)

Definitions (from questions.md):
  Night        = placed 00:00-04:00 IST. Everything else is day.
  Since launch = placed on/after 28 Sep 2026 00:00 IST.
  Cleaned      = delivered orders only for order answers; duplicates and
                 test orders removed, city spellings fixed, timestamps IST.
                 Refunds are negative rows linked to the base order by
                 order_id without the "-R" suffix, and are classified by
                 the BASE order's city / night-day / launch period.
Costs (cost_sheet.json + cost_rider_by_hour.csv):
  Net revenue = 22% * (GMV - discount) + delivery fee
  Contribution = net revenue - rider cost (by IST hour) - Rs7 packaging
                 - night store cost (night orders only).
  Night store cost = Rs2,300 per night-enabled store per night since
  launch, including store-nights with no orders.
"""
import argparse, json, os, sys
import numpy as np
import pandas as pd
from scipy import stats

LAUNCH = pd.Timestamp("2026-09-28 00:00:00")
CITY_MAP = {
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
RIDER = {**{h: 58.0 for h in range(0, 4)}, **{h: 42.0 for h in (4, 5, 22, 23)},
         **{h: 34.0 for h in range(6, 22)}}
PACKAGING = 7.0
MARGIN_RATE = 0.22
STORE_COST = 2300.0


def parse_ist(s: pd.Series) -> pd.Series:
    """app rows are naive IST; legacy_pos rows end in Z (UTC) -> +5:30."""
    utc = s.str.endswith("Z")
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    out.loc[utc] = (pd.to_datetime(s.loc[utc].str.rstrip("Z"))
                    + pd.Timedelta(hours=5, minutes=30))
    out.loc[~utc] = pd.to_datetime(s.loc[~utc])
    return out


def hour_band(h):
    if h < 4: return "Night 00-04"
    if h < 6: return "Early 04-06"
    if h < 22: return "Day 06-22"
    return "Late 22-24"


def ci_mean(x):
    x = np.asarray(x, dtype=float); n = len(x)
    m = x.mean(); se = x.std(ddof=1) / np.sqrt(n)
    return m, m - 1.96 * se, m + 1.96 * se, se


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "data_raw", "extracted"))
    ap.add_argument("--out-dir", default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()
    D, OUT = a.data_dir, a.out_dir
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    S = {}  # summary

    raw = pd.read_csv(os.path.join(D, "orders.csv"), dtype={"city": str})
    customers = pd.read_csv(os.path.join(D, "customers.csv"))
    stores = pd.read_csv(os.path.join(D, "stores.csv"))
    exp = pd.read_csv(os.path.join(D, "experiment_assignment.csv"))
    S["raw_rows"] = int(len(raw))
    S["raw_status"] = raw.status.value_counts().to_dict()
    S["utc_rows_raw"] = int(raw.created_at.str.endswith("Z").sum())          # Q11
    S["legacy_pos_rows"] = int((raw.source_system == "legacy_pos").sum())
    S["city_raw_counts"] = raw.city.value_counts().to_dict()
    canonical = {"Mumbai", "Bengaluru", "Gurugram", "Hyderabad"}
    S["noncanonical_city_rows"] = int((~raw.city.isin(canonical)).sum())
    S["test_rows_raw"] = int(raw.is_test.sum())
    S["test_unique"] = int(raw.loc[raw.is_test, "order_id"].nunique())

    o = raw.copy()
    o["city_clean"] = o.city.str.strip().str.lower().map(CITY_MAP)
    assert o.city_clean.notna().all(), o.loc[o.city_clean.isna(), "city"].unique()
    o["ts_ist"] = parse_ist(o.created_at.astype(str))

    # --- duplicates: same order_id twice. Keep the app (IST) row; the pair
    # is the same instant / same amounts, sometimes different city spelling.
    dup_extra = int(o.duplicated("order_id").sum())                          # Q10
    dup_by_status = o.loc[o.duplicated("order_id"), "status"].value_counts().to_dict()
    dup_groups = o[o.duplicated("order_id", keep=False)]
    cross_source = int((dup_groups.groupby("order_id").source_system.nunique() > 1).sum())
    S.update(duplicates_removed=dup_extra, duplicates_by_status=dup_by_status,
             duplicate_groups_cross_source=cross_source)
    o = (o.sort_values("source_system")          # 'app' < 'legacy_pos'
           .drop_duplicates("order_id", keep="first").copy())
    S["rows_after_dedupe"] = int(len(o))

    # --- test orders
    test_after_dedupe = int(o.is_test.sum())
    S["test_removed_after_dedupe"] = test_after_dedupe
    S["test_customer_not_in_customers"] = int(
        (~raw.loc[raw.is_test, "customer_id"].isin(set(customers.customer_id))).sum())
    o = o[~o.is_test].copy()
    S["rows_after_test_removal"] = int(len(o))
    S["status_after_cleaning"] = o.status.value_counts().to_dict()

    delivered = o[o.status == "DELIVERED"].copy()
    cancelled = o[o.status == "CANCELLED"].copy()
    refunds = o[o.status == "REFUNDED"].copy()
    S["clean_delivered_all"] = int(len(delivered))                           # Q1
    S["clean_cancelled"] = int(len(cancelled))
    S["clean_refund_rows"] = int(len(refunds))
    S["delivered_date_min"] = str(delivered.ts_ist.min())
    S["delivered_date_max"] = str(delivered.ts_ist.max())

    for df in (delivered, refunds):
        df["hour"] = df.ts_ist.dt.hour
        df["is_night"] = df.hour < 4
        df["since_launch"] = df.ts_ist >= LAUNCH
        df["date"] = df.ts_ist.dt.normalize()
        df["week_start"] = df.date - pd.to_timedelta(df.date.dt.weekday, unit="D")

    # --- refunds linked to base order; classify by BASE order, not refund ts
    refunds["base_id"] = refunds.order_id.str.removesuffix("-R")
    refunds["refund_amt"] = -refunds.gmv
    base = delivered.set_index("order_id")
    refunds["base_found"] = refunds.base_id.isin(base.index)
    S["refund_unmatched"] = int((~refunds.base_found).sum())
    for col, src in [("base_city", "city_clean"), ("base_night", "is_night"),
                     ("base_since_launch", "since_launch"), ("base_ts", "ts_ist"),
                     ("base_gmv", "gmv"), ("base_discount", "discount")]:
        refunds[col] = refunds.base_id.map(base[src])
    refunds["refund_hours_after_base"] = (
        refunds.ts_ist - refunds.base_ts).dt.total_seconds() / 3600
    S["refund_hours_after_base_unique"] = sorted(
        refunds.refund_hours_after_base.dropna().unique().tolist())[:5]
    S["refund_pct_of_base_gmv"] = {
        "min": float((refunds.refund_amt / refunds.base_gmv).min()),
        "median": float((refunds.refund_amt / refunds.base_gmv).median()),
        "max": float((refunds.refund_amt / refunds.base_gmv).max())}
    # what goes wrong if you classify refunds by their own timestamp:
    mis = refunds[refunds.base_found]
    S["refund_night_by_own_ts_since_launch"] = int(
        (mis.is_night & mis.since_launch).sum())
    S["refund_night_by_base_since_launch"] = int(
        (mis.base_night & mis.base_since_launch).sum())

    # --- margin on delivered orders
    d = delivered.copy()
    d["net_revenue"] = MARGIN_RATE * (d.gmv - d.discount) + d.delivery_fee
    d["rider_cost"] = d.hour.map(RIDER)
    d["margin_before_store"] = d.net_revenue - d.rider_cost - PACKAGING
    night_stores = stores[stores.night_enabled == True]  # noqa: E712
    S["night_enabled_stores"] = int(len(night_stores))
    S["night_stores_by_city"] = night_stores.city.value_counts().to_dict()
    last_date = d.ts_ist.max().normalize()
    nights = pd.date_range(LAUNCH, last_date, freq="D")
    S["nights_since_launch"] = int(len(nights))
    S["night_store_cost_total"] = float(len(night_stores) * STORE_COST * len(nights))
    store_cost_city = {c: float(n * STORE_COST * len(nights))
                       for c, n in night_stores.city.value_counts().items()}
    S["night_store_cost_by_city"] = store_cost_city
    # allocate each city-night's store cost over that city-night's orders
    # (so any filtered subset of the dashboard sums consistently)
    d["store_cost_alloc"] = 0.0
    nd = d[d.is_night & d.since_launch]
    per_city_night_orders = nd.groupby(["city_clean", "date"]).size()
    city_night_cost = {c: n * STORE_COST
                       for c, n in night_stores.city.value_counts().items()}
    alloc = nd.apply(lambda r: city_night_cost[r.city_clean]
                     / per_city_night_orders.loc[(r.city_clean, r.date)], axis=1)
    d.loc[alloc.index, "store_cost_alloc"] = alloc
    # city-nights with zero night orders: cost still counts in totals (Q6/Q7)
    observed_city_nights = set(map(tuple, nd[["city_clean", "date"]]
                                   .drop_duplicates().values))
    zero_city_nights = [(c, dt) for c in store_cost_city for dt in nights
                        if (c, dt) not in observed_city_nights]
    S["zero_order_city_nights"] = int(len(zero_city_nights))
    S["zero_order_store_cost"] = float(sum(city_night_cost[c]
                                           for c, _ in zero_city_nights))
    d["margin"] = d.margin_before_store - d.store_cost_alloc
    d = d.merge(exp[["customer_id", "experiment_group"]],
                on="customer_id", how="left")
    d["hour_band"] = d.hour.map(hour_band)

    sl = d[d.since_launch].copy()
    night, day = sl[sl.is_night], sl[~sl.is_night]
    S["since_launch_orders"] = int(len(sl))
    S["night_orders_since_launch"] = int(len(night))
    S["day_orders_since_launch"] = int(len(day))
    S["night_share_pct"] = float(100 * len(night) / len(sl))               # Q3
    S["night_orders_before_launch"] = int((d.is_night & ~d.since_launch).sum())

    # Q2 net GMV by city since launch (delivered GMV - linked refunds)
    ref_sl = refunds[refunds.base_found & refunds.base_since_launch]
    q2 = {}
    for city in sorted(sl.city_clean.unique()):
        gmv = float(sl.loc[sl.city_clean == city, "gmv"].sum())
        ref = float(ref_sl.loc[ref_sl.base_city == city, "refund_amt"].sum())
        q2[city] = {"gmv": gmv, "refunds": ref, "net_gmv": gmv - ref}
    S["q2_net_gmv_by_city"] = dict(sorted(q2.items(),
                                          key=lambda kv: -kv[1]["net_gmv"]))

    S["aov_night"] = float(night.gmv.mean()); S["aov_day"] = float(day.gmv.mean())  # Q4
    S["ontime_night_pct"] = float(100 * (night.delivered_minutes
                                         <= night.promised_minutes).mean())        # Q5
    S["ontime_day_pct"] = float(100 * (day.delivered_minutes
                                       <= day.promised_minutes).mean())
    S["promised_night"] = sorted(night.promised_minutes.unique().tolist())
    S["promised_day"] = sorted(day.promised_minutes.unique().tolist())
    S["avg_delivered_min_night"] = float(night.delivered_minutes.mean())
    S["avg_delivered_min_day"] = float(day.delivered_minutes.mean())

    # Q6 margin per order (store cost incl. zero-order nights in the total)
    def margin_block(df, store_total):
        tot_before = float(df.margin_before_store.sum())
        return {"orders": int(len(df)), "gmv": float(df.gmv.sum()),
                "discount": float(df.discount.sum()),
                "delivery_fee": float(df.delivery_fee.sum()),
                "net_revenue": float(df.net_revenue.sum()),
                "rider_cost": float(df.rider_cost.sum()),
                "packaging": float(PACKAGING * len(df)),
                "margin_before_store_total": tot_before,
                "margin_before_store_per_order": tot_before / len(df),
                "store_cost_total": float(store_total),
                "store_cost_per_order": float(store_total / len(df)),
                "margin_total": tot_before - store_total,
                "margin_per_order": (tot_before - store_total) / len(df)}
    S["margin_night"] = margin_block(night, S["night_store_cost_total"])     # Q6
    S["margin_day"] = margin_block(day, 0.0)
    # refund-adjusted sensitivity: reverse the 22% goods margin on refunded GMV
    for label, df, is_night in [("night", night, True), ("day", day, False)]:
        ref = float(ref_sl.loc[ref_sl.base_night == is_night, "refund_amt"].sum())
        S[f"refund_amt_since_launch_{label}"] = ref
        S[f"margin_per_order_refund_adj_{label}"] = float(
            S[f"margin_{label}"]["margin_per_order"]
            - MARGIN_RATE * ref / len(df))

    # Q7 city night margin
    city_night = {}
    for city in sorted(night.city_clean.unique()):
        cdf = night[night.city_clean == city]
        blk = margin_block(cdf, store_cost_city[city])
        blk["aov"] = float(cdf.gmv.mean())
        blk["ontime_pct"] = float(100 * (cdf.delivered_minutes
                                         <= cdf.promised_minutes).mean())
        city_night[city] = blk
    S["city_night_margin"] = city_night                                     # Q7
    S["worst_city_night"] = min(city_night,
                                key=lambda c: city_night[c]["margin_per_order"])
    # margin by hour band x city (M2)
    hb = (sl.groupby(["hour_band", "city_clean"])
            .agg(orders=("order_id", "count"), aov=("gmv", "mean"),
                 margin_before_store=("margin_before_store", "mean"))
            .reset_index())
    hb.to_csv(os.path.join(OUT, "data", "margin_by_hourband_city.csv"), index=False)
    S["margin_by_hourband"] = (sl.groupby("hour_band")
        .agg(orders=("order_id", "count"), aov=("gmv", "mean"),
             margin_before_store=("margin_before_store", "mean"),
             ontime=("delivered_minutes", lambda x: np.nan)).reset_index()
        .drop(columns="ontime").to_dict("records"))
    hourly = (sl.groupby("hour").agg(orders=("order_id", "count"),
              aov=("gmv", "mean"),
              margin_before_store=("margin_before_store", "mean")).reset_index())
    hourly.to_csv(os.path.join(OUT, "data", "hourly_since_launch.csv"), index=False)
    S["hourly"] = hourly.to_dict("records")

    # Q8 repeat
    nc = night.groupby("customer_id").size()
    S["night_customers"] = int(len(nc))
    S["night_customers_2plus"] = int((nc >= 2).sum())
    S["night_repeat_pct"] = float(100 * (nc >= 2).mean())                   # Q8
    dc = day.groupby("customer_id").size()
    S["day_repeat_pct"] = float(100 * (dc >= 2).mean())

    # Q9 refund rate by base order night/day
    for label, is_night, df in [("night", True, night), ("day", False, day)]:
        ref = float(ref_sl.loc[ref_sl.base_night == is_night, "refund_amt"].sum())
        S[f"refund_rate_{label}_pct"] = float(100 * ref / df.gmv.sum())    # Q9
        S[f"refund_rows_{label}"] = int((ref_sl.base_night == is_night).sum())

    # ---------- M4 experiment ----------
    exp = exp.merge(customers, on="customer_id", how="left")
    per_user_night = night.groupby("customer_id").size().rename("night_orders")
    eu = exp.set_index("customer_id").join(per_user_night).fillna(
        {"night_orders": 0})
    groups = {}
    for g in ["free_delivery", "control"]:
        x = eu.loc[eu.experiment_group == g, "night_orders"].values
        m, lo, hi, se = ci_mean(x)
        groups[g] = {"assigned": int(len(x)), "night_orders": int(x.sum()),
                     "per_user": float(m), "ci95": [float(lo), float(hi)],
                     "conversion_pct": float(100 * (x >= 1).mean()),
                     "orders_per_converter": float(x[x >= 1].mean())}
    f, c = groups["free_delivery"], groups["control"]
    xf = eu.loc[eu.experiment_group == "free_delivery", "night_orders"].values
    xc = eu.loc[eu.experiment_group == "control", "night_orders"].values
    t = stats.ttest_ind(xf, xc, equal_var=False)
    diff = f["per_user"] - c["per_user"]
    se_diff = np.sqrt(xf.var(ddof=1) / len(xf) + xc.var(ddof=1) / len(xc))
    lift = 100 * diff / c["per_user"]
    # delta-method CI for the ratio lift
    var_ratio = (xf.var(ddof=1) / len(xf) / c["per_user"] ** 2
                 + f["per_user"] ** 2 * xc.var(ddof=1) / len(xc)
                 / c["per_user"] ** 4)
    se_lift = 100 * np.sqrt(var_ratio)
    # conversion z-test
    pf, pc = f["conversion_pct"] / 100, c["conversion_pct"] / 100
    p_pool = (pf * f["assigned"] + pc * c["assigned"]) / (f["assigned"] + c["assigned"])
    se_p = np.sqrt(p_pool * (1 - p_pool) * (1 / f["assigned"] + 1 / c["assigned"]))
    z_conv = (pf - pc) / se_p
    # AOV + margin by group (night orders since launch)
    for g in groups:
        gdf = night[night.experiment_group == g]
        groups[g].update(
            aov=float(gdf.gmv.mean()), aov_ci95=[float(v) for v in ci_mean(gdf.gmv)[1:3]],
            delivery_fee_per_order=float(gdf.delivery_fee.mean()),
            discount_per_order=float(gdf.discount.mean()),
            margin_before_store_per_order=float(gdf.margin_before_store.mean()),
            margin_per_order_alloc=float(gdf.margin.mean()),
            margin_per_assigned_user=float(
                (gdf.margin_before_store.sum()) / groups[g]["assigned"]))
    # store cost is fixed either way; incremental margin per assigned user
    # uses margin before store cost (store cost does not vary by group).
    S["experiment"] = {
        "groups": groups, "diff_per_user": float(diff),
        "diff_ci95": [float(diff - 1.96 * se_diff), float(diff + 1.96 * se_diff)],
        "lift_pct": float(lift),
        "lift_ci95": [float(lift - 1.96 * se_lift), float(lift + 1.96 * se_lift)],
        "welch_t": float(t.statistic), "welch_p": float(t.pvalue),
        "conversion_diff_pp": float(100 * (pf - pc)),
        "conversion_z": float(z_conv),
        "conversion_p": float(2 * (1 - stats.norm.cdf(abs(z_conv)))),
    }
    # randomisation / balance checks
    city_mix = pd.crosstab(exp.experiment_group, exp.city, normalize="index") * 100
    chi2 = stats.chi2_contingency(pd.crosstab(exp.experiment_group, exp.city))
    pre = d[~d.since_launch]
    pre_user = pre.groupby("customer_id").agg(pre_orders=("order_id", "count"),
                                              pre_gmv=("gmv", "mean"))
    eu2 = exp.set_index("customer_id").join(pre_user).fillna({"pre_orders": 0})
    bal = {}
    for g in ["free_delivery", "control"]:
        sub = eu2[eu2.experiment_group == g]
        bal[g] = {"assigned": int(len(sub)),
                  "pre_orders_per_user": float(sub.pre_orders.mean()),
                  "pre_aov": float(sub.pre_gmv.mean())}
    tpre = stats.ttest_ind(
        eu2.loc[eu2.experiment_group == "free_delivery", "pre_orders"],
        eu2.loc[eu2.experiment_group == "control", "pre_orders"], equal_var=False)
    S["experiment_balance"] = {
        "city_mix_pct": {g: city_mix.loc[g].to_dict() for g in city_mix.index},
        "city_chi2_p": float(chi2.pvalue), "pre_period": bal,
        "pre_orders_t_p": float(tpre.pvalue)}
    # novelty: weekly night orders per assigned user + lift
    weeks = sorted(sl.week_start.unique())
    weekly = []
    for w in weeks:
        wdf = night[night.week_start == w]
        row = {"week_start": str(pd.Timestamp(w).date())}
        for g in ["free_delivery", "control"]:
            row[g] = int((wdf.experiment_group == g).sum())
            row[g + "_per_user"] = row[g] / groups[g]["assigned"]
        row["lift_pct"] = 100 * (row["free_delivery_per_user"]
                                 / row["control_per_user"] - 1)
        row["night_orders"] = int(len(wdf))
        row["day_orders"] = int(len(day[day.week_start == w]))
        row["night_margin_per_order"] = float(
            (wdf.margin_before_store.sum() - len(night_stores) * STORE_COST * 7)
            / len(wdf)) if len(wdf) else None
        weekly.append(row)
    S["weekly"] = weekly
    pd.DataFrame(weekly).to_csv(os.path.join(OUT, "data", "weekly.csv"), index=False)
    first_half = weekly[:4]; second_half = weekly[4:]
    def half_lift(rows):
        fp = sum(r["free_delivery"] for r in rows) / f["assigned"]
        cp = sum(r["control"] for r in rows) / c["assigned"]
        return 100 * (fp / cp - 1)
    S["experiment"]["lift_first_4_weeks_pct"] = float(half_lift(first_half))
    S["experiment"]["lift_last_4_weeks_pct"] = float(half_lift(second_half))

    # ---------- Bonus ----------
    night_cust = set(nc.index)
    day_by_cust = day.groupby("customer_id").agg(day_orders=("order_id", "count"),
                                                 day_gmv=("gmv", "sum"))
    all_cust = customers.set_index("customer_id").join(day_by_cust).fillna(
        {"day_orders": 0, "day_gmv": 0})
    all_cust["is_night_user"] = all_cust.index.isin(night_cust)
    bonus = {}
    for label, sub in [("night_users", all_cust[all_cust.is_night_user]),
                       ("non_night_users", all_cust[~all_cust.is_night_user])]:
        bonus[label] = {"customers": int(len(sub)),
                        "day_orders_per_customer": float(sub.day_orders.mean()),
                        "pct_ordering_day": float(100 * (sub.day_orders > 0).mean()),
                        "day_aov": float(sub.day_gmv.sum() / sub.day_orders.sum())
                        if sub.day_orders.sum() else None}
    pre_by_cust = pre.groupby("customer_id").size().rename("pre_orders")
    all_cust = all_cust.join(pre_by_cust).fillna({"pre_orders": 0})
    for label, sub in [("night_users", all_cust[all_cust.is_night_user]),
                       ("non_night_users", all_cust[~all_cust.is_night_user])]:
        bonus[label]["pre_launch_orders_per_customer"] = float(sub.pre_orders.mean())
    S["bonus_day_ordering"] = bonus
    # 4-week night demand forecast: linear trend on 8 weekly totals + naive band
    y = np.array([r["night_orders"] for r in weekly], dtype=float)
    x = np.arange(1, len(y) + 1)
    slope, intercept, r, p, se_slope = stats.linregress(x, y)
    resid_sd = float(np.std(y - (intercept + slope * x), ddof=2))
    fc = []
    for i in range(1, 5):
        pred = intercept + slope * (len(y) + i)
        fc.append({"week_ahead": i, "forecast_night_orders": float(pred),
                   "low": float(pred - 1.96 * resid_sd),
                   "high": float(pred + 1.96 * resid_sd)})
    S["bonus_forecast"] = {"weekly_night_orders": y.tolist(),
                           "slope_per_week": float(slope), "r": float(r),
                           "p": float(p), "residual_sd": resid_sd, "next_4_weeks": fc,
                           "last_4_week_avg": float(y[-4:].mean())}

    # ---------- dashboard cube (since launch) ----------
    sl = sl.copy()
    sl["ontime"] = (sl.delivered_minutes <= sl.promised_minutes).astype(int)
    sl["week_label"] = sl.week_start.dt.strftime("%Y-%m-%d")
    cube = (sl.groupby(["city_clean", "hour_band", "week_label", "experiment_group"])
              .agg(orders=("order_id", "count"), gmv=("gmv", "sum"),
                   margin=("margin", "sum"), ontime=("ontime", "sum"),
                   customers=("customer_id", "nunique")).reset_index()
              .rename(columns={"city_clean": "city", "week_label": "week",
                               "experiment_group": "group"}))
    # NOTE: margin in cube uses per-order store allocation; zero-order
    # city-night store cost (if any) is added back in the dashboard total
    # note and in report Q6. Check its size in summary.
    cube.to_csv(os.path.join(OUT, "data", "dashboard_cube.csv"), index=False)
    S["cube_rows"] = int(len(cube))
    S["cube_orders_total"] = int(cube.orders.sum())
    S["cube_margin_total"] = float(cube.margin.sum())
    # repeat-rate combos for every dashboard filter combination
    combos = {}
    cities = ["All"] + sorted(sl.city_clean.unique())
    bands = ["All"] + ["Night 00-04", "Early 04-06", "Day 06-22", "Late 22-24"]
    week_opts = ["All"] + sorted(sl.week_label.unique())
    grp_opts = ["All", "free_delivery", "control"]
    codes = {col: sl[col].astype("category").cat.codes.values
             for col in ["city_clean", "hour_band", "week_label", "experiment_group"]}
    cat_vals = {col: list(sl[col].astype("category").cat.categories)
                for col in codes}
    cust_codes = sl.customer_id.astype("category").cat.codes.values
    for ci in cities:
        m1 = np.ones(len(sl), bool) if ci == "All" else \
            codes["city_clean"] == cat_vals["city_clean"].index(ci)
        for ba in bands:
            if ba == "All":
                m2 = m1
            elif ba not in cat_vals["hour_band"]:   # e.g. no 04-06 orders at all
                m2 = np.zeros(len(sl), bool)
            else:
                m2 = m1 & (codes["hour_band"] == cat_vals["hour_band"].index(ba))
            for wk in week_opts:
                m3 = m2 if wk == "All" else m2 & (
                    codes["week_label"] == cat_vals["week_label"].index(wk))
                for gr in grp_opts:
                    m4 = m3 if gr == "All" else m3 & (
                        codes["experiment_group"]
                        == cat_vals["experiment_group"].index(gr))
                    cc = cust_codes[m4]
                    if len(cc) == 0:
                        combos[f"{ci}|{ba}|{wk}|{gr}"] = [0, 0]; continue
                    _, counts = np.unique(cc, return_counts=True)
                    combos[f"{ci}|{ba}|{wk}|{gr}"] = [
                        int((counts >= 2).sum()), int(len(counts))]
    with open(os.path.join(OUT, "data", "repeat_combos.json"), "w") as fh:
        json.dump(combos, fh)

    # ---------- answer table ----------
    inr = lambda v: f"Rs {v:,.2f}"
    answers = [
        (1, "Delivered orders after cleaning (16 weeks)", f"{S['clean_delivered_all']:,}", "orders"),
        (2, "Net GMV by city since launch, ranked",
         "; ".join(f"{i+1}. {c} {inr(v['net_gmv'])}"
                   for i, (c, v) in enumerate(S["q2_net_gmv_by_city"].items())), "Rs"),
        (3, "Night share of orders since launch", f"{S['night_share_pct']:.2f}% "
         f"({S['night_orders_since_launch']:,}/{S['since_launch_orders']:,})", "%"),
        (4, "AOV night / day since launch",
         f"Night {inr(S['aov_night'])}; Day {inr(S['aov_day'])}", "Rs/order"),
        (5, "On-time % night / day since launch",
         f"Night {S['ontime_night_pct']:.2f}%; Day {S['ontime_day_pct']:.2f}%", "%"),
        (6, "Contribution margin/order night / day since launch",
         f"Night {inr(S['margin_night']['margin_per_order'])}; "
         f"Day {inr(S['margin_day']['margin_per_order'])}", "Rs/order"),
        (7, "City with most negative night margin/order",
         f"{S['worst_city_night']} "
         f"({inr(city_night[S['worst_city_night']]['margin_per_order'])}/order)", "city"),
        (8, "Night repeat rate (2+ night orders)",
         f"{S['night_repeat_pct']:.2f}% ({S['night_customers_2plus']:,}/"
         f"{S['night_customers']:,})", "%"),
        (9, "Refund rate night / day since launch",
         f"Night {S['refund_rate_night_pct']:.2f}%; Day {S['refund_rate_day_pct']:.2f}%",
         "% of GMV"),
        (10, "Duplicate order rows removed", f"{dup_extra:,}", "rows"),
        (11, "Raw rows with UTC timestamps", f"{S['utc_rows_raw']:,}", "rows"),
        (12, "Experiment night orders/assigned user + lift",
         f"Free delivery {f['per_user']:.4f}; Control {c['per_user']:.4f}; "
         f"Lift +{lift:.2f}%", "orders/user"),
    ]
    pd.DataFrame(answers, columns=["q", "question", "answer", "unit"]).to_csv(
        os.path.join(OUT, "answers.csv"), index=False)
    with open(os.path.join(OUT, "data", "summary.json"), "w") as fh:
        json.dump(S, fh, indent=1, default=str)
    print(json.dumps({k: S[k] for k in [
        "raw_rows", "duplicates_removed", "utc_rows_raw", "clean_delivered_all",
        "since_launch_orders", "night_orders_since_launch", "night_share_pct",
        "aov_night", "aov_day", "ontime_night_pct", "ontime_day_pct",
        "worst_city_night", "night_repeat_pct", "refund_rate_night_pct",
        "refund_rate_day_pct", "zero_order_city_nights"]}, indent=1))
    print("margin night/order", S["margin_night"]["margin_per_order"],
          "day", S["margin_day"]["margin_per_order"])
    print("city night margin", {c: round(v["margin_per_order"], 2)
                                for c, v in city_night.items()})
    print("experiment", f["per_user"], c["per_user"], lift)
    print("Q2", {c: round(v["net_gmv"], 2) for c, v in S["q2_net_gmv_by_city"].items()})
    return S


if __name__ == "__main__":
    main()
