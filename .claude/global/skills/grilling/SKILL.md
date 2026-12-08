---
name: grilling
description: Interview the user relentlessly about a plan or design. Use when the user wants to stress-test a plan before building, or uses any 'grill' trigger phrases.
---

Interview me relentlessly about every aspect of this plan until we reach a shared understanding. Walk down each branch of the design tree, resolving dependencies between decisions one-by-one. For each question, provide your recommended answer.

Ask the questions one at a time, waiting for feedback on each question before continuing. Asking multiple questions at once is bewildering.

If a question can be answered by exploring the codebase, explore the codebase instead.

Before going deep, confirm the list of top-level parts of the plan, so the best-described part doesn't take all the questions.

Each round, aim at whichever of the goal, the constraints or the success criteria is least clear. If three rounds bring no new clarity, reframe the problem instead of asking more of the same. Stop when all three are clear enough to write a `Done when:` check, and end with a plan for the user to approve, not with building.
