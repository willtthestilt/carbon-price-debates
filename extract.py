"""Build the data files in data/ from openparliament.ca's database copy.

Nobody needs this to rerun the results: run_all.py starts from the files in data/.
To start from scratch, download the PostgreSQL copy from https://openparliament.ca/data-download/
and run:  python extract.py openparliament.public.sql.bz2
"""
import bz2, csv, gzip, html, re, sys
from collections import Counter
from pathlib import Path

START, END = "2019-04-01", "2024-12-17"      # first day of the federal charge, last sitting day while it was in force
ATLANTIC = {"NL", "NS", "NB", "PE"}
SHORT = 250                                  # speeches up to this many words are kept whole
TOPIC = re.compile("|".join([
    r"carbon[- ]tax(?:es|ed|ing)?\b|tax(?:es|ing)? on carbon|tax(?:ing)? carbon\b",
    r"carbon[- ]pric(?:e|es|ed|ing)\b|pric(?:e|es|ing) (?:on|of|for) carbon\b|pric(?:e|ing) carbon\b|carbon (?:levy|charge)\b|levy on carbon",
    r"pric(?:e|es|ing) (?:on|of|for) (?:carbon |the |greenhouse gas )?pollution|pollution[- ]pric(?:e|es|ing)\b|pric(?:e|ing) (?:carbon )?pollution|\bfuel charge",
    r"(?:carbon|climate|pollution)(?: tax| pricing| action| price)?[- ]rebate|climate (?:action )?incentive",
    r"heating oil"]), re.I)
CHAIR = re.compile(r"^(?:The (?:Assistant |Acting |Deputy |Speaker|Chair)|The Speaker|The Chair)")
TABLES = {"core_party", "core_politician", "core_electedmember", "core_riding", "hansards_document", "hansards_statement"}


def cell(x):
    if x == r"\N":
        return None
    codes = {"n": "\n", "t": "\t", "r": "\r"}
    return re.sub(r"\\(.)", lambda m: codes.get(m[1], m[1]), x) if "\\" in x else x


def rows(path):
    """Yield (table, {column: value}) for the tables we need, reading the copy as text."""
    table = None
    with bz2.open(path, "rt", encoding="utf-8", newline="\n") as f:
        for line in f:
            if table is None:
                m = re.match(r"COPY public\.(\w+) \((.*)\) FROM stdin;", line)
                if m:
                    table, columns = m[1], [c.strip().strip('"') for c in m[2].split(",")]
            elif line == "\\.\n":
                table = None
            elif table in TABLES:
                yield table, dict(zip(columns, line.rstrip("\n").split("\t")))


def paragraphs(body):
    out = []
    for m in re.finditer(r"<(p|blockquote|h\d|li)\b[^>]*>(.*?)</\1>", body or "", re.S):
        text = html.unescape(re.sub(r"<[^>]+>", "", m[2])).replace("\u202f", " ").replace("\xa0", " ")
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            out.append(text)
    return out


def sentences(text):
    text = re.sub(r"\b(Mr|Mrs|Ms|Dr|Hon|St|No|vs|Jr|Sr|Prof)\.\s", "\\1\u2024 ", text)
    text = re.sub(r"\b([A-Z])\.(?=\s?[A-Z]\.|\s[A-Z])", "\\1\u2024", text)
    parts = re.split(r"(?<=[\.\?\!”\"])\s+(?=[A-Z“\"\(\$0-9])|\n", text)
    return [p.replace("\u2024", ".").strip() for p in parts if p.strip()]


def passage(paras):
    """The whole speech if it is short. Otherwise each mention, with two sentences on either side.
    One sentence per line. A line holding [...] marks a gap."""
    s = [x for p in paras for x in sentences(p)]
    if sum(len(p.split()) for p in paras) <= SHORT:
        return "\n".join(s)
    keep = sorted({j for i, x in enumerate(s) if TOPIC.search(x) for j in range(max(0, i - 2), min(len(s), i + 3))})
    out = []
    for n, j in enumerate(keep):
        if n and j != keep[n - 1] + 1:
            out.append("[...]")
        out.append(s[j])
    return "\n".join(out)


def main(path):
    party, person, seat, riding, days, speeches, totals = {}, {}, {}, {}, {}, [], Counter()
    for table, r in rows(path):
        if table == "core_party":
            party[r["id"]] = cell(r["short_name_en"])
        elif table == "core_politician":
            person[r["id"]] = cell(r["name"])
        elif table == "core_riding":
            riding[r["id"]] = (cell(r["name_en"]), r["province"])
        elif table == "core_electedmember":
            seat[r["id"]] = (r["party_id"], r["riding_id"])
        elif table == "hansards_document" and r["document_type"] == "D" and START <= r["date"] <= END:
            days[r["id"]] = r["date"]
        elif table == "hansards_statement" and r["document_id"] in days:
            if r["written_question"] or r["member_id"] not in seat or CHAIR.match(cell(r["who_en"]) or ""):
                continue                     # written questions, witnesses and the Speaker are not party speeches
            paras = paragraphs(cell(r["content_en"]))
            words = sum(len(p.split()) for p in paras)
            who = seat[r["member_id"]]
            place, province = riding[who[1]]
            base = (days[r["document_id"]], party[who[0]], "Atlantic" if province in ATLANTIC else "Rest")
            hit = any(TOPIC.search(p) for p in paras)
            if words >= 20:
                totals[(*base, r["politician_id"], hit)] += 1
            if hit:
                speeches.append([int(r["id"]), *base, province, place, person[r["politician_id"]], r["politician_id"],
                                 "https://openparliament.ca" + cell(r["urlcache"]), words, passage(paras)])
    out = Path(__file__).parent / "data"
    out.mkdir(exist_ok=True)
    with gzip.open(out / "speeches.csv.gz", "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow("id date party region province riding speaker speaker_id url words passage".split())
        w.writerows(sorted(speeches))
    with open(out / "all_speeches.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow("date party region speaker_id mentions_carbon_price speeches".split())
        w.writerows([*k, n] for k, n in sorted(totals.items()))
    print(len(set(days.values())), "sitting days,", len(speeches), "speeches on the carbon price")


if __name__ == "__main__":
    main(sys.argv[1])
