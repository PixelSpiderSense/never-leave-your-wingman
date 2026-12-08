---
name: illustrator
description: Create original hand-drawn illustrations, structured workflow diagrams, technical architecture diagrams (apps, systems and AWS, as draw.io files), live walkthrough pages, and presentation visuals. Use when the user asks for the Ian or Baoyu inspired hand-drawn PPT style, an illustrated process diagram, a system, app or AWS architecture diagram, or invokes illustrator.
---

# Illustrator

Create clear, original visual stories. Start from the user's message, audience, and output format. For business workflows, use sanitized example data unless the user supplies approved content.

## Visual direction

Use the supplied Starplayer, Stay With Me, Mahaputra, and Hoshiko Satsuki fonts as style references only: playful weight, casual handwritten rhythm, restrained display flourishes, and energetic diagonals. Do not copy their glyph outlines, embed their font files, or depend on them in output. Baoyu and Ian references are moodboards for hand-drawn PPT composition, not templates to reproduce.

Favor warm paper backgrounds, charcoal ink, a small accent palette, uneven drawn lines, clear arrows, and generous whitespace. Preserve legibility and the user's brand where provided. Use `assets/FourCueInk-Regular.ttf` for short display text when the output tool supports it; use a widely available readable font for body text, dense labels, and scripts outside its character coverage. Provide an editable fallback when the font cannot be embedded.

## Structured diagrams

For workflow, architecture, sequence, or lifecycle diagrams, first record the nodes, directed connections, branch conditions, labels, and sources for factual claims in a small JSON specification or table. Use that structure to preserve meaning while applying the hand-drawn visual direction above.

Choose SVG, editable PowerPoint shapes, or self-contained HTML according to the requested deliverable. Check arrow direction, branch meaning, label accuracy, and source grounding separately from visual polish. Keep output within the user's chosen folder and use third-party marks only after checking their terms for the intended use.

## Technical diagrams

Pick the mode by reader. Hand-drawn explains an idea to people who will not build from it. Technical is for people who will build from, review or audit the diagram. Ask if it is unclear.

- **Facts first.** The node and connection table from Structured diagrams is required, with a source on every row (code path, config file, audit output). Show the table and get the user's confirmation before drawing. Anything unconfirmed is labelled "unverified" on the diagram.
- **Output.** A `.drawio` file (mxGraphModel XML), plus a `.md` beside it with the numbered flow, each component's purpose and the sources. No secret values on a diagram.
- **Layout.** Left to right: users and clients on the left, data stores and outside systems on the right. One lane per parallel path. Keep the same gap between neighbours throughout: at least 220 px across and 250 px between lanes. Monitoring and failure paths go below the main flow.
- **Connectors.** Attached to a shape at both ends. At most one bend; if it needs more, move the shape. Never through an unrelated shape, never on top of another connector. Label only when the flow is not obvious, in one or two words. Solid is the main path, dashed is optional or asynchronous, red dashed is an error path.
- **Grouping.** A boundary (network, account, server, app) is a container: `container=1;dropTarget=1;`, children name it as `parent`, and their coordinates are relative to it. A connector between two containers has `parent="1"`.
- **XML.** No comments. Unique ids. Escape `&`, `<`, `>` and quotes. Cells `0` and `1` exist. Every edge has `<mxGeometry relative="1" as="geometry" />`.
- **Check.** Trace every connector against the rules above. If draw.io is installed, export a PNG and look at it; if not, say the rendering was not checked.

### AWS
- Use draw.io's built-in `mxgraph.aws4` shapes. Take every icon name from `references/aws/`, loading only the category file needed. Never guess a name: a wrong one renders as a blank square.
- Renamed services keep their old icon names; the reference files list them.
- A service with no listed icon gets the generic AWS cloud icon with its name as the label.
- Service icons are 78 px with a white outline. Group boxes have no fill.
- Nest groups in this order: AWS Cloud, account, VPC, public or private subnet.
- Known to render blank or unreliably despite being listed: `vpc_peering`, `peering_connection` (use `peering`), `dynamodb_table`, `dynamodb_stream` (use `dynamodb`), `general_saml_token`, `endpoint`, `kinesis_data_streams`, `msk` (use `managed_streaming_for_kafka`), `iam_identity_center` (use `single_sign_on`). [from the source skill, not tested here]

### Apps and other software
- Plain rounded boxes labelled with name and technology, such as "API (NestJS)".
- One question per diagram: the system and what it talks to; the parts inside it (apps, APIs, databases, queues); or one flow in order. Do not mix these levels.

## Live walkthrough

For a reader who wants to understand how something runs, make a live page: one self-contained HTML file with moving traces, a step-by-step walk-through, chapters, click-to-explore, a legend that filters, four styles, light and dark. Offer it beside a draw.io diagram; make it when asked.

- **Pick the kind by the reader's question.** `references/diagram-templates.md` maps questions to kinds: flow (what runs where, what talks to what, how data moves), lifecycle (what states it can be in), tables (how it is stored), waterfall (where the time went), and `--compare` (what changed).
- **Facts first.** Same rule as Technical diagrams: a source on every box and step. A source proves only what is visible at that place. Anything not confirmed says "unverified". Numbers carry `evidence`: measured or illustrative; never present an estimate as measured.
- **Write the spec, not coordinates.** Fields are in `references/live-spec.md`. Give boxes a `col` and `row` (or `stage`, or `lane`); the builder sizes, routes and labels. Hand-place with `pos` only for network diagrams with nested frames.
- **Words.** About four words on a box, one or two on a line. A step is something that happens, titled after the box it is about. Open with `answer`: one sentence, then at most four reasons.
- **Build.** `python scripts/build_live.py <spec>.json <out>.html`. Errors stop the build and keep the previous page. Keep the spec beside the page.
- **Repair.** Fix in this order: ids, overlaps, lines through boxes, crossings, labels. Move a label or the boxes before shortening it; never delete a label to fix spacing. After two tries at the same warning, stop and report it.
- **Check.** Open the page (a headless Chrome screenshot is enough) with one step selected. Report separately what the builder checked, what you looked at, and what was not checked.
- **Report.** Link first, then one line. Say what changes how it should be read: parts left out, illustrative values, unverified facts, warnings left in.
- No secrets on the page. It makes no network calls.

Ideas borrowed on 16-11-2026 from tt-a1i/archify (Apache-2.0) at a7ed6fd after a full read. Written from scratch; no archify code, text or assets copied.

## Workflow

1. Identify the story, required facts, and target canvas or slide size. Choose raster illustration, SVG, editable PowerPoint elements, or self-contained HTML to suit the requested deliverable.
2. Make one representative sample and show it before producing a larger series. Incorporate the user's feedback into the remaining visuals.
3. Build visuals with a consistent hierarchy: title, focal illustration, flow, labels, and evidence or caveats where needed. Keep operational facts grounded in the supplied source.
4. Render and inspect the actual output at presentation size. Check text coverage, clipping, contrast, arrow direction, and factual labels. Deliver the editable source when one was requested.

The bundled font covers printable Basic Latin, en and em dashes, and the rupee symbol. Treat it as an original display asset, not as evidence that the four reference fonts are licensed for business use.

Technical-diagram rules adapted on 14-11-2026 from vidanov/aws-architecture-diagram-skill (MIT) at d0f8550, re-expressed. Files under `references/aws/` are copied from that repository; three carry
local icon-name corrections (`aws-icons-analytics-ml.md`, `aws-icons-networking.md`,
`aws-icons-security.md`).
