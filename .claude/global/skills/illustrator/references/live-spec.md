# Live diagram spec

One JSON file per diagram. `scripts/build_live.py <spec>.json <out>.html` lays it out, routes the lines, runs the
checks and writes the page. Ids start with a letter. Every kind accepts `title`, `steps`, `chapters` and `answer`.

## Shared fields

- `steps`: `[{title, text, edges: [ids], nodes: [ids], source}]`. A step is something that happens, in order.
  It must light at least one link or box. Title it after the box it is about; put the sentence in `text`.
- `chapters`: `[{title, steps: [1, 3, 4]}]`. Named walk-throughs over the same steps; numbers start at 1.
- `answer`: `{conclusion, reasons: [up to four]}`. One sentence first, then the reasons. Shown above the diagram.
- `evidence`: `"measured"` or `"illustrative"`. Required for waterfall; use it anywhere numbers appear.

## flow (default): boxes and arrows, and data pipelines

- `nodes`: `{id, label, sub, type, purpose, source}` plus a place.
  - Automatic place: `col` (0, 1, 2 from the left) and optional `row`. With `lanes: [{id, label}]`, add `lane`.
    With `stages: ["Source", "Sync", ...]` use `stage` in place of `col`; the names become column headings.
  - Hand place: `pos: [x, y]` and optional `size: [w, h]` (default 150 x 54). Use for network diagrams with nested frames.
  - `type`: external, compute, database, storage, management, app. It sets the colour bar and the legend.
- `edges`: `{id, from, to, label, kind}`; `kind` is main, async (dashed) or error (red dashed).
  Lines route themselves. To pin one, give `exit` and `entry` as `[x, y]` fractions of the box, for example
  `[0.5, 1]` for bottom centre. A pinned line gets at most one bend.
- `groups`: `{label, kind, members: [ids]}` sizes the frame from its members, or `{label, kind, box: [x, y, w, h]}`.
  `kind`: cloud, region, vpc, subnet, plain.

## lifecycle: the statuses something moves through

- `mainPath`: the normal path, as state ids in order. It becomes one row.
- `states`: `{id, label, sub, type, purpose, source}`; `type` is active, waiting, decision, success or failure.
  A state nothing leaves is drawn with a double border.
- `transitions`: `{id, from, to, label, kind, note}`. Loops back and skips along the main path arc above it;
  every other state sits below the main-path state it connects to. No coordinates.
- Without `steps`, one step is made per main-path transition.

## tables: database tables and how they relate

- `tables`: `{id, label, tag, row, col, purpose, source, columns}`.
  `columns`: `{name, type, key, references}`; `key` is pk, fk, uk or a list. A foreign key must give
  `references: "table.column"`, and both must be drawn.
- Tables sharing a `tag` get a labelled band when they sit in neighbouring cells.
- Relationships are taken from the foreign keys (many on the key's side, one on the other). To state them yourself:
  `relationships: [{from, to, fromCard, toCard, label}]` with `fromCard` and `toCard` each `one` or `many`.

## waterfall: where the time went

- `unit` (default ms) and `spans`: `{id, name, service, parent, start, end or duration, status, note, source}`.
- A parent is drawn as an outline and its children as solid bars, so time is not counted twice.
- `status: "error"` draws the bar red. `status: "incomplete"` allows a missing end and labels the bar "at least".
- Without `steps`, the five longest leaf spans become the steps.

## What changed

`build_live.py new.json out.html --compare old.json` marks boxes and links as added (+), changed (~) or removed (−),
shows removed ones faded at their old place, and adds a "What changed" chapter. Flow diagrams only.

## Checks

Errors stop the build and leave the previous page untouched. Warnings build.

| Code | Meaning | Usual fix |
|---|---|---|
| `id/duplicate`, `edge/unknown-end`, `step/unknown-id` | An id is repeated or misspelt | Use the suggested id |
| `box/too-close`, `box/off-canvas` | Boxes overlap or leave the picture | Change col/row or pos |
| `edge/through-box` | A line runs through an unrelated box | Move the box, or pin exit and entry |
| `group/outsider-inside` | A box sits inside a frame it is not a member of | Keep members in one block |
| `label/off-canvas`, `label/collision` | A line label has no clear spot | Move boxes apart, then shorten; do not delete a label to fix spacing |
| `edge/crossings`, `edge/shared-run`, `edge/tiny-jog`, `edge/bends` | Untidy routes | Reorder boxes so related ones are neighbours |
| `port/crowded` | Too many lines on one side of a box (needs 32 + 14 px per extra line) | Spread them over other sides or enlarge the box |
| `text/too-small`, `text/small` | Text under 6 px (error) or 7.5 px (warning) at a normal window | Narrower canvas: more rows, fewer columns |
| `words/box-label`, `words/edge-label` | Long labels | About four words on a box, one or two on a line |
| `table/*`, `span/*`, `lifecycle/*`, `evidence/missing` | A kind's own rules | The message names the field |
