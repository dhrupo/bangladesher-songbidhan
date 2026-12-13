import json
import math
import tempfile
import unittest
from pathlib import Path

import analyze


def article(number, *amendments):
    return {"number": number, "history": [{"amendment": a} for a in amendments]}


class AmendmentRhythmTest(unittest.TestCase):
    def test_decade_counts_include_empty_decades(self):
        self.assertEqual(analyze.decade_counts([1973, 1975, 1991, 1991], until=2026),
                         {1970: 2, 1980: 0, 1990: 2, 2000: 0, 2010: 0, 2020: 0})

    def test_gaps_between_amendments(self):
        self.assertEqual(analyze.amendment_gaps([1973, 1973, 1979, 1991]), [0, 6, 12])


class PoissonTest(unittest.TestCase):
    def test_exact_interval_matches_published_table(self):
        # Garwood exact 95% limits for k = 0, 4, 17 (chi-square tables).
        for k, low, high in ((0, 0.0, 3.689), (4, 1.090, 10.242), (17, 9.903, 27.219)):
            got = analyze.poisson_interval(k)
            self.assertAlmostEqual(got[0], low, places=3)
            self.assertAlmostEqual(got[1], high, places=3)

    def test_projection_scales_rate_to_the_horizon(self):
        p = analyze.projection([1980, 1990, 2000, 2010], since=1970, until=2010, horizon=10)
        self.assertEqual(p["count"], 4)
        self.assertEqual(p["years"], 40)
        self.assertAlmostEqual(p["expected"], 1.0)
        self.assertAlmostEqual(p["low"], 1.090 / 4, places=3)
        self.assertAlmostEqual(p["high"], 10.242 / 4, places=3)
        self.assertAlmostEqual(p["chance_at_least_one"], 1 - math.exp(-1.0))

    def test_projection_counts_only_years_inside_the_window(self):
        self.assertEqual(analyze.projection([1973, 1996, 2004], since=1996, until=2026, horizon=10)["count"], 1)


class ConcentrationTest(unittest.TestCase):
    def test_gini_of_one_article_holding_everything(self):
        self.assertAlmostEqual(analyze.gini([0, 0, 0, 4]), 0.75)

    def test_gini_of_equal_changes_is_zero(self):
        self.assertAlmostEqual(analyze.gini([2, 2, 2]), 0.0)

    def test_lorenz_curve_points(self):
        self.assertEqual(analyze.lorenz([0, 0, 0, 4]), [[0, 0], [0.25, 0], [0.5, 0], [0.75, 0], [1, 1]])

    def test_top_share(self):
        self.assertAlmostEqual(analyze.top_share([5, 1, 1, 1, 1, 1, 0, 0, 0, 0], fraction=0.1), 0.5)


class ArticleChangeTest(unittest.TestCase):
    ARTICLES = [article("1", "Fifteenth"), article("2", "Eighth", "Fifteenth", "Fifteenth"),
                article("3", "Fourth", "Twelfth", "Fifteenth"), article("4"), article("5", None)]

    def test_recurrence_ranks_by_distinct_amendments(self):
        r = analyze.recurrence(self.ARTICLES)
        self.assertEqual([(a["number"], a["amendments"]) for a in r["articles"]], [("3", 3), ("2", 2)])
        self.assertEqual(r["changed"], 3)
        self.assertAlmostEqual(r["changed_again_share"], 2 / 3)

    def test_changes_per_article_counts_distinct_amendments(self):
        self.assertEqual(analyze.changes_per_article(self.ARTICLES), [1, 2, 3, 0, 0])

    def test_cochange_edges_count_shared_amendments(self):
        edges = analyze.cochange_edges([{"touches": ["1", "2", "3"]}, {"touches": ["2", "3"]}, {"touches": []}])
        self.assertEqual(edges, [{"a": "2", "b": "3", "weight": 2}, {"a": "1", "b": "2", "weight": 1},
                                 {"a": "1", "b": "3", "weight": 1}])


class CourtTest(unittest.TestCase):
    def test_years_until_ruling_use_the_first_year_after_the_amendment(self):
        rulings = analyze.court_rulings([
            {"ordinal": 5, "year": 1979, "court": {"status": "struck-down", "note": "Appellate Division, 2010"}},
            {"ordinal": 16, "year": 2014, "court": {"status": "struck-down", "note": "High Court Division 2016, Appellate Division 2017"}},
            {"ordinal": 1, "year": 1973, "court": {"status": "in-force"}},
        ])
        self.assertEqual(rulings, [{"ordinal": 5, "status": "struck-down", "ruling_year": 2010, "years_until_ruling": 31},
                                   {"ordinal": 16, "status": "struck-down", "ruling_year": 2016, "years_until_ruling": 2}])


class BanglaTest(unittest.TestCase):
    def test_bangla_text_links_to_the_act_957_section(self):
        out = analyze.build_bangla_text([{"page": "30014", "number": "47A", "title": "অপরাধ", "text": "৪৭ক।", "footnotes": []}])
        self.assertEqual(out["47A"]["url"], "https://bdlaws.minlaw.gov.bd/act-957/section-30014.html")

    def test_bangla_text_uses_one_spelling_for_ya_with_nukta(self):
        precomposed = "মেয়াদ"
        out = analyze.build_bangla_text([{"page": "1", "number": "96", "title": precomposed, "text": precomposed,
                                          "footnotes": [{"mark": "1", "text": precomposed}]}])
        decomposed = "মেয়াদ"
        self.assertEqual(out["96"]["title"], decomposed)
        self.assertEqual(out["96"]["text"], decomposed)
        self.assertEqual(out["96"]["footnotes"][0]["text"], decomposed)

    def test_every_amendment_and_finding_in_the_export_has_bangla(self):
        data = json.loads((Path(__file__).parent.parent / "docs/data.json").read_text())
        self.assertEqual(sorted(analyze.AMENDMENTS_BN), [a["ordinal"] for a in data["amendments"]])
        missing = [f["message"] for f in data["findings"] if f["message"] not in analyze.FINDINGS_BN]
        self.assertEqual(missing, [])
        noted = sorted(a["ordinal"] for a in data["amendments"] if "note" in a["court"])
        self.assertEqual(sorted(analyze.COURT_NOTES_BN), noted)


def era_on(day):
    return next(era for era in analyze.ERAS if era["start"] <= day and (era["end"] is None or day < era["end"]))


class GovernmentTest(unittest.TestCase):
    def test_eras_start_1971_and_touch_end_to_start(self):
        self.assertEqual(analyze.ERAS[0]["start"], "1971-04-17")
        for earlier, later in zip(analyze.ERAS, analyze.ERAS[1:]):
            self.assertEqual(earlier["end"], later["start"])

    def test_last_era_is_open_to_today(self):
        self.assertEqual([era["end"] for era in analyze.ERAS].count(None), 1)
        self.assertIsNone(analyze.ERAS[-1]["end"])
        self.assertEqual(analyze.ERAS[-1]["start"], "2026-02-17")

    def test_every_amendment_has_parliament_and_party(self):
        out = analyze.build_analysis(DATA, as_of=2026)["amendments_bn"]
        self.assertEqual(sorted(out), list(range(1, 18)))
        for ordinal, row in out.items():
            self.assertTrue(row["parliament"] and row["party"] and row["passed"], ordinal)
        self.assertEqual((out[8]["parliament"], out[8]["party"]), (4, "জাতীয় পার্টি"))

    def test_amendment_party_matches_its_era(self):
        mismatched = sorted(ordinal for ordinal, row in analyze.PASSED_BY.items()
                            if era_on(row["passed"])["name"] != row["party"])
        self.assertEqual(mismatched, [5, 7])
        self.assertEqual(era_on("1979-04-06")["name"], "সামরিক শাসন")
        self.assertEqual(era_on("1986-11-10")["name"], "সামরিক শাসন")

    def test_thirteenth_amendment_passed_on_26_march_1996(self):
        self.assertEqual(analyze.PASSED_BY[13]["passed"], "1996-03-26")

    def test_2024_interim_era_records_its_swearing_in_date(self):
        interim = next(era for era in analyze.ERAS if era["start"] == "2024-08-05")
        self.assertEqual(interim["sworn_in"], "2024-08-08")
        self.assertEqual([era["start"] for era in analyze.ERAS if era["sworn_in"]], ["2024-08-05"])

    def test_analysis_lists_eras_and_sources(self):
        out = analyze.build_analysis(DATA, as_of=2026)
        self.assertEqual(out["eras"], analyze.ERAS)
        self.assertTrue(all(source.startswith("https://") for source in out["sources"]))


class PowerWordsTest(unittest.TestCase):
    def test_power_words_counts_inflected_and_compound_forms(self):
        sections = [{"text": "রাষ্ট্রপতির আদেশে রাষ্ট্রপতিকে জানানো হবে।"},
                    {"text": "সংসদ-সদস্য সংসদে বলবেন; প্রধানমন্ত্রী শুনবেন।"},
                    {"text": "সুপ্রীম কোর্টের রায় সুপ্রীমকোর্টসহ সব আদালত মানবে।"}]
        counts = {row["term"]: row["count"] for row in analyze.power_words(sections)}
        self.assertEqual(counts, {"রাষ্ট্রপতি": 2, "প্রধানমন্ত্রী": 1, "সংসদ": 2, "সুপ্রীম কোর্ট": 2, "নাগরিক": 0})

    def test_power_words_on_real_text(self):
        counts = [row["count"] for row in analyze.power_words(BANGLA_SECTIONS)]
        self.assertEqual(counts, [155, 27, 256, 36, 45])


class ChangeKindTest(unittest.TestCase):
    def test_classify_footnote(self):
        for text, kind in (("Substituted for the words \"Dacca\" by ...", "substituted"),
                           ("Clause (3) was omitted by section 2 ...", "omitted"),
                           ("Article 47A was inserted by ...", "inserted"),
                           ("Clause (4) added by ...", "added"),
                           ("Chapters I, II and III were substituted for Chapters I and II by ...", "substituted"),
                           ("Renumbered as clause (2) by ...", "other")):
            with self.subTest(text=text):
                self.assertEqual(analyze.classify_footnote(text), kind)

    def test_change_kinds_count_rows_per_amendment(self):
        articles = [{"history": [{"amendment": "Eighth", "text": "Substituted for ..."},
                                 {"amendment": "Eighth", "text": "Inserted by ..."}]},
                    {"history": [{"amendment": "Fifteenth", "text": "Omitted by ..."}, {"amendment": None, "text": "Renumbered"}]}]
        amendments = [{"word": "Eighth"}, {"word": "Ninth"}, {"word": "Fifteenth"}]
        self.assertEqual(analyze.change_kinds(articles, amendments), [
            {"amendment": "Eighth", "substituted": 1, "omitted": 0, "inserted": 1, "added": 0, "other": 0},
            {"amendment": "Fifteenth", "substituted": 0, "omitted": 1, "inserted": 0, "added": 0, "other": 0},
        ])

    def test_change_kinds_on_real_export(self):
        rows = analyze.change_kinds(DATA["articles"], DATA["amendments"])
        totals = {kind: sum(row[kind] for row in rows) for kind in analyze.CHANGE_KINDS}
        self.assertEqual(totals, {"substituted": 82, "omitted": 23, "inserted": 20, "added": 8, "other": 0})
        self.assertEqual(len(rows), 11)

    def test_article_one_holds_three_unmarked_preamble_footnotes(self):
        article_one = next(entry for entry in DATA["articles"] if entry["number"] == "1")
        english_one = next(section for section in ENGLISH_SECTIONS if section["number"] == "1")
        self.assertEqual([row["amendment"] for row in article_one["history"]], ["Fifteenth"] * 3)
        self.assertEqual(analyze.marked_footnotes(english_one)["footnotes"], [])


def bangla_section(number, *ordinals):
    return {"number": number, "footnotes": [
        {"text": f"সংবিধান ({analyze.AMENDMENTS_BN[o][0]} সংশোধন) আইন, ২০১১-এর ২ ধারাবলে"} for o in ordinals]}


PREAMBLE_NOTE = "Bangla page repeats the preamble's footnotes; no marker in this article's text"
CHAPTER_NOTE = "English page shows the chapter's footnote; no marker in this article's text"

# "misplaced": bdlaws prints the footnote on this page, but no [^n] marker in the article text points to it.
EN_BN_CHECKED = {
    "2": ("misplaced", PREAMBLE_NOTE),
    "3": ("confirmed", "English cites the Eighth Amendment (Bengali to Bangla); Bangla has no footnote"),
    "5": ("confirmed", "English cites the Eighth Amendment (Dacca to Dhaka); Bangla has no footnote"),
    "67": ("confirmed", "English cites the Fourth Amendment (words omitted); Bangla has no footnote"),
    "82": ("confirmed", "Bangla also cites the Fourteenth Amendment; English does not"),
    "84": ("misplaced", PREAMBLE_NOTE),
    "86": ("misplaced", PREAMBLE_NOTE),
    "88": ("confirmed", "English cites two Fifteenth Amendment changes; Bangla only the Twelfth"),
    "94": ("misplaced", CHAPTER_NOTE),
    "97": ("misplaced", CHAPTER_NOTE),
    "98": ("confirmed", "Bangla also cites the Fourth Amendment (words omitted); English does not"),
    "104": ("misplaced", CHAPTER_NOTE),
    "105": ("misplaced", CHAPTER_NOTE),
    "106": ("misplaced", CHAPTER_NOTE),
    "108": ("misplaced", CHAPTER_NOTE),
    "109": ("confirmed", "Bangla cites the Twelfth Amendment (courts and tribunals); English does not"),
    "110": ("misplaced", CHAPTER_NOTE),
    "111": ("misplaced", CHAPTER_NOTE),
    "112": ("misplaced", CHAPTER_NOTE),
    "113": ("misplaced", CHAPTER_NOTE),
    "129": ("confirmed", "English cites the Fifteenth Amendment (Supreme Court wording); Bangla does not"),
    "131": ("misplaced", PREAMBLE_NOTE),
    "139": ("confirmed", "English cites the Fifteenth Amendment (Supreme Court wording); Bangla does not"),
    "143": ("misplaced", PREAMBLE_NOTE),
    "152": ("confirmed", "English cites the Ninth Amendment; Bangla does not"),
}


class EnglishBanglaTest(unittest.TestCase):
    AMENDMENTS = [{"word": "Eighth", "ordinal": 8}, {"word": "Thirteenth", "ordinal": 13},
                  {"word": "Fourteenth", "ordinal": 14}, {"word": "Fifteenth", "ordinal": 15}]

    def compare(self, english, bangla):
        return analyze.compare_cited_amendments(english, bangla, self.AMENDMENTS)

    def test_english_only(self):
        self.assertEqual(self.compare([article("3", "Eighth")], [bangla_section("3")]),
                         [{"number": "3", "english": [8], "bangla": []}])

    def test_bangla_only(self):
        self.assertEqual(self.compare([article("84")], [bangla_section("84", 15)]),
                         [{"number": "84", "english": [], "bangla": [15]}])

    def test_partial_overlap(self):
        self.assertEqual(self.compare([article("82", "Fifteenth")], [bangla_section("82", 14, 15)]),
                         [{"number": "82", "english": [15], "bangla": [14, 15]}])

    def test_same_amendments_and_no_amendments_give_no_row(self):
        self.assertEqual(self.compare([article("1", "Fifteenth", "Fifteenth"), article("4")],
                                      [bangla_section("1", 15), bangla_section("4")]), [])

    def test_bangla_spelling_of_ya_is_normalized(self):
        raw = {"number": "58", "footnotes": [{"text": "সংবিধান (ত্র\u09dfোদশ সংশোধন) আইন"}]}
        self.assertEqual(self.compare([article("58", "Thirteenth")], [raw]), [])

    def test_article_missing_from_bangla_counts_as_citing_nothing(self):
        self.assertEqual(self.compare([article("5", "Eighth")], []), [{"number": "5", "english": [8], "bangla": []}])

    def test_every_difference_is_hand_checked(self):
        gaps = analyze.compare_cited_amendments(DATA["articles"], BANGLA_SECTIONS, DATA["amendments"])
        self.assertEqual(sorted(EN_BN_CHECKED), sorted(gap["number"] for gap in gaps))

    def test_en_bn_gaps_drop_amendments_named_only_in_unmarked_footnotes(self):
        english = [{"number": "109", "text": "109. Courts", "footnotes": [
            {"mark": "1", "text": "Substituted for the former Chapter I by the Constitution (Fifteenth Amendment) Act"}]}]
        bangla = [{"number": "109", "text": "১০৯। [^1]আদালত", "footnotes": [
            {"mark": "1", "text": "সংবিধান (দ্বাদশ সংশোধন) আইন"}]}]
        data = {"articles": [article("109", "Fifteenth")], "amendments": [{"word": "Twelfth", "ordinal": 12}, *self.AMENDMENTS]}
        self.assertEqual(analyze.en_bn_gaps(data, english, bangla),
                         {"confirmed": [{"number": "109", "english_only": [], "bangla_only": [12]}], "misplaced": 0})

    def test_en_bn_gaps_on_real_text(self):
        out = analyze.en_bn_gaps(DATA, ENGLISH_SECTIONS, BANGLA_SECTIONS)
        rows = {row["number"]: (row["english_only"], row["bangla_only"]) for row in out["confirmed"]}
        self.assertEqual(list(rows), ["3", "5", "67", "82", "88", "98", "109", "129", "139", "152"])
        self.assertEqual(rows["98"], ([], [4]))
        self.assertEqual(rows["109"], ([], [12]))
        self.assertEqual(rows["152"], ([9], []))
        self.assertEqual(out["misplaced"], 15)

    def test_hand_check_agrees_with_the_marker_rule(self):
        rows = analyze.en_bn_gaps(DATA, ENGLISH_SECTIONS, BANGLA_SECTIONS)["confirmed"]
        confirmed = {number for number, (verdict, _) in EN_BN_CHECKED.items() if verdict == "confirmed"}
        self.assertEqual(confirmed, {row["number"] for row in rows})

    def test_hand_check_verdicts_are_known(self):
        for number, (verdict, note) in EN_BN_CHECKED.items():
            with self.subTest(number=number):
                self.assertIn(verdict, ("confirmed", "misplaced"))
                self.assertTrue(note)


class ControversyTest(unittest.TestCase):
    def load(self, claim):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "controversy.json"
            path.write_text(json.dumps([{"id": "4", "title": "চতুর্থ সংশোধন", "claims": [claim]}]))
            return analyze.load_controversy(path)

    def test_claim_without_sources_fails(self):
        with self.assertRaisesRegex(ValueError, "চতুর্থ সংশোধন.*no source"):
            self.load({"label": "পাস", "text": "১৯৭৫ সালে পাস হয়"})

    def test_claim_with_empty_source_list_fails(self):
        with self.assertRaisesRegex(ValueError, "চতুর্থ সংশোধন.*no source"):
            self.load({"label": "পাস", "text": "১৯৭৫ সালে পাস হয়", "sources": []})

    def test_claim_with_non_http_source_fails(self):
        with self.assertRaisesRegex(ValueError, "ftp://example.org/a"):
            self.load({"label": "পাস", "text": "১৯৭৫ সালে পাস হয়", "sources": ["ftp://example.org/a"]})

    def test_source_without_host_fails(self):
        with self.assertRaisesRegex(ValueError, "not a web link"):
            self.load({"label": "পাস", "text": "১৯৭৫ সালে পাস হয়", "sources": ["https://"]})

    def test_source_with_user_but_no_host_fails(self):
        with self.assertRaisesRegex(ValueError, "not a web link"):
            self.load({"label": "পাস", "text": "১৯৭৫ সালে পাস হয়", "sources": ["https://user@"]})

    def test_card_without_title_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "controversy.json"
            path.write_text(json.dumps([{"id": "4", "claims": [{"label": "পাস", "text": "১৯৭৫",
                                                                 "sources": ["https://bdlaws.minlaw.gov.bd/act-469.html"]}]}]))
            with self.assertRaisesRegex(ValueError, "card 4.*title"):
                analyze.load_controversy(path)

    def test_card_without_claims_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "controversy.json"
            path.write_text(json.dumps([{"id": "4", "title": "চতুর্থ সংশোধন", "claims": []}]))
            with self.assertRaisesRegex(ValueError, "card 4.*claims"):
                analyze.load_controversy(path)

    def test_source_with_space_fails(self):
        with self.assertRaisesRegex(ValueError, "not a web link"):
            self.load({"label": "পাস", "text": "১৯৭৫ সালে পাস হয়", "sources": ["https:// www.thedailystar.net/x"]})

    def test_repeated_source_in_one_claim_fails(self):
        url = "https://www.thedailystar.net/a"
        with self.assertRaisesRegex(ValueError, "repeated source"):
            self.load({"label": "পাস", "text": "১৯৭৫ সালে পাস হয়", "sources": [url, url]})

    def test_claim_without_label_fails(self):
        with self.assertRaisesRegex(ValueError, "চতুর্থ সংশোধন.*label"):
            self.load({"text": "১৯৭৫ সালে পাস হয়", "sources": ["https://bdlaws.minlaw.gov.bd/act-469.html"]})

    def test_claim_without_text_fails(self):
        with self.assertRaisesRegex(ValueError, "চতুর্থ সংশোধন.*text"):
            self.load({"label": "পাস", "sources": ["https://bdlaws.minlaw.gov.bd/act-469.html"]})

    def test_valid_file_loads(self):
        claim = {"label": "পাস", "text": "১৯৭৫ সালে পাস হয়", "sources": ["https://bdlaws.minlaw.gov.bd/act-469.html"]}
        self.assertEqual(self.load(claim), [{"id": "4", "title": "চতুর্থ সংশোধন", "claims": [claim]}])


DATA = json.loads((Path(__file__).parent.parent / "docs/data.json").read_text())
BANGLA_SECTIONS = json.loads((Path(__file__).parent.parent / "data/constitution-bn.json").read_text())
ENGLISH_SECTIONS = json.loads((Path(__file__).parent.parent / "data/constitution.json").read_text())


if __name__ == "__main__":
    unittest.main()
