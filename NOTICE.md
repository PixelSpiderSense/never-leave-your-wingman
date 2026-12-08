# Third-party notices

Original content in this repository is MIT-licensed (see LICENSE). Some prompts, templates and
rules were written after studying, or adapt wording from, the projects below. Most are MIT
licensed; their copyright notices are reproduced here as that licence requires. The Apache-2.0
projects (marked in the table) were read for ideas that are re-expressed here; no text, code or
assets were copied from them.

| Project | Copyright | Used in |
|---|---|---|
| [Superpowers](https://github.com/obra/superpowers) | (c) 2025 Jesse Vincent | `07-Prompts/agent-pipeline.md`, `07-Prompts/prompt-defense.md`, `12-Templates/prd.md` |
| [ECC](https://github.com/affaan-m/everything-claude-code) | (c) 2026 Affaan Mustafa | `07-Prompts/agent-pipeline.md`, `07-Prompts/prompt-defense.md`, `12-Templates/loop-spec.md`, `.claude/global/skills/python-static-review/SKILL.md` (checklist ideas, re-expressed) |
| [gstack](https://github.com/garrytan/gstack) | (c) 2026 Garry Tan | `07-Prompts/agent-pipeline.md`, `07-Prompts/prompt-defense.md` |
| [ralph](https://github.com/snarktank/ralph) | (c) 2026 snarktank | `07-Prompts/agent-pipeline.md`, `12-Templates/prd.md` |
| [aws-architecture-diagram-skill](https://github.com/vidanov/aws-architecture-diagram-skill) | (c) 2026 Alexey Vidanov | `.claude/global/skills/illustrator/references/aws/` (copied at `d0f8550`; three files carry local icon-name corrections), technical-diagram rules in `.claude/global/skills/illustrator/SKILL.md` (re-expressed) |
| [mattpocock/skills](https://github.com/mattpocock/skills) | (c) 2026 Matt Pocock, MIT | `.claude/global/skills/grilling/` and `.claude/global/skills/tdd/` (adapted) |
| [Deep-Research-skills](https://github.com/Weizhena/Deep-Research-skills) | (c) 2026 Lan Zheng, MIT | `.claude/global/skills/research/`, `research-add-items`, `research-add-fields`, `research-deep`, `research-report`, and `.claude/global/agents/web-search-agent.md` with `web-search-modules/` (adapted, with safety edits) |
| [archify](https://github.com/tt-a1i/archify) | Apache-2.0, read at `a7ed6fd` | Ideas for the live walkthrough in `.claude/global/skills/illustrator/`; nothing copied |
| [claude-code-vba-skills](https://github.com/RenRMT/claude-code-vba-skills) | MIT; its LICENSE reads "Copyright 2026" with no name | Ideas for `.claude/global/skills/vba-review-and-safety/` (commit `cb3e455`; re-expressed) |
| [cloudflare/skills](https://github.com/cloudflare/skills) | Apache-2.0, read at `6dc7604` | Ideas for `.claude/global/skills/workers-review/`; nothing copied |
| [supabase/agent-skills](https://github.com/supabase/agent-skills) | (c) 2026 Supabase, MIT | Ideas for `.claude/global/skills/supabase-rls-audit/` and `.claude/global/skills/python-static-review/SKILL.md` (at `8331f91`; re-expressed) |
| [open-code-review](https://github.com/alibaba/open-code-review) | Apache-2.0, read at `abd6416` | Precision and coverage rules in `.claude/global/skills/python-static-review/`; nothing copied |
| [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | MIT per its README (the repository has no LICENSE file), at `063bee9` | The server-action authorization idea in `.claude/global/skills/supabase-rls-audit/` (re-expressed) |

The coding-behavior principles in `AGENTS.md` and `.claude/global/CLAUDE.md` follow observations by
Andrej Karpathy as summarized in https://github.com/multica-ai/andrej-karpathy-skills (that
repository has no LICENSE file; its README states MIT). The wording here is rewritten.

`.claude/global/skills/illustrator/assets/FourCueInk-Regular.ttf` is an original display font,
(c) 2026 Parshwa Jhabak, covered by this repository's MIT licence.

MIT permission notice (applies to each project above for the portions used here):

Permission is hereby granted, free of charge, to any person obtaining a copy of this software
and associated documentation files (the "Software"), to deal in the Software without
restriction, including without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, subject to the above copyright
notices and this permission notice being included in all copies or substantial portions of the
Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.
