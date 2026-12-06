#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games under 25,000 visits that are
most likely to pass 100,000 visits within 30 days of the snapshot.

Reads each snapshot from /input/<id>.in and writes {"ranked": [...]} to
/output/<id>.out. Pure standard library, deterministic, offline.

Method
------
1. Week type from platform drift: the median log-linear slope of the
   established games (>= 25,000 visits). In the practice snapshots this
   separates the week kinds cleanly (viral ~ +0.026/day, normal ~ 0,
   quiet ~ -0.01, nothing-breaks-out ~ -0.023), so it sets how many
   picks to make: 0 / 3 / 6 / 10. An empty list is the only way to
   score on a week where nothing breaks out, and extra wrong picks
   dilute the score on quiet weeks.
2. Each eligible game is scored by a mechanistic 30-day projection:
   a spike-capped log-linear fit of its daily visits gives a current
   level and growth rate; growth is shrunk, blended with the recent
   7-day slope, then decayed day by day toward the platform drift.
   The decay rate (staying power) rises with the favorites share and
   average session length. The score is log(projected total / 100,000),
   with an explicit penalty for one-day spikes.
3. Games are ranked by that score and the top k for the week type
   are written out.

Parameters were chosen on the 12 public practice snapshots and checked
for stability across split halves; the projection model beat a
leave-one-snapshot-out logistic regression on the same data.
"""

import json
import math
import os
import statistics

INPUT_DIR = "/input"
OUTPUT_DIR = "/output"
ELIGIBLE_MAX = 25000
TARGET = 100000


def ols(points):
    """Least-squares slope/intercept for [(x, y), ...]."""
    n = len(points)
    if n == 0:
        return 0.0, 0.0
    if n == 1:
        return 0.0, points[0][1]
    mx = sum(p[0] for p in points) / n
    my = sum(p[1] for p in points) / n
    den = sum((p[0] - mx) ** 2 for p in points)
    slope = sum((p[0] - mx) * (p[1] - my) for p in points) / den if den else 0.0
    return slope, my - slope * mx


def platform_drift(games):
    """Median daily log-growth of established games: the week-type signal."""
    slopes = []
    for g in games:
        if g["visits"] >= ELIGIBLE_MAX:
            pts = [(i, math.log(x + 1)) for i, x in enumerate(g["daily_visits"]) if x > 0]
            if len(pts) >= 3:
                slopes.append(ols(pts)[0])
    return statistics.median(slopes) if slopes else 0.0


def pick_count(drift):
    if drift < -0.017:
        return 0    # week where nothing breaks out: only an empty list scores
    if drift < -0.005:
        return 3    # quiet week: 2-4 breakouts, extra picks dilute
    if drift < 0.012:
        return 6    # normal week: 4-8 breakouts
    return 10       # viral week: more breakouts than picks allowed


def game_score(g, drift):
    daily = g["daily_visits"]
    n = len(daily)
    active = [x for x in daily if x > 0]
    if not active:
        return -1e9
    med = statistics.median(active)
    # Cap one-day spikes so a single viral day cannot fake a trend.
    cap = max(4 * med, med + 50)
    capped = [min(x, cap) if x > 0 else 0 for x in daily]
    pts = [(i, math.log(capped[i] + 1)) for i in range(n) if daily[i] > 0]
    slope, intercept = ols(pts)
    pts7 = [(i, math.log(capped[i] + 1)) for i in range(max(0, n - 7), n) if daily[i] > 0]
    slope7, _ = ols(pts7)
    level = max(math.exp(intercept + slope * (n - 1)), 1.0)

    growth = 0.75 * slope + 0.25 * slope7
    g0 = max(-0.15, min(0.25, growth * 0.75))  # shrink the fitted growth

    fav_share = g["favorites"] / max(1, g["visits"])
    # Staying power: favorites share and session length slow the decay
    # of growth back toward the platform drift.
    decay = 0.94 + 0.6 * (fav_share - 0.05) + 0.2 * (g["avg_session_min"] - 13) / 100
    decay = max(0.80, min(0.995, decay))

    total = float(g["visits"])
    cur = level
    rate = g0
    for _ in range(30):
        rate = drift + (rate - drift) * decay
        cur *= math.exp(rate)
        total += cur

    margin = math.log(max(total, 1.0)) - math.log(TARGET)
    spike = max(daily) / max(1.0, med)
    if spike > 6:
        margin -= 0.5 * math.log(spike / 6)
    return margin


def rank(snapshot):
    games = snapshot["games"]
    drift = platform_drift(games)
    k = pick_count(drift)
    if k == 0:
        return []
    eligible = [g for g in games if g["visits"] < ELIGIBLE_MAX]
    scored = sorted(eligible, key=lambda g: game_score(g, drift), reverse=True)
    return [g["id"] for g in scored[:k]]


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    names = []
    if os.path.isdir(INPUT_DIR):
        names = sorted(f for f in os.listdir(INPUT_DIR) if f.endswith(".in"))
    for name in names:
        with open(os.path.join(INPUT_DIR, name), "r", encoding="utf-8-sig") as fh:
            snapshot = json.load(fh)
        answer = {"ranked": rank(snapshot)}
        out_name = name[:-3] + ".out"
        with open(os.path.join(OUTPUT_DIR, out_name), "w", encoding="utf-8") as fh:
            json.dump(answer, fh)
            fh.write("\n")


if __name__ == "__main__":
    main()
