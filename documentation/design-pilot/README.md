<a id="local-design-pilot"></a>

# AI-assisted NOFO design

[Start with the operator guide](DESIGN_HANDOFF.md). A technical user asks an
agent to design a Word document locally. An authorized user imports the original
Word file and the resulting settings into NOFO Builder, then checks the editable
draft and final PDF. Local acceptance is optional. Import does not publish a NOFO.

- [Boundary ADR](../adr/2026-10-20-agent-design-pilot-boundary.md) — Accepted direction, alternatives and maintained workflow diagram.
- [Original rules and baseline proposal](AGENT_DESIGN_PILOT.md) — Historical context for design checks and measurements.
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
