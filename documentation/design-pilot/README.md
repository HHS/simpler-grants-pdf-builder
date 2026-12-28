<a id="local-design-pilot"></a>

# AI-assisted NOFO design

[Start with the operator guide](DESIGN_HANDOFF.md). The agent reviews the
Word document locally and exports design settings. If it verifies corrections
in a separate Word copy, use that copy. Otherwise use the supplied document.
An authorized user imports the matching pair into NOFO Builder, finishes
edits, checks links and reviews the final PDF. Local acceptance is optional.

Import creates an editable draft. It does not publish the NOFO or grant
approval to use a particular document or environment.

- [Boundary ADR](../adr/2026-10-20-agent-design-pilot-boundary.md) — Accepted direction, alternatives and maintained workflow diagram.
- [Design regression exercises](AGENT_DESIGN_PILOT.md#regression-exercise-for-the-design-skill) — Current checks and the original baseline proposal.
- [Operation rules](DESIGN_CANDIDATE_OPERATIONS.md) — In-memory presentation operations and their integration boundary.
- [Local host](DESIGN_PILOT_LOCAL_HOST.md) — Word upload, candidate persistence, revision-bound HTML review and optional offline print proofs.
- [Candidate-only interface](DESIGN_CANDIDATE_INTERFACE.md) — Expiring/revocable access to one candidate.
- [Design a NOFO from Word](../../.agents/skills/design-nofo/SKILL.md) — Design from Word, save the Builder design file, and optionally preview the local candidate.
- [Candidate review](DESIGN_CANDIDATE_REVIEW.md) — Findings and human warning acknowledgments.
- [Bounded fidelity evidence](DESIGN_FIDELITY_EVIDENCE.md) — Converted-content observations and direct local-resource checks; not complete source fidelity.
- [Metadata provenance](DESIGN_METADATA_PROVENANCE.md) — Recognized block consumption and saved-field evidence; not independent Word extraction.
- [Design settings handoff](DESIGN_HANDOFF.md) — One Word-based import, with optional design settings; disabled by default.
- [Editor tasks](../EDITOR_TASKS.md#local-design-pilot) — Local review and import instructions.
- [Fixture and baseline evidence](../review-evidence/design-pilot-1146/README.md) — Invented inputs, recorded checks and remaining baseline work.

[All documentation](../README.md)
