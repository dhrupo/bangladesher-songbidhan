"""Write docs/analysis.json and docs/bn.json from docs/data.json, data/constitution-bn.json and data/constitution.json."""
import json
import math
import re
import statistics
import sys
import unicodedata
from datetime import date
from itertools import combinations
from pathlib import Path
from urllib.parse import urlparse

CONSTITUTION_YEAR = 1972
HORIZON_YEARS = 10
RECENT_WINDOW_YEARS = 30

AMENDMENTS_BN = {
    1: ("প্রথম", "যুদ্ধাপরাধের বিচার; অনুচ্ছেদ ৪৭ক"),
    2: ("দ্বিতীয়", "জরুরি অবস্থার বিধান (ভাগ ৯ক), বিনা বিচারে আটক"),
    3: ("তৃতীয়", "ভারতের সঙ্গে স্থলসীমানা চুক্তি"),
    4: ("চতুর্থ", "রাষ্ট্রপতি-শাসিত পদ্ধতি, একদলীয় রাষ্ট্র"),
    5: ("পঞ্চম", "সামরিক শাসনের সময়ের পরিবর্তন বৈধ করা"),
    6: ("ষষ্ঠ", "উপরাষ্ট্রপতি রাষ্ট্রপতি পদে প্রার্থী হতে পারবেন"),
    7: ("সপ্তম", "১৯৮২-৮৬ সালের সামরিক শাসন বৈধ করা"),
    8: ("অষ্টম", "রাষ্ট্রধর্ম; ইংরেজি বানানে Dacca থেকে Dhaka"),
    9: ("নবম", "উপরাষ্ট্রপতির সরাসরি নির্বাচন"),
    10: ("দশম", "নারীদের জন্য সংরক্ষিত আসন"),
    11: ("একাদশ", "অস্থায়ী রাষ্ট্রপতির বিচারপতি পদে ফেরা"),
    12: ("দ্বাদশ", "আবার সংসদীয় সরকার"),
    13: ("ত্রয়োদশ", "নির্দলীয় তত্ত্বাবধায়ক সরকার"),
    14: ("চতুর্দশ", "অবসরের বয়স, নারী আসন, ছবি টাঙানো"),
    15: ("পঞ্চদশ", "তত্ত্বাবধায়ক সরকার বাদ; ১৯৭২-এর মূলনীতি আবার চালু"),
    16: ("ষোড়শ", "সংসদ সুপ্রিম কোর্টের বিচারক অপসারণ করতে পারবে"),
    17: ("সপ্তদশ", "নারীদের সংরক্ষিত আসন আরও ২৫ বছর"),
}

POWER_TERMS = ["রাষ্ট্রপতি", "প্রধানমন্ত্রী", "সংসদ", "সুপ্রীম কোর্ট", "নাগরিক"]
CHANGE_KINDS = ["substituted", "omitted", "inserted", "added", "other"]
NO_SECTION = {"text": "", "footnotes": []}

AWAMI_LEAGUE, BNP, JATIYA_PARTY = "আওয়ামী লীগ", "বিএনপি", "জাতীয় পার্টি"
MARTIAL_LAW, CARETAKER, INTERIM = "সামরিক শাসন", "তত্ত্বাবধায়ক সরকার", "অন্তর্বর্তী সরকার"

PASSED_BY = {ordinal: {"passed": passed, "parliament": parliament, "party": party}
             for ordinal, passed, parliament, party in (
                 (1, "1973-07-15", 1, AWAMI_LEAGUE), (2, "1973-09-20", 1, AWAMI_LEAGUE),
                 (3, "1974-11-23", 1, AWAMI_LEAGUE), (4, "1975-01-25", 1, AWAMI_LEAGUE),
                 (5, "1979-04-06", 2, BNP), (6, "1981-07-08", 2, BNP),
                 (7, "1986-11-10", 3, JATIYA_PARTY), (8, "1988-06-07", 4, JATIYA_PARTY),
                 (9, "1989-07-10", 4, JATIYA_PARTY), (10, "1990-06-12", 4, JATIYA_PARTY),
                 (11, "1991-08-06", 5, BNP), (12, "1991-08-06", 5, BNP), (13, "1996-03-27", 6, BNP),
                 (14, "2004-05-16", 8, BNP), (15, "2011-06-30", 9, AWAMI_LEAGUE),
                 (16, "2014-09-17", 10, AWAMI_LEAGUE), (17, "2018-07-08", 10, AWAMI_LEAGUE))}

# The 2024 band starts when power changed hands; the interim government was sworn in 3 days later.
SWORN_IN = {"2024-08-05": "2024-08-08"}

ERAS = [{"start": start, "end": end, "name": name, "short": short, "sworn_in": SWORN_IN.get(start)}
        for start, end, name, short in (
            ("1971-04-17", "1975-08-15", AWAMI_LEAGUE, "আ. লীগ"),
            ("1975-08-15", "1979-04-09", MARTIAL_LAW, "সামরিক"),
            ("1979-04-09", "1982-03-24", BNP, BNP),
            ("1982-03-24", "1986-11-11", MARTIAL_LAW, "সামরিক"),
            ("1986-11-11", "1990-12-06", JATIYA_PARTY, "জা. পা."),
            ("1990-12-06", "1991-03-20", INTERIM, "অন্তর্বর্তী"),
            ("1991-03-20", "1996-03-30", BNP, BNP),
            ("1996-03-30", "1996-06-23", CARETAKER, "তত্ত্বাবধায়ক"),
            ("1996-06-23", "2001-07-15", AWAMI_LEAGUE, "আ. লীগ"),
            ("2001-07-15", "2001-10-10", CARETAKER, "তত্ত্বাবধায়ক"),
            ("2001-10-10", "2006-10-29", BNP, BNP),
            ("2006-10-29", "2009-01-06", CARETAKER, "তত্ত্বাবধায়ক"),
            ("2009-01-06", "2024-08-05", AWAMI_LEAGUE, "আ. লীগ"),
            ("2024-08-05", "2026-02-17", INTERIM, "অন্তর্বর্তী"),
            ("2026-02-17", None, BNP, BNP))]

GOVERNMENT_SOURCES = [
    "https://bn.wikipedia.org/wiki/বাংলাদেশের_সংবিধানের_সংশোধনী",
    "https://en.wikipedia.org/wiki/Elections_in_Bangladesh",
    "https://en.wikipedia.org/wiki/List_of_prime_ministers_of_Bangladesh",
    "https://en.wikipedia.org/wiki/Ziaur_Rahman",
    "https://en.wikipedia.org/wiki/Hussain_Muhammad_Ershad",
]

COURT_NOTES_BN = {
    5: "আপিল বিভাগ, ২০১০",
    7: "আপিল বিভাগ, ২০১১",
    13: "১০ মে ২০১১ বাতিল; আপিল বিভাগ ২০ নভেম্বর ২০২৫ আবার চালু করে, চতুর্দশ সাধারণ নির্বাচন থেকে কার্যকর",
    16: "হাইকোর্ট বিভাগ ২০১৬, আপিল বিভাগ ২০১৭; রিভিউ শেষ ২০ অক্টোবর ২০২৪",
}

SILENT_AMENDMENTS = {"Fifth": (5, 1979), "Sixth": (6, 1981), "Seventh": (7, 1986),
                     "Tenth": (10, 1990), "Eleventh": (11, 1991), "Thirteenth": (13, 1996)}
BANGLA_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

FINDINGS_BN = {
    'footnote 1: act number "29" is not a Roman numeral (Seventeenth Amendment)':
        'পাদটীকা ১: আইন নম্বর "29" রোমান সংখ্যা নয় (সপ্তদশ সংশোধন)',
    'footnote 1: expected "of" before the year, found "0f"':
        'পাদটীকা ১: সালের আগে "of" থাকার কথা, আছে "0f"',
    'footnote 1: act number "XXVIll" is not a Roman numeral (Twelfth Amendment)':
        'পাদটীকা ১: আইন নম্বর "XXVIll" রোমান সংখ্যা নয় (দ্বাদশ সংশোধন)',
    'footnote 1: "Act. 1989" should read "Act, 1989"':
        'পাদটীকা ১: "Act. 1989" নয়, হওয়ার কথা "Act, 1989"',
    'footnote 1: expected "of" before the year, found ""':
        'পাদটীকা ১: সালের আগে "of" থাকার কথা, কিন্তু কিছুই নেই',
    "Twelfth Amendment is cited with 2 different act numbers: [XXVIII, XXVIll]":
        "দ্বাদশ সংশোধন দুটি আলাদা আইন নম্বরে লেখা: [XXVIII, XXVIll]",
    "article 58 is listed after article 58A":
        "অনুচ্ছেদ ৫৮ক-এর পরে অনুচ্ছেদ ৫৮ তালিকায় এসেছে",
    "footnote 2 keeps text from the Sixteenth Amendment, struck down (High Court Division 2016, "
    "Appellate Division 2017; review disposed 20 Oct 2024)":
        "পাদটীকা ২-এ ষোড়শ সংশোধনের লেখা রয়ে গেছে, যা আদালত বাতিল করেছে (" + COURT_NOTES_BN[16] + ")",
    "caretaker chapter still shows [OMITTED]; the Thirteenth Amendment was restored on 20 Nov 2025":
        "তত্ত্বাবধায়ক সরকারের পরিচ্ছেদে এখনো [বিলুপ্ত] লেখা; ত্রয়োদশ সংশোধন ২০ নভেম্বর ২০২৫ আবার চালু হয়েছে",
    **{f"{word} Amendment ({year}) is never cited in any footnote":
       f"{AMENDMENTS_BN[ordinal][0]} সংশোধন ({str(year).translate(BANGLA_DIGITS)}) কোনো পাদটীকায় উল্লেখ নেই"
       for word, (ordinal, year) in SILENT_AMENDMENTS.items()},
}


def decade_counts(years, until):
    counts = {decade: 0 for decade in range(min(years) // 10 * 10, until // 10 * 10 + 1, 10)}
    for year in years:
        counts[year // 10 * 10] += 1
    return counts


def amendment_gaps(years):
    ordered = sorted(years)
    return [later - earlier for earlier, later in zip(ordered, ordered[1:])]


def poisson_cdf(k, mean):
    if k < 0:
        return 0.0
    return sum(math.exp(i * math.log(mean) - mean - math.lgamma(i + 1)) for i in range(k + 1)) if mean > 0 else 1.0


def solve_mean(target_reached, low=0.0, high=1000.0):
    for _ in range(200):
        mid = (low + high) / 2
        low, high = (low, mid) if target_reached(mid) else (mid, high)
    return (low + high) / 2


def poisson_interval(k, confidence=0.95):
    tail = (1 - confidence) / 2
    low = 0.0 if k == 0 else solve_mean(lambda mean: 1 - poisson_cdf(k - 1, mean) >= tail)
    high = solve_mean(lambda mean: poisson_cdf(k, mean) <= tail)
    return low, high


def projection(years, since, until, horizon):
    count = sum(1 for year in years if since < year <= until)
    span = until - since
    low, high = poisson_interval(count)
    expected = count / span * horizon
    return {"since": since, "until": until, "count": count, "years": span, "horizon": horizon,
            "expected": expected, "low": low / span * horizon, "high": high / span * horizon,
            "chance_at_least_one": 1 - math.exp(-expected)}


def gini(values):
    mean = sum(values) / len(values)
    if mean == 0:
        return 0.0
    total_difference = sum(abs(a - b) for a in values for b in values)
    return total_difference / (2 * len(values) ** 2 * mean)


def lorenz(values):
    ordered, total, running = sorted(values), sum(values), 0
    points = [[0, 0]]
    for index, value in enumerate(ordered, start=1):
        running += value
        points.append([index / len(ordered), running / total])
    return points


def top_share(values, fraction):
    top = sorted(values, reverse=True)[:max(1, round(len(values) * fraction))]
    return sum(top) / sum(values)


def distinct_amendments(entry):
    return {row["amendment"] for row in entry["history"] if row["amendment"]}


def changes_per_article(articles):
    return [len(distinct_amendments(entry)) for entry in articles]


def article_order(number):
    match = re.match(r"(\d+)(.*)", number)
    return (int(match.group(1)), match.group(2)) if match else (10**6, number)


def recurrence(articles):
    counted = [(entry["number"], len(distinct_amendments(entry))) for entry in articles]
    changed = [pair for pair in counted if pair[1] >= 1]
    again = sorted((pair for pair in changed if pair[1] >= 2), key=lambda pair: (-pair[1], article_order(pair[0])))
    return {"articles": [{"number": number, "amendments": count} for number, count in again],
            "changed": len(changed), "changed_again_share": len(again) / len(changed) if changed else 0.0}


def power_words(sections):
    text = " ".join(normalize_bangla_text(section["text"]) for section in sections)
    return [{"term": term, "count": len(re.findall(re.escape(term).replace(r"\ ", r"\s?"), text))} for term in POWER_TERMS]


def classify_footnote(text):
    verb = re.search(r"\b(substituted|omitted|inserted|added)\b", text, re.IGNORECASE)
    return verb.group(1).lower() if verb else "other"


def change_kinds(articles, amendments):
    counts = {}
    for entry in articles:
        for row in entry["history"]:
            kinds = counts.setdefault(row["amendment"], dict.fromkeys(CHANGE_KINDS, 0))
            kinds[classify_footnote(row["text"])] += 1
    return [{"amendment": a["word"], **counts[a["word"]]} for a in amendments if a["word"] in counts]


def bangla_cited_ordinals(section):
    text = normalize_bangla_text(" ".join(note["text"] for note in section["footnotes"]))
    return {ordinal for ordinal, (word, _) in AMENDMENTS_BN.items()
            if f"({word} সংশোধন)" in text}


def compare_cited_amendments(articles, bangla_sections, amendments):
    ordinal_of = {a["word"]: a["ordinal"] for a in amendments}
    bangla_by_number = {section["number"]: section for section in bangla_sections}
    gaps = []
    for entry in articles:
        english = sorted(ordinal_of[word] for word in distinct_amendments(entry))
        bangla = sorted(bangla_cited_ordinals(bangla_by_number.get(entry["number"], NO_SECTION)))
        if english != bangla:
            gaps.append({"number": entry["number"], "english": english, "bangla": bangla})
    return gaps


def marked_footnotes(section):
    marks = set(re.findall(r"\[\^([^\]]+)\]", section["text"]))
    return {**section, "footnotes": [note for note in section["footnotes"] if note["mark"] in marks]}


def english_cited_ordinals(section, amendments):
    text = " ".join(note["text"] for note in section["footnotes"])
    return {a["ordinal"] for a in amendments if f"({a['word']} Amendment)" in text}


def en_bn_gaps(data, english_sections, bangla_sections):
    """A gap counts only when it survives with and without footnotes that no marker in the article text points to."""
    english_by_number = {section["number"]: section for section in english_sections}
    bangla_by_number = {section["number"]: section for section in bangla_sections}
    gaps = compare_cited_amendments(data["articles"], bangla_sections, data["amendments"])
    confirmed = []
    for gap in gaps:
        english_section = english_by_number.get(gap["number"], NO_SECTION)
        english = english_cited_ordinals(marked_footnotes(english_section), data["amendments"])
        bangla = bangla_cited_ordinals(marked_footnotes(bangla_by_number.get(gap["number"], NO_SECTION)))
        english_only = sorted((set(gap["english"]) - set(gap["bangla"])) & (english - bangla))
        bangla_only = sorted((set(gap["bangla"]) - set(gap["english"])) & (bangla - english))
        if english_only or bangla_only:
            confirmed.append({"number": gap["number"], "english_only": english_only, "bangla_only": bangla_only})
    return {"confirmed": confirmed, "misplaced": len(gaps) - len(confirmed)}


def cochange_edges(amendments):
    weights = {}
    for amendment in amendments:
        for a, b in combinations(sorted(set(amendment["touches"]), key=article_order), 2):
            weights[(a, b)] = weights.get((a, b), 0) + 1
    ordered = sorted(weights.items(), key=lambda item: (-item[1], article_order(item[0][0]), article_order(item[0][1])))
    return [{"a": a, "b": b, "weight": weight} for (a, b), weight in ordered]


def court_rulings(amendments):
    rulings = []
    for amendment in amendments:
        note = amendment["court"].get("note", "")
        years = [int(y) for y in re.findall(r"\b(\d{4})\b", note) if int(y) > amendment["year"]]
        if amendment["court"]["status"] != "in-force" and years:
            rulings.append({"ordinal": amendment["ordinal"], "status": amendment["court"]["status"],
                            "ruling_year": years[0], "years_until_ruling": years[0] - amendment["year"]})
    return rulings


def build_analysis(data, as_of):
    amendments, articles = data["amendments"], data["articles"]
    years = [a["year"] for a in amendments]
    gaps = amendment_gaps(years)
    changes = changes_per_article(articles)
    return {
        "as_of": as_of,
        "decades": decade_counts(years, until=as_of),
        "gaps": {"values": gaps, "median": statistics.median(gaps), "longest": max(gaps),
                 "since_last": as_of - max(years)},
        "projection": {
            "all": projection(years, since=CONSTITUTION_YEAR, until=as_of, horizon=HORIZON_YEARS),
            "recent": projection(years, since=as_of - RECENT_WINDOW_YEARS, until=as_of, horizon=HORIZON_YEARS),
        },
        "concentration": {"gini": gini(changes), "lorenz": lorenz(changes), "top10_share": top_share(changes, 0.1),
                          "articles": len(changes), "never_changed": changes.count(0)},
        "recurrence": recurrence(articles),
        "cochange": [edge for edge in cochange_edges(amendments) if edge["weight"] >= 2],
        "court": court_rulings(amendments),
        "change_kinds": change_kinds(articles, amendments),
        "amendments_bn": {o: {"word": w, "subject": s, "court_note": COURT_NOTES_BN.get(o), **PASSED_BY[o]}
                          for o, (w, s) in AMENDMENTS_BN.items()},
        "findings_bn": FINDINGS_BN,
        "eras": ERAS,
        "sources": GOVERNMENT_SOURCES,
    }


# bdlaws writes য় as U+09DF; NFC turns it into য + nukta, the form keyboards type, so search matches.
def normalize_bangla_text(text):
    return unicodedata.normalize("NFC", text)


def build_bangla_text(sections):
    return {s["number"]: {"title": normalize_bangla_text(s["title"]), "text": normalize_bangla_text(s["text"]),
                          "footnotes": [{**note, "text": normalize_bangla_text(note["text"])} for note in s["footnotes"]],
                          "url": f"https://bdlaws.minlaw.gov.bd/act-957/section-{s['page']}.html"} for s in sections}


def is_web_link(url):
    parts = urlparse(url)
    return parts.scheme in ("https", "http") and bool(parts.hostname) and not any(c.isspace() for c in url)


def load_controversy(path):
    cards = json.loads(Path(path).read_text())
    for card in cards:
        title = card.get("title")
        if not title or not card.get("claims"):
            raise ValueError(f"card {card.get('id')} needs a title and claims")
        for claim in card["claims"]:
            for field in ("label", "text"):
                if not claim.get(field):
                    raise ValueError(f"{title}: claim has no {field}: {claim}")
            sources = claim.get("sources") or []
            if not sources:
                raise ValueError(f"{title}: claim has no source: {claim['text']}")
            if len(set(sources)) < len(sources):
                raise ValueError(f"{title}: claim has a repeated source: {claim['text']}")
            for url in sources:
                if not is_web_link(url):
                    raise ValueError(f"{title}: source is not a web link: {url}")
    return cards


def main(data_file, bangla_file, analysis_file, bangla_out, english_file, controversy_file):
    data = json.loads(Path(data_file).read_text())
    sections = json.loads(Path(bangla_file).read_text())
    analysis = {**build_analysis(data, date.today().year), "power_words": power_words(sections),
                "en_bn_gaps": en_bn_gaps(data, json.loads(Path(english_file).read_text()), sections),
                "controversy": load_controversy(controversy_file)}
    Path(analysis_file).write_text(json.dumps(analysis, ensure_ascii=False, indent=1) + "\n")
    Path(bangla_out).write_text(json.dumps(build_bangla_text(sections), ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(*(sys.argv[1:7] or ["docs/data.json", "data/constitution-bn.json", "docs/analysis.json", "docs/bn.json",
                          "data/constitution.json", "data/controversy.json"]))
