"""Rerun every number and the chart in results/ from the files in data/. Takes about two minutes.

    pip install -r requirements.txt
    python run_all.py
"""
import json, re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
OUT = HERE / "results"
PASS = 0.70                                   # a word list needs this much precision and recall to be used
PAUSE = "2023-10-26"                          # Ottawa announces a pause in the charge on heating oil
AROUND_PAUSE = ("2023-04-26", "2024-04-26")   # six months either side
EVENTS = {"2022-09-10": "Conservatives choose a new leader", "2023-07-01": "charge covers all four Atlantic provinces",
          PAUSE: "pause on heating oil announced", "2024-04-01": "last increase"}
MAIN = ["Conservative", "Liberal"]
BLUE, PALE_BLUE, RED = "#1f4e8c", "#5b84bd", "#c8102e"

lists = json.loads((HERE / "word_lists.json").read_text(encoding="utf-8"))
ARGUMENTS = list(lists["arguments"])
NAMES = {a: v["name"] for a, v in lists["arguments"].items()}
REACH = lists["reach"]
MENTION = [re.compile(p, re.I) for p in lists["mention"]]
RULES = {a: tuple([re.compile(p, re.I) for p in v[k]] for k in ("any", "not")) for a, v in lists["arguments"].items()}


def arguments(passage):
    """The arguments a speech makes: a phrase on the list, within two sentences of the carbon price, and no phrase that cancels it."""
    close = []
    for block in passage.split("\n[...]\n"):
        s = block.split("\n")
        said = [any(p.search(x) for p in MENTION) for x in s]
        close += [x for i, x in enumerate(s) if any(said[max(0, i - REACH):i + REACH + 1])]
    return {a: any(any(p.search(x) for p in phrases) and not any(p.search(x) for p in cancels) for x in close)
            for a, (phrases, cancels) in RULES.items()}


def score(labels, flags, which):
    """Precision and recall on one set of labelled speeches. Each speech counts for as many speeches as it stands for."""
    rows = []
    for a in ARGUMENTS:
        d = labels[(labels.argument == a) & (labels["set"] == which)]
        made, found, w = d.label.astype(bool).values, flags.loc[d.id, a].values, d.weight.values
        both = w[made & found].sum()
        rows.append(dict(argument=a, speeches=len(d), made_it=int(made.sum()), found=int(found.sum()), both=int((made & found).sum()),
                         precision=both / max(w[found].sum(), 1e-9), recall=both / max(w[made].sum(), 1e-9)))
    return pd.DataFrame(rows).round(3)


def by_party(labels, speeches, draws=4000, seed=1):
    """Share of each main party's speeches that makes each argument, from the labelled speeches, with a 95% range."""
    d = labels.merge(speeches[["id", "party"]], on="id")
    size = d.groupby("set").id.nunique()
    d["w"] = d.weight * d["set"].map(size / size.sum())
    rows = []
    for (party, a), g in d[d.party.isin(MAIN)].groupby(["party", "argument"]):
        y, w, rng = g.label.values, g.w.values, np.random.default_rng(seed)
        cells = list(g.reset_index().groupby(["set", "group"]).indices.values())
        sims = []
        for _ in range(draws):
            i = np.concatenate([c[rng.integers(0, len(c), len(c))] for c in cells])
            sims.append((w[i] * y[i]).sum() / w[i].sum())
        low, high = np.percentile(sims, [2.5, 97.5])
        rows.append(dict(party=party, argument=a, speeches=len(g), share=(w * y).sum() / w.sum(), low=low,
                         high=high if y.sum() else 3 / len(g)))      # none seen: the usual upper limit of 3 in n
    return pd.DataFrame(rows).round(3)


def share(d, by=None):
    """Share of speeches that mention the carbon price, for all of d or for each group in it."""
    t = d.assign(hits=d.speeches * d.mentions_carbon_price)
    t = (t.groupby(by) if by else t)[["hits", "speeches"]].sum()
    return t.hits / t.speeches


def gap(d, draws=4000, seed=1):
    """Atlantic share minus the rest of the party's share, with a 95% range from redrawing MPs, since one MP's speeches are alike."""
    g = d.assign(hit=d.speeches * d.mentions_carbon_price).groupby(["region", "speaker_id"])[["hit", "speeches"]].sum()
    a, r = g.loc["Atlantic"].values, g.loc["Rest"].values
    of, rng = lambda x: x[:, 0].sum() / x[:, 1].sum(), np.random.default_rng(seed)
    sims = [of(a[rng.integers(0, len(a), len(a))]) - of(r[rng.integers(0, len(r), len(r))]) for _ in range(draws)]
    return dict(atlantic=of(a), rest=of(r), gap=of(a) - of(r), low=np.percentile(sims, 2.5), high=np.percentile(sims, 97.5),
                atlantic_mps=len(a), rest_mps=len(r), atlantic_speeches=int(a[:, 1].sum()), rest_speeches=int(r[:, 1].sum()))


def chart(party, mentions, costs, others, day):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 10.5,
                         "axes.titlelocation": "left", "axes.labelsize": 9.5, "xtick.labelsize": 9, "ytick.labelsize": 9})
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.9), width_ratios=[1, 1.15])
    order = ["costs_people_more", "hurts_farms_or_business", "does_not_help_the_climate", "unfair_between_regions",
             "gives_the_money_back", "helps_the_climate"]
    for name, colour, mark, up in (("Conservative", BLUE, "o", 0.15), ("Liberal", RED, "s", -0.15)):
        d = party[party.party == name].set_index("argument").loc[order]
        y = np.arange(len(order))[::-1] + up
        left.hlines(y, 100 * d.low, 100 * d.high, color=colour, lw=1.6)
        left.plot(100 * d.share, y, mark, color=colour, ms=6.5, clip_on=False, zorder=3)
    left.set_yticks(range(len(order))[::-1], [NAMES[a] for a in order], fontsize=9.5)
    left.set(xlim=(-2, 80), ylim=(-0.6, 5.75), xlabel="Share of the party's speeches on the carbon price (%)")
    left.set_title("The two main parties almost never made\neach other's arguments", pad=20)
    left.grid(axis="x", color="#e6e6e6", lw=0.8)
    left.set_axisbelow(True)
    plain = dict(facecolor="white", edgecolor="none", pad=1)      # keeps the gridlines from running through a label
    left.text(70, 5.36, "Conservatives", color=BLUE, ha="center", va="bottom", fontsize=9.5, bbox=plain)
    left.text(4, 4.85, "Liberals", color=RED, ha="left", va="center", fontsize=9.5, bbox=plain)

    when = lambda s: day.reindex(s.index)          # each quarter sits at its average sitting day
    full = pd.period_range("2019Q2", "2024Q4", freq="Q").astype(str)
    con, lib, cost = (s.reindex(full) for s in (mentions.Conservative, mentions.Liberal, costs))
    right.plot(when(con), 100 * con, "o-", color=BLUE, ms=4.5, lw=1.8)
    right.plot(when(cost), 100 * cost, "o--", color=PALE_BLUE, ms=4.5, mfc="white", lw=1.4)
    right.plot(when(lib), 100 * lib, "s-", color=RED, ms=4.5, lw=1.8)
    for n, event in enumerate(EVENTS, 1):
        right.axvline(pd.Timestamp(event), color="#8a8a8a", lw=0.9, ls=":", zorder=0)
        right.text(pd.Timestamp(event), 31.2, str(n), ha="center", va="bottom", fontsize=9)
    right.set(ylim=(0, 31), xlim=(pd.Timestamp("2019-03-15"), pd.Timestamp("2025-01-01")), ylabel="Share of all the party's speeches (%)")
    right.set_title("The carbon price came up far more often after\nthe Conservatives chose a new leader in 2022", pad=20)
    right.grid(axis="y", color="#e6e6e6", lw=0.8)
    right.set_axisbelow(True)
    for y, words, colour in ((24.6, "Conservatives mention it", BLUE), (16.4, "and say it costs\npeople more", "#3f6aa6"), (9.6, "Liberals mention it", RED)):
        right.text(pd.Timestamp("2022-05-10"), y, words, color=colour, ha="right", va="center", fontsize=9.5, bbox=plain)
    right.text(pd.Timestamp("2019-05-01"), 29.6, others, color="#5a5a5a", ha="left", va="top", fontsize=9, bbox=plain)
    key = "   ".join(f"{n}  {pd.Timestamp(d):%B %Y}: {t}" for n, (d, t) in enumerate(EVENTS.items(), 1))
    fig.text(0.985, 0.015, key.replace("   3", "\n3"), ha="right", va="bottom", fontsize=9, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.09, 1, 1), w_pad=2.5)
    return fig


def main(which="test"):
    OUT.mkdir(exist_ok=True)
    speeches = pd.read_csv(HERE / "data/speeches.csv.gz")
    everything = pd.read_csv(HERE / "data/all_speeches.csv")
    labels = pd.read_csv(HERE / "data/labels.csv")
    quarter = lambda d: pd.PeriodIndex(pd.to_datetime(d), freq="Q").astype(str)

    # 1. What each party argued, from the labelled speeches
    party = by_party(labels, speeches)
    party.to_csv(OUT / "arguments_by_party.csv", index=False)

    # 2. Which word lists are accurate enough to count with
    flags = pd.DataFrame([arguments(p) for p in speeches.passage], index=speeches.id)
    scores = score(labels, flags, which)
    scores["used"] = (scores.precision >= PASS) & (scores.recall >= PASS)
    scores.to_csv(OUT / "word_list_scores.csv", index=False)
    used = list(scores.argument[scores.used])

    # 3. Those arguments across all the speeches, by quarter and around the pause
    d = speeches.join(flags[used], on="id")
    d["quarter"], d["when"] = quarter(d.date), np.where(d.date >= PAUSE, "after the pause", "before the pause")
    table = lambda g: g[used].mean().join(g.size().rename("speeches")).round(3)
    table(d.groupby("party")).to_csv(OUT / "word_list_totals.csv")
    table(d[d.party.isin(MAIN)].groupby(["party", "quarter"])).to_csv(OUT / "arguments_by_quarter.csv")
    table(d[d.party.isin(MAIN) & d.date.between(*AROUND_PAUSE)].groupby(["party", "when"])).to_csv(OUT / "arguments_around_the_pause.csv")

    # 4. How often each party mentioned the carbon price at all
    everything["quarter"] = quarter(everything.date)
    mentions = share(everything, ["quarter", "party"]).unstack()
    mentions.round(4).to_csv(OUT / "mentions_by_quarter.csv")
    spans = {"January to June 2022": ("2022-01-01", "2022-06-30"), "September to December 2022": ("2022-09-10", "2022-12-31"),
             "six months before the pause": (AROUND_PAUSE[0], "2023-10-25"), "six months after the pause": (PAUSE, AROUND_PAUSE[1]),
             "whole period": ("2019-04-01", "2024-12-17")}
    pd.DataFrame({k: share(everything[everything.date.between(*v)], "party") for k, v in spans.items()}).T.round(4).to_csv(OUT / "mentions_by_period.csv", index_label="period")
    rows = [dict(party=p, period=k, **gap(everything[(everything.party == p) & everything.date.between(*spans[k])]))
            for p in MAIN for k in ("six months before the pause", "six months after the pause")]
    pd.DataFrame(rows).round(3).to_csv(OUT / "atlantic_and_the_rest.csv", index=False)

    # 5. Which of the budget officer's results each party gave
    officer = pd.read_csv(HERE / "data/budget_officer.csv").merge(speeches[["id", "party"]], on="id")
    pd.crosstab(officer.party, officer.result).to_csv(OUT / "budget_officer.csv")

    # 6. The chart
    con = d[d.party == "Conservative"]
    costs = con[con.words >= 20].groupby("quarter").costs_people_more.sum() / everything[everything.party == "Conservative"].groupby("quarter").speeches.sum()
    day = everything.drop_duplicates("date").groupby("quarter").date.agg(lambda d: pd.to_datetime(d).mean())
    small = {p: share(everything[everything.party == p]) for p in ("NDP", "Bloc")}
    fig = chart(party, mentions, costs, ", ".join(f"{p} {s:.0%}" for p, s in small.items()) + " overall", day)
    fig.savefig(OUT / "chart.png", dpi=200)
    for f in sorted(OUT.glob("*.csv")):
        print(f"\n{f.name}\n{pd.read_csv(f).to_string(index=False)}")
    return fig


if __name__ == "__main__":
    main()
