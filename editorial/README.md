# Public edition queue

Add one strictly reviewed JSON file under a named site directory. Never put private source, links, personal or company details, credentials, attachments, or unlicensed translations here. Baseline pages in docs/ are not the authoring source for private content.

Record shape: slug, title, date (YYYY-MM-DD), summary, html (standalone static article body). No scripts or embeds. Links in outgoing artifacts are checked against allowlisted public sources. One entry per path; new material must not overwrite a baseline page. The workflow assembles and validates the artifact before public deployment. A private lesson can be delivered even if its public edition is skipped.

The public portal, three series directories, and their articles use the shared Study Web layout after assembly. The KV Cache reference subsite keeps its existing standalone layout.

For new AgentSphere, authorization, or picks articles, optionally include a `review` object in the same record:
`{"q":"…","options":["…","…","…"],"answer":0,"analysis":"…","transfer":"…","reference":"…"}`.
The answer is the zero-based option index. Use one concrete judgment question and one new application without choices; check the answers against the public article. If no reviewed exercise is available, omit the object rather than inventing one. The article still inherits the shared layout. Static backfills are in `study-reviews.json`; D01 retains its original two-item microclass. Publish only already-cleared factual or synthetic content. All answers and feedback run locally in the browser.

The weekly report archive reads `editorial/agent-weekly/weekly-YYYY-MM-DD.json` with the same core record shape and requires the slug date to match `date`. Reports appear newest first on the archive, with previous/next links in date order. Keep the original source reports outside the public queue; only the reviewed public copy belongs here.

The cognitive nightly archive reads `editorial/cognitive-nightly/zpd-YYYY-MM-DD.json`. The dated slug must match the record's date; `zpd-reading-guide.json` is a separate reading guide and does not count as an issue. The old Picks guide URL is retained as a compatibility landing; do not add new nightly issues to Picks.
