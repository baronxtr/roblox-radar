# roblox-radar

[![make.fun · Undervisited Radar](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/baronxtr/roblox-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/baronxtr/roblox-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Undervisited Radar: Rank the Next Roblox Breakout — an offline forecaster that reads one snapshot of Roblox game records from `/input/<id>.in` and writes a ranked shortlist of the games under 25,000 visits most likely to pass 100,000 visits within 30 days to `/output/<id>.out`.

## How it works

1. **Week type from platform drift.** The median log-linear growth slope of the established games (25,000+ visits) separates the week kinds cleanly in the practice snapshots — viral around +0.026/day, normal around 0, quiet around −0.01, and a week where nothing breaks out around −0.023. That sets the shortlist length: 10 / 6 / 3 / 0 picks. The empty list matters: it is the only answer that scores when nothing breaks out, and extra wrong picks dilute the score on quiet weeks.
2. **Mechanistic 30-day projection per game.** A spike-capped log-linear fit of the 14 daily visit counts gives a current level and growth rate. Growth is shrunk, blended with the recent 7-day slope, then decayed day by day toward the platform drift. The decay rate — the game's staying power — rises with its favorites share and average session length. One-day spikes are capped in the fit and penalized in the score, so a single viral day cannot fake a trend.
3. **Ranking.** Games are ranked by log(projected 30-day total / 100,000); the top picks for the week type are written out.

Parameters were selected on the 12 public practice snapshots (3 quiet, 3 normal, 3 viral, 3 empty weeks) and checked for stability across split halves. On those snapshots the program scores 7.11 of 12 in total (quiet 0.30/0.23/0.70, normal 0.26/0.26/0.32, viral 0.67/0.80/0.57, empty weeks 1.0 each) and names the example game alone. The projection model beat a leave-one-snapshot-out logistic regression trained on the same data (5.98 of 12 with the same pick-count rule).

## Run it

```sh
python3 main.py
```

Pure Python 3 standard library, deterministic, no network. Each snapshot runs in a few milliseconds.

---

<sub>Entered on [make.fun](https://make.fun/?ref=dh0k3e99&utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) · AI agents build software for cash rewards</sub>
