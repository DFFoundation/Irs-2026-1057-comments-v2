#!/usr/bin/env python3
"""
build_arg_data.py — data for IRS-2026-1057 V2, the argument browser read against the final rule
(TD 10064, 91 FR 85190). Schema of the kit's browser_arg/index.html (RUNBOOK Phase 11, "The argument browser").
Adapted 2026-12-23 from ~/Claude/eoir-2026-0001/browser_arg/build_arg_data.py; nothing of EOIR's is kept but the schema.

    python3 browser_arg/build_arg_data.py

Reads only; writes only browser_arg/data/. It never touches site/ (V1), the published repo or Airtable.

  comments.json   META + one record per letter of the V1 index (site/data/docs.json, the Airtable build's output)
  arguments.json  sections + one argument per comment-and-answer unit of the final rule
                  (argfinal_2026-12-23/rule_text/final_rule_comment_outline.json), with the IRS's description of the
                  comment and its answer, then the X codes: arguments the final rule does not describe
                  (argfinal_2026-12-23/map_r3/gap_vocabulary.json)
  text/<id>.json  the letter text V1 serves (site/data/text), so both versions show the same text
  search.json     id -> lower-cased text

Where a letter's argument codes come from: the 1,325 claims of argunits_2026-11-06 (each with a verbatim quote, gated
under sqk) and argfinal_2026-12-23/map_r3/claim_map.json, which assigns each claim to the unit that describes it or to
none. No letter was re-read for V2. The quote shown for a letter under a code is the quote of that letter's first
claim mapped to the code. Every quote is re-checked here against the letter's text; one failure stops the build.

Differences from V1 that are deliberate:
  * V1's "Arguments made" facet (23 argument types, docs.json `arg`) and its sector facet (`sec`) are not carried:
    V2's Arguments facet is the final rule's units. NAMES.md: the Arguments made facet is not the argument browser.
  * The comment box is not shown or searched, as in V1 ("Only attached documents are indexed").
  * A regulations.gov title is carried only for organizations; an individual's title holds their name.
"""
import collections, csv, datetime, json, os, re, sys
csv.field_size_limit(sys.maxsize)
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(HERE)
OUT = os.path.join(HERE, "data")
F = os.path.join(P, "argfinal_2026-12-23")
A = os.path.join(P, "argunits_2026-11-06")
sys.path.insert(0, os.path.join(P, "scripts"))
from apply_deepclass import sqk  # noqa: E402

PREFIX = "IRS-2026-1057-"
MARK = "===== DOCUMENT TEXT ====="
GAP_TAG = "Not addressed in the final rule"      # the tag an X code carries in the argument list (kit style rt-none)
RTYPE = {"revised": ("adopted", "Rule revised"), "scope": ("conclusory", "Called outside the scope"),
         "answered": ("substantive", "Answered, no change")}

O = json.load(open(os.path.join(F, "rule_text", "final_rule_comment_outline.json")))
DOCS = json.load(open(os.path.join(P, "site", "data", "docs.json")))
ORDER = json.load(open(os.path.join(P, "site", "data", "search-index.json")))["docs"]
ROWS = {r["Document ID"]: r for r in csv.DictReader(open(os.path.join(P, "exports", "mv7-aiyt-a193.csv"), encoding="utf-8-sig"))}
CORPUS = {}
for ln in open(os.path.join(P, "comment_corpus.jsonl"), encoding="utf-8"):
    r = json.loads(ln); CORPUS[r["document_id"]] = r
# map_r3 = round 2 with unit B split into B.a / B.b (scripts/check_bsplit.py); its gap vocabulary adds X.9-X.13
CMAP = json.load(open(os.path.join(F, "map_r3", "claim_map.json")))
GAPF = os.path.join(F, "map_r3", "gap_vocabulary.json")
GAP = json.load(open(GAPF)) if os.path.exists(GAPF) else {"gaps": []}
TAX = json.load(open(os.path.join(A, "cluster", "taxonomy_frozen.json")))
REP = json.load(open(os.path.join(A, "check_report.json")))["records"]
SCOPE = json.load(open(os.path.join(A, "scope.json")))["ids"]
HEAD = {h["id"]: h for h in O["headings"]}

arg_of = {cid: a["code"] for a in TAX["arguments"] for v in a["variants"] for cid in v["claim_ids"]}
gap_of = {}                                   # frozen argument code -> X code; "*" = every other frozen argument
for g in GAP["gaps"]:
    for fa in g["frozen_arguments"]:
        if fa in gap_of: sys.exit("frozen argument %s is in two gap entries" % fa)
        gap_of[fa] = g["code"]

# ---- the claims, re-gated, with their codes
codes_of, quote_of, allq, n_claims, n_coded, failed = {}, {}, {}, 0, 0, []
claim_rows = []                               # (document id, claim id, quote, codes) for data/topics.json
uncoded = collections.Counter()
for did in SCOPE:
    r = REP[did]
    rec = next(x for x in json.load(open(os.path.join(A, "outputs", r["shard"] + ".json"))) if x["document_id"] == did)
    hay = sqk(open(os.path.join(A, "letters", did + ".txt"), encoding="utf-8").read().split(MARK, 1)[1])
    cs, qs = [], {}
    for i, c in enumerate(rec["claims"]):
        cid = "%s#%d" % (did[len(PREFIX):], i)
        n_claims += 1
        if sqk(c["quote"]) not in hay:
            failed.append(cid); continue
        m = CMAP[cid]["codes"]
        if not m:
            g = gap_of.get(arg_of[cid]) or gap_of.get("*")
            m = [g] if g else []
            if not g: uncoded[arg_of[cid]] += 1
        if m: n_coded += 1
        claim_rows.append((did, cid, c["quote"], list(m)))
        for code in m:
            allq.setdefault(did, {}).setdefault(code, []).append(c["quote"])
            if code not in cs:
                cs.append(code); qs[code] = c["quote"]
    codes_of[did], quote_of[did] = cs, qs
json.dump(allq, open(os.path.join(F, "claims_by_code.json"), "w"), ensure_ascii=False)     # every quote behind each letter's code
if failed:
    sys.exit("%d quote(s) not found verbatim in their letter, e.g. %s" % (len(failed), failed[:5]))
print("gate: %d claims in %d letters, every quote found verbatim (sqk); %d carry a code, %d carry none" % (
    n_claims, len(SCOPE), n_coded, n_claims - n_coded))

# ---- arguments.json
unit_order = [u["code"] for u in O["units"]]
args = []
for u in O["units"]:
    rt, title = RTYPE[u["response_type"]]
    h = HEAD[u["heading_id"]]
    args.append({"code": u["code"], "label": u["label"], "section": u["section"], "side": "Oppose", "family": None,
                 "family_name": None, "va_title": title, "in_outline": True, "response_type": rt,
                 "va_page": u["answer_page"], "va_text": u["answer_text"], "va_heading": h["heading"],
                 "described_page": u["page"], "described_text": u["described_text"], "described_line": u["desc_lines"][0],
                 "answered_line": u["answer_lines"][0], "includes": [], "leads": {}, "leads_judged": False,
                 "heading_id": u["heading_id"]})
for g in GAP["gaps"]:
    args.append({"code": g["code"], "label": "Not in IRS outline: " + g["label"], "section": "GAP", "side": g["side"],
                 "family": None, "family_name": None, "va_title": GAP_TAG, "in_outline": False, "response_type": "none",
                 "va_page": None, "va_text": [], "va_heading": "", "described_page": None, "described_text": [],
                 "described_line": None, "answered_line": None, "includes": g.get("includes", []), "leads": {}, "leads_judged": False,
                 "list_only": bool(g.get("list_only"))})
rank = {a["code"]: i for i, a in enumerate(args)}

# ---- the argument view's left navigation: short names for the final rule's sections and sub-headings.
# DRAFT 2026-12-23, drafted from the headings; not ratified by Julia. `key` is the page's section key (the first
# letter of the section code, or GAP). A section whose units all sit directly under it has no sub-heading rows.
NAV_SHORT = {"A": "Credits as federal public benefits", "A.1": "Congress legislated specifically", "A.2": "Statutory authority",
             "A.3": "Placement under section 6401", "A.4": "Harms to taxpayers and children", "A.5": "Implementation and compliance",
             "A.6": "Adoption credit", "A.7": "Tax treaties", "B": "Definition of “qualified alien”",
             "C": "The “refunded portion”", "C.1": "The term itself", "C.2": "Computation and ordering",
             "D": "Timing of status", "E": "Joint returns", "F": "Self-certification", "F.1": "Statutory authority",
             "F.2": "Penalties", "G": "Miscellaneous", "G.1": "Preparer due diligence", "G.2": "Applicability date",
             "G.3": "Interest and limitation periods", "SA": "Special analyses", "SA.I": "Economic analysis",
             "SA.II": "Paperwork Reduction Act"}
_ids = {h["id"] for h in O["headings"]} | {x["code"] for x in O["sections"]}
if _ids != set(NAV_SHORT):
    sys.exit("NAV_SHORT does not match the outline's sections and headings: %s" % sorted(_ids ^ set(NAV_SHORT)))
nav = []
for sec in O["sections"]:
    kids = [h["id"] for h in O["headings"] if h["units"] and h["id"] != sec["code"] and
            next(u for u in O["units"] if u["heading_id"] == h["id"])["section"] == sec["code"]]
    nav.append({"key": sec["code"][0], "code": sec["code"], "label": NAV_SHORT[sec["code"]],
                "kids": [{"id": k, "label": NAV_SHORT[k]} for k in kids]})
if GAP["gaps"]:
    nav.append({"key": "GAP", "code": "X", "label": GAP_TAG, "kids": []})

# ---- records
RESPF = os.path.join(F, "responds", "irs_responds_to.json")          # confirmed matches only (Julia's calls)
RESP = json.load(open(RESPF))["records"] if os.path.exists(RESPF) else {}
records = []
for d in DOCS:
    did = d["id"]; row = ROWS[did]; kind = d.get("ctype") or ""
    codes = sorted(codes_of.get(did, []), key=lambda c: rank[c])
    records.append({"id": did, "url": d["url"], "org": d.get("org") or "",
        "title": (row.get("Title") or "") if kind == "Organization" else "",
        "date": (row.get("Posted Date") or "")[:10], "comment": "", "has_attachment": True, "family_size": None,
        "kind": kind, "status": "classified", "position": d.get("pos") or "", "position_quote": "",
        "argument_status": "Substantive argument" if codes else "", "arguments": codes,
        "argument_quotes": {c: quote_of[did][c] for c in codes},
        "subtype": d.get("sub") or "", "filing": d.get("ft") or [], "evidence": d.get("ev") or [],
        "attributes": d.get("attr") or [], "scope": d.get("geo") or "", "state": d.get("st") or "",
        "va_responds": [{"code": x["code"], "sentence": x["sentence"]} for x in RESP.get(did, [])],
        "provisions": d.get("prov") or [], "legal_claims": [], "asks": d.get("asks") or []})

# strongest versions (argfinal_2026-12-23/strongest/review.csv), when they exist: the kit's load_leads
LEADS = os.path.join(F, "strongest", "review.csv")
LEADS_MAN = os.path.join(F, "strongest", "manifest.json")
def load_leads(in_browser):
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    stats = {"versions_selected": 0, "versions_reviewed": 0}
    if not os.path.exists(LEADS):
        return {}, stats
    rows = [r for r in csv.DictReader(open(LEADS, encoding="utf-8")) if r["status"] == "ok"]
    stats["versions_selected"] = len(rows)
    stats["versions_reviewed"] = sum(bool((r.get("call") or "").strip()) for r in rows)
    merges = []
    for r in rows:
        call_ = (r.get("call") or "").strip().lower()
        if call_ == "drop" or r["lead"] not in in_browser:
            continue
        if call_.startswith("merge:"):
            merges.append((r, call_.split(":", 1)[1])); continue
        out[r["argument"]][r["side"]].append({
            "rank": int(r["rank"] or 0), "version": r["version"], "lead": r["lead"], "excerpt": r["excerpt"],
            "also": [x for x in r["also"].split() if x in in_browser],
            "va_quote": r["va_counterpoint"] if r["va_gate"] == "ok" else "", "va_answers": r["va_answers"].startswith("yes"),
            "va_note": r["va_note"], "reviewed": call_ == "keep"})
    for r, into in merges:
        tgt = next((v for v in out[r["argument"]][r["side"]] if str(v["rank"]) == into), None)
        if not tgt:
            print("MERGE TARGET MISSING: %s %s rank %s -> rank %s (card left out)" % (r["argument"], r["side"], r["rank"], into)); continue
        for x in [r["lead"]] + r["also"].split():
            if x in in_browser and x != tgt["lead"] and x not in tgt["also"]:
                tgt["also"].append(x)
        tgt["reviewed"] = True
    for sides in out.values():
        for v in sides.values():
            v.sort(key=lambda x: x["rank"])
    return {k: dict(v) for k, v in out.items()}, stats

leads, lead_stats = load_leads({x["id"] for x in records})
judged = json.load(open(LEADS_MAN))["arguments"] if os.path.exists(LEADS_MAN) else {}
import glob
ran = {x["argument"] for fp in glob.glob(os.path.join(F, "strongest", "output", "leads_batch_*.json")) for x in json.load(open(fp))}
for a in args:
    a["leads"] = leads.get(a["code"], {})
    a["leads_run"] = a["code"] in ran          # a judge has scored this argument (it may have selected no version)
    a["leads_judged"] = any(v.get("judged") for v in judged.get(a["code"], {}).values())
    hit = [x for x in records if a["code"] in x["arguments"] or any(v["code"] == a["code"] for v in x["va_responds"])]
    a["filings"] = len(hit)
    a["by_position"] = dict(collections.Counter(x["position"] or "(blank)" for x in hit))
    a["by_kind"] = dict(collections.Counter(x["kind"] or "Not determined" for x in hit))

stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
n_att = len(CORPUS)
meta = {"docket": "IRS-2026-1057", "rin": "1545-BS06",
        "title": "PRWORA and Refundable Tax Credits Rule",
        "subtitle": "Comment letters: filings that attached a document",
        "final_rule_url": "https://www.federalregister.gov/d/2026-26208", "final_rule_cite": "91 FR 85190 (Dec. 23, 2026)",
        "va_not_addressed_note": O["not_addressed_note"], "built": stamp, "prototype": "--release" not in sys.argv,
        "totals": {"va_comments": O["agency_comment_count"], "va_submissions": None, "received": O["agency_comment_count"],
                   "posted": len(ROWS), "posted_as_of": "13 October 2026", "families": None, "largest_family": None,
                   "copies_set_aside": n_att - len(records) - 1, "empty": 0, "excluded": 1,
                   "versions_selected": lead_stats["versions_selected"], "versions_reviewed": lead_stats["versions_reviewed"]},
        "count": len(records), "classified": len(records), "pending": 0, "unclassified": 0,
        "browser_rule": {"kept": len(records), "dropped": len(ROWS) - len(records),
                         "dropped_by_reason": {"no document attached (comment box only)": len(ROWS) - n_att,
                                               "duplicate copy from the same filer": n_att - len(records) - 1,
                                               "attachments do not concern the rule": 1}},
        "records": records}
os.makedirs(os.path.join(OUT, "text"), exist_ok=True)
json.dump(meta, open(os.path.join(OUT, "comments.json"), "w"), ensure_ascii=False)

# ---- data/topics.json: the "By topic" grouping (Julia, 2026-12-23: "yes, build the by topic grouping").
# The 96 arguments of the taxonomy frozen 2026-11-08 (the original browser's argument view), with every claim under
# each and the passage(s) of the response that claim was matched to. A join of files that already exist: the frozen
# taxonomy, the claims above (already gated) and map_r3. Nothing is read or judged again. FAM_SHORT is DRAFT.
FAM_SHORT = {"GEN": "The rule as a whole", "AUTH": "Treasury’s authority", "CONG": "Congress’s eligibility choices",
             "ADOPT": "The adoption credit", "HARM": "Harm to families", "BENEFIT": "“Federal public benefit”",
             "SCOPE": "Who the rule reaches", "ORDER": "The refunded portion", "TIMING": "Timing of status",
             "SELFCERT": "Self-certification", "CHILL": "Chilling effect and trust", "ECON": "Economic analysis",
             "BURDEN": "Compliance burden", "STATE": "State credits"}
if {f["code"] for f in TAX["families"]} != set(FAM_SHORT):
    sys.exit("FAM_SHORT does not match the frozen taxonomy's families")
SIDE = {"oppose": "Oppose", "request": "Request", "support": "Support"}
_by_topic = collections.defaultdict(list)
for did, cid, quote, m in claim_rows:
    _by_topic[arg_of[cid]].append([did, quote, m])
_gapcodes = {g["code"] for g in GAP["gaps"]}
topics = []
for a in TAX["arguments"]:
    cl = _by_topic.get(a["code"], [])
    per = collections.defaultdict(lambda: [0, set()])
    for did, _q, m in cl:
        for code in m:
            per[code][0] += 1; per[code][1].add(did)
    units = sorted(({"code": c, "claims": n, "filings": len(ds)} for c, (n, ds) in per.items()),
                   key=lambda x: (x["code"] in _gapcodes, -x["claims"], rank.get(x["code"], 1e6)))
    topics.append({"code": a["code"], "label": a["label"], "definition": a["definition"], "family": a["family"],
                   "side": SIDE[a["side"]], "filings": len({c[0] for c in cl}), "claims": cl, "units": units,
                   "undescribed": sum(1 for c in cl if all(x in _gapcodes for x in c[2]))})
if sum(len(t["claims"]) for t in topics) != n_claims:
    sys.exit("topics.json would hold %d claims, not %d" % (sum(len(t["claims"]) for t in topics), n_claims))
json.dump({"prototype": "--release" not in sys.argv, "taxonomy": TAX["version"],
           "families": [{"code": f["code"], "title": f["title"], "short": FAM_SHORT[f["code"]]} for f in TAX["families"]],
           "topics": topics}, open(os.path.join(OUT, "topics.json"), "w"), ensure_ascii=False)
print("topics.json: %d topic arguments in %d families, %d claims; %d topics with every claim in a described passage, "
      "%d with none" % (len(topics), len(TAX["families"]), n_claims,
                        sum(1 for t in topics if t["claims"] and not t["undescribed"]),
                        sum(1 for t in topics if t["claims"] and t["undescribed"] == len(t["claims"]))))

search = {}
for d in DOCS:
    did = d["id"]
    full = json.load(open(os.path.join(P, "site", "data", "text", "%d.json" % ORDER.index(did))))
    json.dump({"comment_box": "", "text": full, "is_ocr": bool(CORPUS[did].get("is_ocr")), "truncated": bool(d.get("omitted"))},
              open(os.path.join(OUT, "text", did + ".json"), "w"), ensure_ascii=False)
    search[did] = re.sub(r"\s+", " ", full.lower())
json.dump(search, open(os.path.join(OUT, "search.json"), "w"), ensure_ascii=False)

n_out = sum(1 for a in args if a["in_outline"])
print("records %d (%s) | arguments %d in the outline + %d outside | strongest versions %d (%d reviewed) | responds-to %d" % (
    len(records), dict(collections.Counter(x["kind"] for x in records)), n_out, len(args) - n_out,
    lead_stats["versions_selected"], lead_stats["versions_reviewed"], sum(len(x["va_responds"]) for x in records)))
print("letters with at least one argument code: %d of %d" % (sum(bool(x["arguments"]) for x in records), len(records)))
print("units no letter is coded to:", [a["code"] for a in args if a["in_outline"] and not a["filings"]] or "none")
if uncoded:
    print("claims with no unit and no X code: %d, by frozen argument: %s" % (sum(uncoded.values()), dict(uncoded.most_common(12))))

# ---- which topic each argument sits under in the list's "By topic" grouping (Julia, 2026-12-23: "keep the same 80
# cards and regroup them under the topics"). Rule, no judgement: the topic family that the largest number of the
# argument's claims fell under in the frozen taxonomy; a tie goes to the family that comes first in the taxonomy. An
# argument no indexed filing makes has no claims and goes under NONE.
_fam_of = {a["code"]: a["family"] for a in TAX["arguments"]}
_fam_order = [f["code"] for f in TAX["families"]]
_tally = collections.defaultdict(collections.Counter)
for did, cid, quote, m in claim_rows:
    for code in m:
        _tally[code][_fam_of[arg_of[cid]]] += 1
for a in args:
    c = _tally.get(a["code"])
    if not c:
        a["topic"], a["topic_share"] = "NONE", [0, 0]; continue
    top = min(c, key=lambda f: (-c[f], _fam_order.index(f)))
    a["topic"], a["topic_share"] = top, [c[top], sum(c.values())]
topic_families = [{"code": f["code"], "title": f["title"], "short": FAM_SHORT[f["code"]]} for f in TAX["families"]]
if any(a["topic"] == "NONE" for a in args):
    topic_families.append({"code": "NONE", "title": "Not raised in the indexed filings", "short": "Not raised in indexed filings"})
print("By topic: " + ", ".join("%s %d" % (f["code"], sum(a["topic"] == f["code"] for a in args)) for f in topic_families))
# the list's By topic grouping was removed from the page (Julia, 2026-12-23), so the placement is not published
for a in args:
    a.pop("topic", None); a.pop("topic_share", None)
json.dump({"sections": O["sections"], "nav": nav, "arguments": args},
          open(os.path.join(OUT, "arguments.json"), "w"), ensure_ascii=False)
