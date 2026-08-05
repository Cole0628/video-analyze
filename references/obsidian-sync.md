# Obsidian sync

Sync one canonical course guide, not a parallel analysis archive.

## Locate the vault safely

1. Use the configured vault path when available.
2. Inspect the vault's `AGENTS.md`, operating rules, and audit requirements.
3. Use targeted searches to find the most relevant topic folder and index.
4. Do not scan generated folders, attachments, or the full vault without need.

Cole's current default vault is:

```text
D:\Codex_Project\Obsidian&Claw\ObsidianVault
```

Treat this as a user-specific default, not a portable assumption. Verify it exists before writing.

## Recommended topic folder

```text
Resources/<domain>/<course-slug>/
├── <course-topic>.md
├── assets/
├── exports/
│   ├── <course-topic>.html
│   └── <course-topic>.pdf
└── data/                 # only if the vault policy permits internal source maps
```

Do not copy:

- raw video or audio;
- full unrequested transcript;
- all candidate frames;
- browser validation screenshots;
- cookies, tokens, signed URLs, or credentials;
- a second analysis/archive edition.

## Canonical note

- Copy the final Markdown without rewriting it into another summary.
- Preserve `video-analyze` source anchors.
- Preserve frontmatter and relative image references.
- Link the HTML and PDF exports near the top or in a clearly named resources section.
- Use stable filenames so later runs update the same note.

## Knowledge fit

- Link the course from an existing topic MOC or index.
- Add aliases and topic tags that match the vault's vocabulary.
- Link existing prerequisite notes when useful.
- Do not automatically split every heading into a separate note.
- Create standalone evergreen cards only after the user requests them or the vault has an explicit policy.

## Knowledge profile

- Read a compact knowledge-profile note when one exists.
- Do not silently rewrite the user's knowledge profile based on one video.
- If the course reveals a likely profile update, record a concise candidate in the task archive or configured review queue.
- Apply profile updates only through the user's approved profile-maintenance workflow.

## Audit and task archive

- Append the vault's required audit event with timestamp, profile, action, decision, outcome, paths, stable task reference, and reason.
- For materially useful work, invoke `codex-obsidian-archive` when available and reuse the same `SourceRef` on later iterations.
- Store only task evidence, not the complete conversation.
- Use `secret_ref` instead of sensitive values.

## Verification

Before completion:

- hash-compare Markdown, HTML, and PDF against their delivery copies;
- confirm every referenced asset exists from the Obsidian note's location;
- confirm index links resolve;
- confirm the note title is the course topic;
- confirm no raw media or transcript was copied;
- confirm the audit event and task archive were updated.
