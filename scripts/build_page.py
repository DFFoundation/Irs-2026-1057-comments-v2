#!/usr/bin/env python3
"""
build_page.py — IRS-2026-1057 V2's page, from the kit's clean argument-browser template.

    python3 browser_arg/build_arg_data.py      # first: the data this reads its counts from
    python3 browser_arg/build_page.py          # writes page_values.json and index.html, then runs check_clean.py

Kit rule (CLAUDE.md "Publishing"; browser_arg/README.md): the page starts from docket-analysis-kit/browser_arg/index.html,
every placeholder is filled from this docket's own record with the kit's fill_template.py, and any change after that is
a counted replacement in a project script, never a hand edit. This is that script. Steps:

  1. page_values.json: every placeholder's value for this docket. Counts are read from browser_arg/data, never typed.
  2. the kit's fill_template.py, unmodified, fills the template.
  3. REPS: counted replacements, each one a kit sentence that is FALSE for this docket, replaced by this docket's fact.
     Where V1's published page already states the fact, V1's wording is used. A replacement that does not match
     exactly the stated number of times stops the build, so a change to the kit template fails loudly.
  4. the kit's check_clean.py must print `clean`.

Why the kit's sentences are false here: the template was made from EOIR-2026-0001, whose index is "every organization,
plus the individuals the final rule answers", attributed by a whole-docket reviewer pass, with an eval. This docket's
index is the comment LETTERS (every filing that attached a document, organizations and individuals alike), it has no
completed eval, and its arguments were extracted as claims before the final rule existed and then matched to it.
"""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(HERE)
KIT = os.path.expanduser("~/Claude/docket-analysis-kit/browser_arg")
C = json.load(open(os.path.join(HERE, "data", "comments.json")))
G = json.load(open(os.path.join(HERE, "data", "arguments.json")))
recs = C["records"]
n_org = sum(r["kind"] == "Organization" for r in recs)
n_ind = sum(r["kind"] == "Individual" for r in recs)
assert n_org + n_ind == len(recs), "a record is neither Organization nor Individual"
n_out = sum(1 for a in G["arguments"] if a["in_outline"])
n_gap = len(G["arguments"]) - n_out
n_argued = sum(1 for r in recs if r["arguments"])
n_claim_letters = 70          # argunits_2026-11-06/scope.json; checked below
assert len(json.load(open(os.path.join(P, "argunits_2026-11-06", "scope.json")))["ids"]) == n_claim_letters
T = C["totals"]
fmt = lambda n: "{:,}".format(n)
STRONGEST = T["versions_selected"] > 0
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
word = lambda n: WORDS[n] if n < len(WORDS) else str(n)

V = {
 "TITLE": "PRWORA and Refundable Tax Credits Rule",
 "DOCKET": "IRS-2026-1057", "RIN": "1545-BS06",
 "AGENCY": "IRS", "AGENCY_SELF": "the Treasury Department and the IRS",
 "PROPOSAL_URL": "https://www.federalregister.gov/documents/2026/08/20/2026-16985",
 "PROPOSAL_CITE": "91 FR 53812, 20 August 2026 (REG-119882-25)",
 "PROPOSAL_LABEL": "Proposed rule", "PROPOSAL_KIND": "proposed rule",
 "FINAL_URL": "https://www.federalregister.gov/d/2026-26208", "FINAL_CITE": "91 FR 85190", "FINAL_DATE": "23 December 2026",
 "FR_VOL": "91",
 "RULE_PHRASE": "proposed rule treating the refunded portion of four tax credits as a federal public benefit under PRWORA",
 "RESPONSE_TOPICS": "whether the refunded portion of the credits is a federal public benefit, the definition of &ldquo;qualified alien&rdquo;, the &ldquo;refunded portion&rdquo;, the timing of the status determination, joint returns, the self-certification, miscellaneous comments and the Special Analyses",
 "N_ORG": str(n_org), "N_IND": str(n_ind), "RECEIVED": fmt(T["received"]), "POSTED": fmt(T["posted"]),
 "COPIES_SET_ASIDE": str(T["copies_set_aside"]), "EMPTY": str(T["empty"]),
 "ORG_TYPES": "a nonprofit organization, state or local government, academic institution, legislator, professional or trade association or health system",
 "VOCAB_DATE": "23 December 2026",
 "ACCURACY_SENTENCE": "No accuracy figure is reported: the classifications have not been checked against an independent reading.",
 "EVAL_N": "0",
 "EXHIBITS_SENTENCE": "A comment from the Center on Budget and Policy Priorities (IRS-2026-1057-13365) attached seventeen appendices of statutes, reports, and research. The comment letter is indexed in full; the appendices are not.",
 "OCR_ENGINE": "EasyOCR",
 "N_ARG_CODES": str(n_out + n_gap), "N_OUTLINE_CODES": str(n_out), "N_GAP_CODES": word(n_gap),
 "PASS_HISTORY_SENTENCE": "The arguments were identified separately. Each of the %d letters on this rule was read in full a second time, and every argument it makes was recorded as a claim: a short statement of the point with a verbatim quotation from the letter (1,325 claims). After the final rule was published, each claim was matched to the passage of IRS&rsquo;s response that describes it, or to none; the letters were not read again." % n_claim_letters,
 "OUTLINE_SECTIONS": "<code>A</code> treating the refunded portion of the credits as a federal public benefit, <code>B</code> the definition of &ldquo;qualified alien&rdquo;, <code>C</code> the &ldquo;refunded portion&rdquo;, <code>D</code> the timing of the status determination, <code>E</code> joint returns, <code>F</code> the self-certification and <code>G</code> miscellaneous comments, with <code>SA</code> for the comments it answers in the Special Analyses",
 "SPLIT_HEADINGS_SENTENCE": "IRS answers comments paragraph by paragraph, so each heading is divided into the comments answered under it (<code>A.5.f</code> is the sixth comment answered under heading A.5); the short label on each is drafted in this analysis from IRS&rsquo;s description of the comment.",
 "GAP_ORIGIN_SENTENCE": "They come from the arguments identified in the comment letters before the final rule was published, and are the arguments on that list that no passage of IRS&rsquo;s response describes.",
 "PROCEDURAL_POSITION_SENTENCE": "A filing whose only request is more time or a hearing is Neutral or technical; no letter on this docket is of that kind.",
 "SPECIFICITY": "tied to the rule's provisions, the Internal Revenue Code or PRWORA, or specific taxpayers, credits or filing situations",
}
json.dump(V, open(os.path.join(HERE, "page_values.json"), "w"), indent=1, ensure_ascii=False)
tmp = os.path.join(HERE, "index.filled.html")
r = subprocess.run([sys.executable, os.path.join(KIT, "fill_template.py"), os.path.join(HERE, "page_values.json"), tmp], capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip())
if r.returncode: sys.exit(1)
s = open(tmp, encoding="utf-8").read(); os.remove(tmp)

fill = lambda t: re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: V[m.group(1)], t)
log = []
def rep(old, new, n=1, why=""):
    """Replace a kit sentence (written here in template form, placeholders and all) that is false for this docket."""
    global s
    pat = r"\s+".join(re.escape(w) for w in fill(old).split())
    k = len(re.findall(pat, s))
    if k != n:
        sys.exit("REPLACEMENT FAILED (%d matches, expected %d): %s" % (k, n, old[:90]))
    s = re.sub(pat, lambda m: fill(new), s)
    log.append((why, old[:70]))

# ---- header: this index is the comment letters, not "organizations plus answered individuals"
rep('data-t="Select comment letters" data-d="All comment letters filed on behalf of an organization ({{N_ORG}}) and select comment letters filed by individuals ({{N_IND}}). Individual comments are included only when the final rule describes and answers that specific comment ({{N_IND}}).">select comment letters</button>',
    'data-t="Comment letter" data-d="A document attached to a comment on regulations.gov, by an organization ({{N_ORG}}) or an individual ({{N_IND}}). Only attached documents are indexed and searchable; the text typed into regulations.gov&rsquo;s comment box is not.">comment letters</button>',
    why="scope: letters, organizations and individuals alike (V1's definition)")
rep('data-d="One record per distinct comment. When many people sent the same template letter and changed only their name or contact details, the browser shows one copy and notes how many people sent it. A copy that adds or changes any wording is kept as its own record.">unique</button> comments</span>',
    'data-d="One record per distinct filing. Where the same filer submitted the same letter more than once, one copy is kept and the rest set aside. A template letter filed by different organizations is not a duplicate.">unique</button> comment letters</span>',
    why="no template consolidation among the letters (V1's definition)")
ORG_OLD = "Every comment filed on behalf of an organization is included: {{ORG_TYPES}}. An attorney who signs with the name of a firm or organization is counted as that organization. Judged from the text of the filing, not from what the filer typed in the organization box, and includes uploaded letters and comments typed into the regulations.gov comment box."
ORG_NEW = "Every comment letter filed on behalf of an organization is included: {{ORG_TYPES}}. A filing on organizational letterhead, signed in a staff capacity, or written on behalf of an institution is attributed to an organization. Submissions by elected officials, such as members of Congress, state legislators and state treasurers, are likewise treated as organizational."
rep(ORG_OLD, ORG_NEW, n=2, why="comment-box comments are not indexed; V1's attribution rule")
IND_OLD = "Comments from private individuals are shown only where the final rule describes and answers that specific comment. Every other comment from an individual is outside this index."
IND_NEW = "Every comment letter filed by an individual is included. A person describing their own occupation or expertise is treated as an individual. Comments typed into the regulations.gov comment box, with no document attached, are outside this index."
rep(IND_OLD, IND_NEW, n=2, why="individuals' letters are indexed")

# ---- status and accuracy: no eval was completed; the vocabulary is a draft
rep("The argument vocabulary was fixed on {{VOCAB_DATE}}. Accuracy was estimated on a probability sample of the indexed filings, each read a second time under blind conditions, with every disagreement adjudicated by a human reviewer and the classification scored as written. {{ACCURACY_SENTENCE}} The error lies chiefly in recall, so a count of filings raising an argument is a lower bound. The sample is small ({{EVAL_N}} records) and the cells on which the two readings agreed were not audited.",
    "The argument vocabulary was drafted on {{VOCAB_DATE}}, the day the final rule was published, and has not yet been reviewed. {{ACCURACY_SENTENCE}} Errors of both omission and commission should be presumed to remain.",
    why="no eval (CLAUDE.md, Measuring accuracy); vocabulary not ratified")

# ---- scope and selection
rep("""<p>First, every posted submission was attributed to an organization or to an individual, reading the comment
field in full and the opening and closing passages of each attachment, in which letterhead and signature reside.
<span class="num" data-t="copies_set_aside">{{COPIES_SET_ASIDE}}</span> verbatim members of a template campaign took the attribution
of the campaign&rsquo;s exemplar, and <span class="num" data-t="empty">{{EMPTY}}</span> submission with no text was withheld.
An attorney who signs with the name of a firm or organization is attributed to that organization; a letter
subscribed by the students and faculty of a law-school course is attributed to an organization.</p>
<p>Second, a record is retained if it was filed on behalf of an organization, if its filer could not be
determined, or if the final rule describes and answers that specific comment. Comments from private individuals
are otherwise not included, so a substantively reasoned comment from an individual may be absent.</p>""",
    """<p>This index covers the %d comment letters: filings that attached a document, from organizations and
individuals alike. Of the %d such filings, {{COPIES_SET_ASIDE}} duplicate copies from the same filer were set aside and 1 whose
attachments do not concern the rule was excluded. Two letters that address other rulemakings are included and carry
no argument. Only attached documents are indexed and searchable; text typed into the regulations.gov comment box
is not, so a substantively reasoned comment typed into that box is absent.</p>
<p>%d of the %d letters carry at least one argument. The arguments were identified in the %d letters that address
this rule; one of them, from the Illinois Department of Revenue, describes the rule&rsquo;s effect on state credits and
makes no argument.</p>""" % (len(recs), len(recs) + T["copies_set_aside"] + 1, n_argued, len(recs), n_claim_letters),
    why="scope: attached letters; no whole-docket attribution pass (V1's scope paragraph)")
rep("index covers a defined subset of that record, selected by the following criteria.</p>",
    "index covers a defined subset of that record.</p>", why="follows the scope replacement")

# ---- extraction and deduplication
rep("Text was extracted with PyMuPDF for PDF files; scanned documents and images were processed by optical character recognition ({{OCR_ENGINE}}), and OCR-derived text is flagged as such.",
    "Text extraction was performed using PyMuPDF for PDF files and python-docx for Word documents; pages without a text layer were transcribed by optical character recognition ({{OCR_ENGINE}}).",
    why="python-docx was used; V1's sentence")
rep("A cluster member was consolidated into its exemplar only where it added no sentence, stance term or self-identifying statement and retained most of the template text; members meeting any of those conditions were retained as separate records.",
    "Among the comment letters, a copy was set aside only where the same filer submitted the same letter more than once (for successive drafts, the last filed is kept); a template letter submitted by different filers is not treated as a duplicate, and each filer is counted separately.",
    why="how duplicates were handled among the letters (V1's glossary)")

# ---- classification
rep("""Each retained record was read in full by a large language model (Anthropic Claude) against a fixed brief and a
      closed, controlled vocabulary: position on the rule (four values), filing type, commenter type and sub-type,
organization name, provisions addressed, legal claims, requests made, evidence offered, commenter attributes,
geographic scope, state, and {{N_ARG_CODES}} argument codes. Of those codes, {{N_OUTLINE_CODES}} are keyed to the headings of
{{AGENCY}}&rsquo;s response to comments in the final rule, and {{N_GAP_CODES}} record arguments to which that response assigns
no heading. {{PASS_HISTORY_SENTENCE}}""",
    """Each letter was read in full by a large language model (Anthropic Claude) against a fixed brief and a
closed, controlled vocabulary: position on the rule, filing type, commenter type and sub-type, organization name,
provisions addressed, requests made, evidence offered, commenter attributes, geographic scope and state.
{{PASS_HISTORY_SENTENCE}} Of the {{N_ARG_CODES}} argument codes, {{N_OUTLINE_CODES}} are passages of
{{AGENCY}}&rsquo;s response to comments in the final rule, and {{N_GAP_CODES}} record arguments that the response does not describe.
A letter carries a code when at least one of its claims was matched to it, and the quotation shown is that claim&rsquo;s.""",
    why="no legal-claims field; arguments came from claims matched to the final rule, not a closed-vocabulary read")

# ---- arguments: the response tags; the responds-to matches are not confirmed yet
rep("beside the filings coded to it.</p>",
    "beside the filings coded to it. Each answer carries a tag read from IRS&rsquo;s own words: <i>Rule revised</i> where the answer says the final regulations revise the rule, <i>Called outside the scope</i> where it says the comment is beyond or outside the scope of the regulations, and <i>Answered, no change</i> otherwise. The tag records how IRS framed its answer, not whether the answer meets the argument. An argument that no passage of the response describes has no answer to tag and is marked <i>Not addressed in the final rule</i>. Where the response answers an argument but does not address one or more of the strongest versions selected for it, the argument is also marked <i>Answered only in part</i>, and each such version is marked on the argument&rsquo;s page. Each argument&rsquo;s page also lists the topic arguments from an earlier sorting of the same claims, made on 8 November 2026 before the final rule was published, and each of those shows the passages of the response its claims were matched to.</p>",
    why="this docket's response tags (data: va_title / response_type)")
if not any(r["va_responds"] for r in recs):
    rep("descriptions of a large number of commenters were not matched.</p>",
        "descriptions of a large number of commenters were not matched. For this docket the matches have been proposed and await that confirmation, so no filing yet carries the tag.</p>",
        why="no match is confirmed yet (Julia confirms each)")
if not STRONGEST:
    rep("Selections are model-generated and have not yet been reviewed by a person.</p>",
        "For this docket the strongest versions have not yet been selected.</p>", why="strongest versions not run yet")
else:
    _man = json.load(open(os.path.join(P, "argfinal_2026-12-23", "strongest", "manifest.json")))["arguments"]
    _rankable = sum(1 for c, sd in _man.items() if any(v["judged"] for v in sd.values()))
    _done = sum(1 for x in G["arguments"] if x.get("leads_run"))
    if _done < _rankable:
        rep("Selections are model-generated and have not yet been reviewed by a person.</p>",
            "Selections are model-generated and have not yet been reviewed by a person. On this docket they have so far been made for %d of the %d arguments that at least two filings on one side raise; the others say that no selection has been made yet.</p>" % (_done, _rankable),
            why="strongest versions selected for part of the vocabulary so far")

# ---- an argument page with no strongest version: say why. The template has one sentence for every such case
# ("not been selected ... yet"), which is wrong once the judges have run, and wrong for the X list code.
rep('"Strongest versions have not been selected for this argument yet. Every filing that raises it is listed below.")',
    '(a.list_only?"This code lists separate points that no passage of the response describes. It is not one argument, so no strongest version is selected. Every filing is listed below.":'
    'a.leads_run?"No filing&rsquo;s version of this argument met the bar for selection. Every filing that raises it is listed below.":'
    'a.leads_judged?"Strongest versions have not been selected for this argument yet. Every filing that raises it is listed below.":'
    '"Fewer than two filings on one side raise this argument, so there are no versions to compare. Every filing that raises it is listed below."))',
    why="why an argument page shows no strongest version: a list code, judged with none meeting the bar, not yet judged, or too few filings on a side")

# ---- make the arguments the response does not describe findable (Julia, 2026-12-23: "why can't I see on the browser
# anywhere the arguments that had no answer"). In the template they sit after the last section under a chip named
# "Other", with no tag and no pointer to them from the top of the list.
rep('chip(c,c==="GAP"?"Other":c)', 'chip(c,c==="GAP"?"Not addressed":c)', why="the chip for arguments the response does not describe said only 'Other'")
rep('"</div></div>"+filterNote();', '"</div></div>"+filterNote()+gapNotice();', why="a line at the top of the argument list pointing to the arguments the response does not describe")
rep('function filterNote(){',
    'function gapNotice(){\n'
    '  const n=ORDER.filter(a=>a.section==="GAP").length;\n'
    '  return (!n||secPick==="GAP")?"":\'<p class="ixnote"><b>\'+n+" argument"+(n===1?"":"s")+"</b> made in the comment letters "+(n===1?"is":"are")+\n'
    '    \' described by no passage of {{AGENCY}}&rsquo;s response to comments. In outline order they come after the last section. <button type="button" class="secchip" data-sec="GAP" aria-pressed="false">Show only these</button></p>\';\n'
    '}\n'
    'function filterNote(){', why="(the function for that line)")

# ---- a left navigation for the argument list (Julia, 2026-12-23: "add some kind of navigation to the left side of the
# arguments view, but without cluttering it too much"). The template shows the list full width with letter chips
# (A B C ...) as its only way around 80 cards. Here the column the comment view uses for filters holds a short list of
# the rule's sections with counts; picking one filters the list, and the picked section opens its sub-headings. On a
# narrow screen the navigation is hidden and the template's chips remain. Labels: arguments.json `nav` (DRAFT).
rep('<nav class="rail" id="rail" aria-label="Filters"></nav>',
    '<nav class="rail" id="rail" aria-label="Filters"></nav>\n  <nav class="rail argnav" id="argnav" aria-label="Sections of the response" hidden></nav>',
    why="left navigation in the argument view: the element")
rep('.cols.norail>.rail{display:none}',
    '.cols.norail>.rail{display:none}\n'
    '.cols.navrail{grid-template-columns:15rem minmax(0,1fr)}\n'
    '.argnav{padding-top:1rem}\n'
    '.argnav .nvh{font:600 .72rem/1.4 var(--ui);letter-spacing:.07em;text-transform:uppercase;color:var(--muted);margin:0 0 .45rem .6rem}\n'
    '.argnav .nv{display:grid;grid-template-columns:1.5rem minmax(0,1fr) auto;gap:0 .4rem;align-items:baseline;width:100%;text-align:left;border:0;'
    'border-left:2px solid transparent;background:none;padding:.38rem .5rem .38rem .55rem;cursor:pointer;font:500 .82rem/1.35 var(--ui);color:var(--ink-2)}\n'
    '.argnav .nv:hover{background:var(--rail-bg);color:var(--ink)}\n'
    '.argnav .nv[aria-pressed="true"]{border-left-color:var(--verdigris);background:var(--rail-bg);color:var(--ink);font-weight:600}\n'
    '.argnav .nc{font-weight:700;font-size:.74rem;color:var(--muted)}\n'
    '.argnav .nn{font-size:.74rem;color:var(--muted);font-variant-numeric:tabular-nums}\n'
    '.argnav .nv.kid{grid-template-columns:2.4rem minmax(0,1fr) auto;padding-left:1.5rem;font-size:.78rem}\n'
    '.argnav .nv.all{grid-template-columns:minmax(0,1fr) auto}\n'
    '.argnav .nv.gap{margin-top:.55rem;padding-top:.65rem;border-top:1px solid var(--rail-line)}\n'
    '.argnav .nv.gap .nc{color:#b3261e}\n'
    '@media (max-width:900px){.cols.navrail{grid-template-columns:1fr}.cols.navrail>.argnav{display:none}}\n'
    '@media (min-width:901px){.cols.navrail .secchips{display:none}}',
    why="left navigation in the argument view: its styles")
rep('const rail=view==="comments"; el("cols").classList.toggle("norail",!rail); el("rail").hidden=!rail; el("chips").hidden=!rail;',
    'const rail=view==="comments", nav=view==="arguments"&&NAV.length>0;\n'
    '  el("cols").classList.toggle("norail",!rail&&!nav); el("cols").classList.toggle("navrail",nav);\n'
    '  el("rail").hidden=!rail; el("argnav").hidden=!nav; el("chips").hidden=!rail;\n'
    '  if(nav) paintArgNav();',
    why="left navigation in the argument view: shown with the argument list, hidden elsewhere")
rep('const list=ORDER.filter(a=>argMatches(a,q)&&(secPick==="all"||secOf(a)===secPick));',
    'const list=ORDER.filter(a=>argMatches(a,q)&&(secPick==="all"||secOf(a)===secPick||"h:"+a.heading_id===secPick||(secPick==="UNANS"&&unans(a)[0]>0)));',
    why="left navigation: a sub-heading can be picked as well as a section")
rep('let secPick="all";',
    'let NAV=[];              // arguments.json `nav`: the sections and sub-headings of the left navigation\n'
    'function paintArgNav(){\n'
    '  const n=k=>ORDER.filter(a=>k==="all"||secOf(a)===k||"h:"+a.heading_id===k||(k==="UNANS"&&unans(a)[0]>0)).length;\n'
    '  const par=secPick.startsWith("h:")?((NAV.find(s=>s.kids.some(k=>"h:"+k.id===secPick))||{}).key||""):secPick;\n'
    '  const row=(k,code,lab,cls)=>\'<button type="button" class="nv\'+cls+\'" data-sec="\'+esc(k)+\'" aria-pressed="\'+(secPick===k)+\'">\'+\n'
    '    (code?\'<span class="nc">\'+esc(code)+"</span>":"")+\'<span class="nl">\'+esc(lab)+\'</span><span class="nn">\'+n(k)+"</span></button>";\n'
    '  el("argnav").innerHTML=\'<div class="nvh">Sections</div>\'+row("all","","All arguments"," all")+\n'
    '    NAV.map(s=>row(s.key,s.code,s.label,s.key==="GAP"?" gap":"")+\n'
    '      (par===s.key?s.kids.map(k=>row("h:"+k.id,k.id,k.label," kid")).join(""):"")).join("")+\n'
    '    (n("UNANS")?row("UNANS","X","Answered only in part"," una"+(NAV.some(s=>s.key==="GAP")?"":" gap")):"");\n'
    '}\n'
    'document.addEventListener("click",e=>{\n'
    '  const b=e.target.closest("#argnav [data-sec]"); if(!b) return;\n'
    '  secPick=b.dataset.sec; render();\n'
    '  const y=el("cols").getBoundingClientRect().top, t=parseFloat(getComputedStyle(el("argnav")).top)||0;\n'
    '  if(y<t) window.scrollBy(0,y-t);\n'
    '});\n'
    'let secPick="all";',
    why="left navigation in the argument view: the list and its click handler")
rep('ARGS=g.arguments||[]; ARGS.forEach((a,i)=>{ARG[a.code]=a; a._i=i;});',
    'ARGS=g.arguments||[]; ARGS.forEach((a,i)=>{ARG[a.code]=a; a._i=i;}); NAV=g.nav||[];',
    why="left navigation: read its labels from arguments.json")

# ---- an answered argument whose answer leaves a selected version unanswered (Julia, 2026-12-23: "add this but phrase
# it better - answer does not meet strongest version"). The template says so only inside each version's card on the
# argument's own page. Here the argument also carries a counted tag in the list and a sentence on its page, and the
# left navigation has a row for these arguments. Counted from the versions the page shows, so a dropped version is not
# counted. Arguments the response does not describe at all are not tagged twice.
rep('function argCard(a,t,vaCodes){',
    '/* [versions the response does not answer, versions shown]; [0,0] for an argument the response does not describe */\n'
    'function unans(a){\n'
    '  if(a.section==="GAP"||a.response_type==="none") return [0,0];\n'
    '  const v=Object.values(a.leads||{}).flat();\n'
    '  return [v.filter(l=>!l.va_answers).length,v.length];\n'
    '}\n'
    'function unansText(a){return unans(a)[0]?"Answered only in part":"";}\n'
    'function argCard(a,t,vaCodes){',
    why="strongest versions the answer leaves unanswered: the count")
rep("""if(a.va_title) tags.push('<span class="tg rt-'+esc(a.response_type||"")+'">'+esc(a.va_title)+"</span>");""",
    """if(a.va_title) tags.push('<span class="tg rt-'+esc(a.response_type||"")+'">'+esc(a.va_title)+"</span>");\n"""
    """  if(unans(a)[0]) tags.push('<span class="tg rt-none">'+esc(unansText(a))+"</span>");""",
    why="strongest versions the answer leaves unanswered: the tag on the argument's card")
rep("""(a.va_title?'<p class="rtype rt-'+esc(a.response_type||"")+'">'+esc(a.va_title)+"</p>":"")+""",
    """(a.va_title?'<p class="rtype rt-'+esc(a.response_type||"")+'">'+esc(a.va_title)+"</p>":"")+\n"""
    """    (unans(a)[0]?'<p class="rtnote rt-none">'+esc(unansText(a))+'<span>: IRS&rsquo;s answer does not address '+unans(a)[0]+" of the "+unans(a)[1]+" versions of this argument shown below.</span></p>":"")+""",
    why="strongest versions the answer leaves unanswered: the sentence on the argument's page")
rep('.argnav .nv.gap .nc{color:#b3261e}',
    '.argnav .nv.gap .nc{color:#b3261e}\n.argnav .nv.una .nl{color:var(--ink-2)}\n.argnav .nv.una .nc{color:#b3261e}\n'
    '.vapanel p.rtnote{margin:.1rem 0 .8rem;font:700 .84rem/1.45 var(--ui);color:#b3261e}\n.vapanel p.rtnote span{font-weight:400;color:var(--ink-2)}\n'
    '@media (prefers-color-scheme: dark){.vapanel p.rtnote{color:#ff8a80}}',
    why="strongest versions the answer leaves unanswered: styles")

# ---- topic arguments (Julia, 2026-12-23: "yes, build the by topic grouping"; then "get rid of the by topic tab all
# together": the list's By topic button and grouping are REMOVED; what remains is the collapsed list on each argument's
# page and the topic arguments' own pages). The original browser sorted
# the same 1,325 claims into 96 arguments by topic (taxonomy frozen 2026-11-08), before the final rule existed. Here
# that grouping is a third way to list the arguments: data/topics.json (build_arg_data.py) carries each topic
# argument, its claims and the passage(s) of the response each claim was matched to. A topic argument has its own page
# (#topic/CODE); a passage's page lists the topic arguments under it. Nothing in the template does this.
rep('const qs={comments:"",arguments:"",argument:""};',
    'const qs={comments:"",arguments:"",argument:"",topic:""};\n'
    'let TOPICS=[], TOPIC={}, TFAM={};   // data/topics.json: the topic arguments of the earlier sorting\n'
    'const isGapCode=c=>!!ARG[c]&&ARG[c].section==="GAP";',
    why="By topic: state")
rep('arguments:"Filter arguments by label or code…",argument:"Search these filings and their quotations…"};',
    'arguments:"Filter arguments by label or code…",argument:"Search these filings and their quotations…",\n'
    '  topic:"Search these filings and their quotations…"};',
    why="By topic: the search box on a topic's page")
rep('if(h.startsWith("argument/")) return {view:"argument",code:h.slice(9)};',
    'if(h.startsWith("argument/")) return {view:"argument",code:h.slice(9)};\n'
    '  if(h.startsWith("topic/")) return {view:"topic",code:h.slice(6)};',
    why="By topic: a topic's page has its own address")
rep('else renderArgPage();',
    'else if(view==="topic") renderTopicPage();\n  else renderArgPage();',
    why="By topic: draw a topic's page")
rep('function renderArgIndex(){',
    r'''const plural=(n,w)=>fmt(n)+" "+w+(n===1?"":"s");
function unitRow(code,n,m){
  const a=ARG[code]; if(!a) return "";
  return '<a class="trow" href="#argument/'+encodeURIComponent(code)+'"><span class="tc">'+esc(code)+'</span><span class="tl">'+esc(shortLabel(a))+
    (a.va_title&&!isGapCode(code)?' <span class="tg rt-'+esc(a.response_type||"")+'">'+esc(a.va_title)+"</span>":"")+
    '</span><span class="tn">'+plural(n,"claim")+" · "+plural(m,"filing")+"</span></a>";
}
function topicsUnder(a){
  const rows=TOPICS.map(t=>[t,t.units.find(u=>u.code===a.code)]).filter(x=>x[1]).sort((x,y)=>y[1].claims-x[1].claims);
  if(!rows.length) return "";
  return '<details class="tund"><summary><span class="tw" aria-hidden="true">&#9656;</span><span>'+plural(rows.length,"topic argument")+
    " commenters made "+(isGapCode(a.code)?"here":"under this passage")+"</span></summary>"+
    rows.map(x=>'<a class="trow" href="#topic/'+encodeURIComponent(x[0].code)+'"><span class="tc">'+esc(x[0].code)+
      '</span><span class="tl">'+esc(x[0].label)+'</span><span class="tn">'+plural(x[1].claims,"claim")+" · "+plural(x[1].filings,"filing")+"</span></a>").join("")+
    "</details>";
}
function renderTopicPage(){
  const t=TOPIC[argCode], back='<a class="back" href="#arguments">&larr; All arguments</a>';
  if(!t){
    el("count").innerHTML="";
    el("results").innerHTML=back+'<div class="empty" style="margin-top:1rem">There is no topic argument with the code &ldquo;'+esc(argCode)+"&rdquo;.</div>";
    return;
  }
  const toks=qtoks(qs.topic), F=TFAM[t.family]||{}, byDoc=new Map();
  t.claims.forEach(c=>{ if(!BYID[c[0]]) return; if(!byDoc.has(c[0])) byDoc.set(c[0],[]); byDoc.get(c[0]).push(c); });
  const docs=[...byDoc.keys()].filter(id=>!toks.length||toks.every(k=>(nameOf(BYID[id])+" "+byDoc.get(id).map(c=>c[1]).join(" ")).toLowerCase().includes(k)));
  el("count").innerHTML='<span class="num">'+fmt(docs.length)+"</span> <span>of "+fmt(byDoc.size)+" filings</span>";
  const inn=t.units.filter(u=>!isGapCode(u.code)), out=t.units.filter(u=>isGapCode(u.code));
  let html=back+'<div class="ahead"><span class="cap">Topic › '+esc(F.title||t.family)+"</span>"+
    '<h2><span class="hc">'+esc(t.code)+"</span>"+esc(t.label)+"</h2>"+
    '<p class="tdef">'+esc(t.definition)+"</p>"+
    '<div class="asum"><span><b>'+fmt(byDoc.size)+"</b> indexed filing"+(byDoc.size===1?" makes":"s make")+" this argument, in <b>"+
      fmt(t.claims.length)+"</b> claim"+(t.claims.length===1?"":"s")+"</span><span>"+
      (t.side==="Support"?"Supports the rule":t.side==="Request"?"A request to IRS":"Opposes the rule")+"</span></div></div>"+
    '<section class="tunits"><h3 class="colh">Where IRS&rsquo;s response takes this up</h3>'+
      (inn.length?inn.map(u=>unitRow(u.code,u.claims,u.filings)).join(""):
        '<p class="ixnote">No passage of IRS&rsquo;s response describes any claim made under this topic argument.</p>')+
      (out.length?'<h4 class="colsub tsub">Not addressed in the final rule</h4>'+out.map(u=>unitRow(u.code,u.claims,u.filings)).join(""):"")+
    '</section><h3 class="colh">The filings and their claims</h3>';
  html+=docs.length?docs.slice(0,shown).map(id=>{const r=BYID[id];
    return '<article class="card tcard"><div class="chead"><h3><button type="button" class="orgbtn" data-open="'+esc(id)+'">'+
      markAll(nameOf(r),toks)+"</button></h3>"+badge(r)+"</div>"+
      byDoc.get(id).map(c=>'<blockquote class="q">&ldquo;'+markAll(c[1],toks)+'&rdquo;</blockquote><div class="tqto"><span>Matched to</span>'+
        c[2].map(code=>'<a href="#argument/'+encodeURIComponent(code)+'"'+(isGapCode(code)?' class="gap"':"")+' title="'+esc(ARG[code]?shortLabel(ARG[code]):"")+'">'+
          esc(code)+"</a>").join("")+"</div>").join("")+"</article>";}).join(""):
    '<div class="empty">No filing under this topic argument matches the search.</div>';
  if(docs.length>shown) html+='<button type="button" class="more2" id="topmore">Show '+Math.min(PAGE,docs.length-shown)+" more of "+fmt(docs.length-shown)+" remaining</button>";
  el("results").innerHTML=html;
  const mb=el("topmore"); if(mb) mb.onclick=()=>{shown+=PAGE;render();};
}
function renderArgIndex(){''',
    why="By topic: the head of the regrouped list, a topic argument's page, and the topic arguments listed on an argument's page")
rep('const open=!hasLeads||!!qs.argument||ALLOPEN.has(a.code);',
    'const open=!hasLeads||!!qs.argument||ALLOPEN.has(a.code);\n  html+=topicsUnder(a);',
    why="By topic: a passage's page lists the topic arguments under it")
rep('const hl=view==="argument"&&argCode&&r.argument_quotes?',
    'const hl=view==="topic"&&TOPIC[argCode]?TOPIC[argCode].claims.filter(c=>c[0]===id).map(c=>c[1]):view==="argument"&&argCode&&r.argument_quotes?',
    why="By topic: a filing opened from a topic's page highlights that topic's claims")
rep('}else{\n    const {st}=argStats();',
    '}else if(view==="topic"&&TOPIC[argCode]){\n'
    '    const t=TOPIC[argCode], toks=qtoks(qs.topic);\n'
    '    head=["Document ID","URL","Commenter","Position","Claim (quotation)","Matched to"];\n'
    '    rows=t.claims.filter(c=>BYID[c[0]]&&(!toks.length||toks.every(k=>(nameOf(BYID[c[0]])+" "+c[1]).toLowerCase().includes(k))))\n'
    '      .map(c=>{const r=BYID[c[0]]; return [r.id,r.url,nameOf(r),r.position||"",c[1],c[2]];});\n'
    '    name="topic_"+argCode;\n'
    '  }else{\n    const {st}=argStats();',
    why="By topic: CSV export of the topic list and of a topic's claims")
rep('const [c,g]=await Promise.all([fetch("data/comments.json",{cache:"no-cache"}).then(r=>r.json()),fetch("data/arguments.json",{cache:"no-cache"}).then(r=>r.json())]);',
    'const [c,g,tp]=await Promise.all([fetch("data/comments.json",{cache:"no-cache"}).then(r=>r.json()),fetch("data/arguments.json",{cache:"no-cache"}).then(r=>r.json()),\n'
    '      fetch("data/topics.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).catch(()=>null)]);\n'
    '    if(tp){TOPICS=tp.topics||[]; TOPICS.forEach(t=>TOPIC[t.code]=t); (tp.families||[]).forEach(f=>TFAM[f.code]=f);}',
    why="By topic: load data/topics.json")
rep('.argnav .nv.gap .nc{color:#b3261e}',
    '.argnav .nv.gap .nc{color:#b3261e}\n'
    '.tdef{margin:.45rem 0 0;max-width:46rem;color:var(--ink-2);font-size:.95rem;line-height:1.55}\n'
    '.tunits{margin:1.5rem 0 1.8rem}\n.tsub{margin:1rem 0 .5rem}\n'
    '.trow{display:grid;grid-template-columns:4.6rem minmax(0,1fr) auto;gap:.15rem .8rem;align-items:baseline;padding:.6rem .85rem;'
    'border:1px solid var(--rule);margin-top:-1px;background:var(--panel);text-decoration:none;color:inherit}\n'
    '.trow:hover{background:var(--rail-bg)}\n'
    '.trow .tc{font:700 .76rem/1.5 var(--ui);color:var(--muted);overflow-wrap:anywhere}\n'
    '.trow .tl{font:500 .9rem/1.45 var(--ui);color:var(--ink)}\n.trow .tl .tg{margin-left:.35rem;border:1px solid currentColor;display:inline-block;white-space:nowrap}\n'
    '.trow .tn{font:500 .76rem/1.5 var(--ui);color:var(--muted);white-space:nowrap}\n'
    '@media (max-width:600px){.trow{grid-template-columns:1fr}.trow .tn{white-space:normal}}\n'
    '.tcard{margin-top:.7rem;overflow-wrap:anywhere}\n'
    '.tqto{display:flex;flex-wrap:wrap;align-items:center;gap:.3rem;margin:.3rem 0 .2rem .85rem;font:500 .74rem/1.4 var(--ui);color:var(--muted)}\n'
    '.tqto a{border:1px solid var(--rail-line);border-radius:99px;padding:.1rem .5rem;text-decoration:none;color:var(--ink-2);font-weight:600}\n'
    '.tqto a:hover{background:var(--rail-bg)}\n.tqto a.gap{color:#b3261e;border-color:currentColor}\n'
    '.tund{margin-top:1.4rem;border-top:1px solid var(--rule);padding-top:.6rem}\n'
    '.tund summary{cursor:pointer;list-style:none;display:flex;gap:.45rem;align-items:center;font:600 .92rem/1.4 var(--ui);color:var(--ink);margin-bottom:.6rem}\n'
    '.tund summary::-webkit-details-marker{display:none}\n.tund[open] summary .tw{transform:rotate(90deg)}\n.tund .tw{display:inline-block;color:var(--muted)}',
    why="By topic: styles")

# ---- the line "IRS's response does not answer this version" (Julia, 2026-12-23: make it "stand out more"). In the
# template it is a bold line in the same grey block as an answered version. Here the block is red-edged and tinted and
# the line is red, the same red as "Not addressed in the final rule" and "Answered only in part".
rep('.lva.none p:first-of-type{font-weight:600}',
    '.lva.none{border-left-color:#b3261e;background:color-mix(in srgb,#b3261e 7%,transparent);padding:.5rem .75rem;border-radius:0 3px 3px 0}\n'
    '.lva.none p:first-of-type{font-weight:700;font-size:.92rem;color:#b3261e}\n'
    '.lva.none .cap{color:#b3261e}\n'
    '@media (prefers-color-scheme: dark){.lva.none{border-left-color:#ff8a80;background:color-mix(in srgb,#ff8a80 12%,transparent)}'
    '.lva.none p:first-of-type,.lva.none .cap{color:#ff8a80}}',
    why="the unanswered-version line stands out")

# ---- human review of the strongest versions (Julia, 2026-12-23: "im not gong to review the strongest versions now,
# just note in the methodology that human review has not yet been completed"). The template's sentence says the
# selections are unreviewed; here the methodology says so in terms, and says what else rests on them.
rep("Selections are model-generated and have not yet been reviewed by a person.",
    "<b>Human review of the strongest versions has not yet been completed.</b> The selections, their ranking and the assessment of how far IRS&rsquo;s answer meets each version are model-generated and have not been reviewed by a person; the <i>Answered only in part</i> mark rests on those assessments. They should be checked against the filings and the final rule before they are relied on.",
    why="methodology: human review of the strongest versions is not complete")

# ---- default order of the comment list (Julia, 2026-12-23: "the individual commenter shouldn't be on the top, use the
# same default sort order as v1"). V1 (irs-2026-1057-comments/index.html, pin()): filings in document-id order, with
# organizations leading as one block while no filter or search is active; any filter or search restores plain id order.
# The template keeps the data's order (id order here), which puts an individual's filing, -0006, first.
rep('.map((r,i)=>[r,i]).sort((a,b)=>(isPend(a[0])-isPend(b[0]))||(isExt(a[0])-isExt(b[0]))||(isD25(b[0])-isD25(a[0]))||(a[1]-b[1])).map(x=>x[0]);',
    '.map((r,i)=>[r,i]).sort((a,b)=>(isPend(a[0])-isPend(b[0]))||(isExt(a[0])-isExt(b[0]))||(isD25(b[0])-isD25(a[0]))||\n'
    '      (orgLead?isOrg(b[0])-isOrg(a[0]):0)||(a[1]-b[1])).map(x=>x[0]);',
    why="comment list: organizations lead by default, as in V1")
rep('/* silent: classification-pending filings last, then D25 partners first, otherwise unchanged */',
    '/* silent: classification-pending filings last, then D25 partners first, otherwise unchanged */\n'
    '  /* as in V1: with no filter and no search, organizations lead as one block; each block keeps document-id order */\n'
    '  const isOrg=r=>r.kind==="Organization", orgLead=!qs.comments&&!anySel();',
    why="comment list: when the organization block leads")

# ---- arguments outside the outline: here a unit is a passage, not a heading; and X codes are scored without Engagement
rep("<code>X</code> codes are arguments to which the response assigns no heading.",
    "<code>X</code> codes are arguments that no passage of the response describes.", why="units are passages of the response, not headings")
rep("{{AGENCY}}&rsquo;s response outline has no heading for this argument. That describes the structure of {{AGENCY}}&rsquo;s response;",
    "No passage of {{AGENCY}}&rsquo;s response to comments describes this argument. That describes the structure of {{AGENCY}}&rsquo;s response;",
    why="as above, on the argument page")
rep("where {{AGENCY}} gives no answer, engagement is scored against the proposed rule&rsquo;s reasoning as the filing states it.",
    "for an argument the response does not describe there is no passage to engage, so engagement is not scored: the total is out of 6 and a version needs at least 5.",
    why="the kit's methodology contradicts its own RUNBOOK and on-page definition (0-6, bar 5); this docket follows those (reported to Julia)")

# ---- the gap panel: the template still carries EOIR's "section III.A"
rep("{{AGENCY}} summarizes supporting comments only in general terms (section III.A).",
    "The final rule does not describe the comments that supported the proposal.",
    why="an EOIR-2026-0001 fact left in the kit template (reported to Julia)")

# ---- glossary
rep("<dt>Unique</dt><dd>One record per distinct comment; duplicate template copies are shown once.</dd>",
    "<dt>Unique</dt><dd>One record per distinct letter. Where the same filer submitted the same letter more than once, a single copy is retained (for successive drafts, the last filed) and the remainder withheld.</dd>",
    why="V1's glossary")
rep("""<dt>Template campaign</dt><dd>A group of near-identical comments, the same letter sent by many people,
       found by comparing their text.</dd>""",
    "<dt>Comment letter</dt><dd>A submission that included an uploaded document, rather than only text entered in the regulations.gov comment box, whether filed by an organization or by an individual.</dd>",
    why="no template campaign among the letters; V1's glossary entry instead")
rep("Every number counts docket records, not people. A template letter is counted once, however many people sent it.",
    "Every number counts comment letters, not people. A template letter submitted by different filers is counted once for each filer.",
    why="template letters from different filers are each counted")

# ---- release convention (RUNBOOK Phase 11): a sticky PROTOTYPE banner until release.
# `--release` leaves the banner and the CSV line out (Julia, 2026-12-23: "publish this in github as Irs-2026-1057-comments-v2").
RELEASE = "--release" in sys.argv
if not RELEASE: rep("<body>", """<body>
<div id="protobanner" style="position:sticky;top:0;z-index:1000;background:#b3261e;color:#fff;font:600 .82rem/1.3 system-ui,sans-serif;text-align:center;padding:.4rem .8rem;letter-spacing:.02em">PROTOTYPE &mdash; not for publication. Built unattended on 23 December 2026; the argument labels, the matching of comments to the final rule and every selection below await review.</div>""",
    why="release convention: PROTOTYPE banner until release")

if not RELEASE: rep('const pre=[["AI-assisted classifications; human-level audit not yet complete. Counts are filings, not people."],',
    'const pre=[["PROTOTYPE - not for publication. The argument labels and the matching of comments to the final rule await review."],["AI-assisted classifications; human-level audit not yet complete. Counts are filings, not people."],',
    why="release convention: prototype line at the top of the CSV export")

left = sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", s)))
if left: sys.exit("placeholders left: %s" % left)
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(s)
print("wrote browser_arg/index.html | %d counted replacements:" % len(log))
for why, old in log: print("   - %s" % why)
r = subprocess.run([sys.executable, os.path.join(KIT, "check_clean.py"), os.path.join(HERE, "index.html"),
                    "--docket", "IRS-2026-1057", "--allow", "IRS"], capture_output=True, text=True)
print("check_clean.py:", (r.stdout.strip() or r.stderr.strip())[-3000:])
