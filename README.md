# Bangladesher Songbidhan

A Lean 4 checker for the Constitution of the People's Republic of Bangladesh, as published on
[bdlaws](https://bdlaws.minlaw.gov.bd/act-367.html). Inspired by [Leanvidhan](https://github.com/Kuberwastaken/leanvidhan),
which does the same for India.

bdlaws marks every change to the 1972 text with a footnote, for example "substituted by the Constitution (Fifteenth
Amendment) Act, 2011 (Act XIV of 2011), section 31". This project loads all 170 sections and their 133 footnotes into
Lean. It replays the 17 amendments as a timeline and checks the published text for mechanical mistakes.

## What it finds today

```
$ lake exe songbidhan check
ERROR [act-number] art 65: footnote 1: act number "29" is not a Roman numeral (Seventeenth Amendment)
WARN  [citation-typo] art 65: footnote 1: expected "of" before the year, found "0f"
ERROR [act-number] art 119: footnote 1: act number "XXVIll" is not a Roman numeral (Twelfth Amendment)
WARN  [citation-typo] art 125: footnote 1: "Act. 1989" should read "Act, 1989"
WARN  [citation-typo] art 152: footnote 1: expected "of" before the year, found ""
ERROR [act-number] art -: Twelfth Amendment is cited with 2 different act numbers: [XXVIII, XXVIll]
WARN  [article-order] art 58: article 58 is listed after article 58A
ERROR [court-ruling] art 96: footnote 2 keeps text from the Sixteenth Amendment, struck down (...; review disposed 20 Oct 2024)
WARN  [court-ruling] art 58B-58E: caretaker chapter still shows [OMITTED]; the Thirteenth Amendment was restored on 20 Nov 2025
INFO  [silent-amendment] art -: Fifth Amendment (1979) is never cited in any footnote
...
170 sections, 133 cited footnotes, 15 findings (4 errors)
```

The two court findings matter most:

- Article 96 still says Parliament removes judges. That is the Sixteenth Amendment text, which the Appellate Division
  struck down. Its review was disposed on 20 Oct 2024, and the Supreme Judicial Council is back.
- Chapter IIA (Articles 58B to 58E, the non-party caretaker government) still reads `[OMITTED]`. The Appellate Division
  restored the Thirteenth Amendment on 20 Nov 2025, to apply from the 14th general election.

Six amendments (5th, 6th, 7th, 10th, 11th, 13th) leave no footnote at all. Courts struck down or reversed some of
them, and later amendments overwrote the rest.

## Checks

| Check | What it looks for |
|---|---|
| `act-number` | Act numbers that are not canonical Roman numerals, or one amendment cited with different numbers |
| `act-year` | Footnote year differs from the amendment's year |
| `citation-typo` | `0f` for `of`, a missing `of`, `Act.` for `Act,` |
| `unknown-amendment`, `unparsed-footnote` | A footnote that names an amendment this project cannot read |
| `footnote-marker` | A `[^n]` marker in the text with no footnote `n` |
| `article-order` | Articles listed out of order |
| `dead-reference` | "article N" pointing at an omitted or missing article |
| `court-ruling` | Text from an amendment a court struck down, or a restored chapter still omitted |
| `stale-term` | Vice-President, Deputy Prime Minister, Dacca, Martial Law in the live text |
| `silent-amendment` | An amendment no footnote mentions |

`Tests.lean` pins every finding above with `#guard`, so a bdlaws fix breaks the build until the pin moves. Synthetic
cases prove that the checks that find nothing today (`dead-reference`, `stale-term`, `footnote-marker`) still fire.
`Songbidhan/Amendments.lean` proves that there are 17 amendments, numbered 1 to 17, in date order.

## Website

Live at <https://dhrupo.github.io/bangladesher-songbidhan/>.

`docs/` is a GitHub Pages site, written in Bangla, in four parts: the amendment history, the published text and
its findings, the contested amendments, and where the numbers point if the past rate holds. The charts are plain SVG
(`docs/charts.js`), with no build step. The page reads three files:

- `docs/data.json` comes from the checker itself.
- `docs/bn.json` holds the official Bangla text of each article, from bdlaws act-957.
- `docs/analysis.json` holds the analysis: decade counts, gaps, an exact Poisson projection, Gini/Lorenz
  concentration, recurrence, co-change pairs, court-ruling delays, power words, kinds of change, English vs
  Bangla footnote gaps, and the controversy cards.

The controversy cards live in `data/controversy.json`, edited by hand. Each claim needs a label, a text and at least
one source link; `scripts/analyze.py` stops if one is missing.

```sh
lake exe songbidhan export > docs/data.json
scripts/fetch_bn.sh                  # writes data/constitution-bn.json from bdlaws act-957
python3 scripts/analyze.py           # reads data/constitution.json and data/controversy.json too;
                                     # writes docs/analysis.json and docs/bn.json
python3 -m unittest discover -s scripts -p 'test_*.py'
npm install && npx playwright test   # serves docs/ and checks the page
```

Run `scripts/analyze.py` from the repo root. With no arguments it uses its default paths. To change one, pass all
six in this order:
`docs/data.json` `data/constitution-bn.json` `docs/analysis.json` (output) `docs/bn.json` (output)
`data/constitution.json` `data/controversy.json`.

The forecast is a trend, not a prediction about politics: it assumes the past rate of amendment holds, and shows a
95% range because 17 amendments is a small sample.

## Use it

```sh
lake build                              # builds and runs every #guard and theorem
lake exe songbidhan check               # all findings
lake exe songbidhan timeline            # each amendment and the articles it touched
lake exe songbidhan history 96          # one article's amendment history
lake exe songbidhan find "state religion"
```

Refresh the data from bdlaws (about one minute, one request every 0.3 s):

```sh
scripts/fetch.sh      # writes data/constitution.json and Songbidhan/Data.lean
```

## Limits

- This checks the published text and its footnotes, not legal meaning. It cannot tell whether a clause is wise or valid.
- The history comes from bdlaws footnotes, not from the 1972 text replayed word by word. Where bdlaws leaves no
  footnote, the history is silent.
- Court rulings are entered by hand in `Songbidhan/Amendments.lean`. Only rulings with a clear final outcome are
  there. The Fifteenth Amendment's partly struck sections are not modelled clause by clause.
- These tables in `scripts/analyze.py` are typed by hand. Check a source before you change one.
  - `PASSED_BY`: pass dates, parliaments and parties. A unit test pins the Thirteenth Amendment date (26 March 1996).
  - `ERAS`, `SWORN_IN`: governments and their dates.
  - `GOVERNMENT_SOURCES`: the links behind the pass dates and governments.
  - `AMENDMENTS_BN`: Bangla names and subjects.
  - `COURT_NOTES_BN`, `SILENT_AMENDMENTS`: court notes and amendments that no footnote cites.
  - `POWER_TERMS`: the power words counted on the page.
  - `FINDINGS_BN`: Bangla text for each finding, keyed by the checker's exact English message. Reword a message in
    Lean and you must update its key here; a unit test fails until you do.
