# IRS-2026-1057 comment browser, version 2

A static, single-page browser for the comment letters on the Treasury Department and IRS rule "Application of the
Personal Responsibility and Work Opportunity Reconciliation Act of 1996 to the Refunded Portion of Certain Federal
Refundable Tax Credits" (docket IRS-2026-1057, REG-119882-25, RIN 1545-BS06), read against the final rule
(TD 10064, 91 FR 85190, December 23, 2026).

Version 1, published before the final rule, is at https://dffoundation.github.io/Irs-2026-1057-comments/ and is
unchanged. This version covers the same 72 comment letters (filings that attached a document) and adds:

* **By argument.** The 1,325 quote-checked claims in the 70 letters that address the rule, matched to the 67 passages
  of IRS's response to comments in the final rule. Each argument page sets IRS's description of the argument and its
  answer, quoted from the final rule, beside the filings that make it. Thirteen further codes record arguments that no
  passage of the response describes ("Not addressed in the final rule").
* **Response tags** read from IRS's own words: Rule revised, Called outside the scope, Answered, no change.
* **Strongest versions** of each argument, each with the sentence of IRS's answer that best meets it or a note that
  the answer does not. An argument with an unanswered version is marked "Answered only in part".
* **IRS responds to this comment**: filings matched to the final rule's descriptions of "one commenter" or "a few
  commenters", each confirmed by a reviewer.

## Status

Classifications, argument labels and strongest-version selections are AI-assisted. Every label and excerpt is tied to
a verbatim quotation checked programmatically against the filing's own text. **Human review of the strongest versions
has not yet been completed, the argument vocabulary has not been reviewed, and no accuracy figure is reported.** Use
it as a navigation aid and check a label against the filing and the final rule before relying on it. The page's
methodology section gives the detail.

Individuals' names are never shown.

## Contents

* `index.html`: the page. No server; data loads from `data/`.
* `data/comments.json`, `data/arguments.json`, `data/topics.json`, `data/search.json`, `data/text/`: the built data.
* `scripts/`: the two build scripts, for reference. They run inside the analysis project, which is not in this
  repository, and read no network source.
