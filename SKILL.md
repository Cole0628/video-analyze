---
name: video-analyze
description: "Use when the user asks to analyze, study, explain, structure, archive, or convert a knowledge-heavy video, multi-part course, tutorial, lecture, webinar, screen recording, or meeting into a teachable standalone learning document."
---

# Video_Analyze

Produce one reader-facing edition: a course-like learning guide. Keep transcripts, frame candidates, source maps, and download artifacts internal unless the user explicitly requests them.

## Non-negotiable output rules

1. Teach the subject; do not narrate the video timeline.
2. Title the document after the course topic only. Never use reader-state or production phrases such as “不看视频也能懂”, “视频纪要”, “独立学习版”, or “AI 总结” in the published title.
3. Explain enough context for the intended reader to understand every chapter without relying on unstated moments from the recording.
4. Use screenshots only when they explain a concept, state, comparison, or operation. Match every screenshot to its surrounding text.
5. Store ordinary timestamps in hidden Markdown source anchors. Do not expose them in HTML or PDF unless a location is itself essential to the lesson.
6. Deliver only the canonical Markdown, HTML, PDF, and their referenced image assets. Do not create a second “analysis archive” edition.
7. Sync the same canonical learning content to Obsidian when the user has authorized knowledge-base updates. Do not copy raw video into the vault.
8. Scale depth from distinct teaching units. Never force a multi-hour or multi-part course into the familiar size of a one-hour guide.

## Read the relevant resources

- Always read [references/editorial-method.md](references/editorial-method.md), [references/scaling-and-coverage.md](references/scaling-and-coverage.md), and [references/output-contract.md](references/output-contract.md).
- Read [references/source-adapters.md](references/source-adapters.md) before acquiring or transcribing media.
- Read [references/obsidian-sync.md](references/obsidian-sync.md) when Obsidian sync is requested or configured.

## Workflow

### 1. Establish scope and reader level

- Identify the source, course topic, language, desired depth, and any requested focus.
- Inventory source units and classify the material as a standard guide or extended course using [references/scaling-and-coverage.md](references/scaling-and-coverage.md).
- Treat a slide deck, overview, or executive summary as a different deliverable. Do not substitute one for the standalone guide unless the user requested it.
- Reuse the user's known preferences and knowledge base. If a compact knowledge-profile note exists, read it first. Otherwise use targeted searches for notes relevant to this topic; do not scan an entire vault.
- Make a reasonable first-pass assumption when the source and desired output are already clear. Ask only when a missing choice would materially change the course.
- Create a work area with separate `work/` and `deliverables/` folders. Preserve user originals.

Recommended layout:

```text
<case>/
├── work/
│   ├── source/
│   ├── transcript/
│   ├── frames/
│   ├── source-map.json
│   ├── coverage-manifest.json
│   ├── module-drafts/
│   └── editorial-outline.md
└── deliverables/
    ├── <course-title>.md
    ├── <course-title>.html
    ├── <course-title>.pdf
    └── assets/
```

### 2. Acquire the best authorized source

- Prefer, in order: user-provided local media; platform transcript/subtitles plus accessible media; authorized platform download; user-authorized screen recording or export.
- Route Bilibili, YouTube, Feishu/Lark, Xiaoe, websites, and local files according to [references/source-adapters.md](references/source-adapters.md).
- Never bypass DRM, authentication, a paywall, geographic restriction, access control, or a platform's technical protection.
- If the source cannot be accessed, stop acquisition and give the user the smallest legal handoff needed: local file, exported transcript, authorized recording, or accessible link.

### 3. Build a timestamped evidence base

- Prefer an official/platform transcript when it is complete and timestamped.
- Otherwise transcribe locally or through an authorized platform workflow. Preserve segment-level `start`, `end`, `speaker` when available, and `text`.
- Clean obvious ASR errors without erasing terminology, speaker distinctions, uncertainty, or timestamps.
- Cross-check important spoken claims against slides, UI, code, diagrams, and demonstrations.
- Separate:
  - source claims;
  - editor explanations or inferences;
  - time-sensitive facts verified from current authoritative sources.
- For extended courses, create the complete source-unit inventory and coverage manifest before drafting. Account for every unit as included, deduplicated, or excluded with the required evidence.
- Browse official sources when current product behavior, pricing, law, software interfaces, or other unstable facts matter. Mark additions that were not present in the recording.

### 4. Generate and curate screenshot candidates

- Use a hybrid candidate strategy:
  - scene-change frames;
  - periodic safety frames;
  - transcript-semantic anchors;
  - manual anchors for important demonstrations.
- Run [scripts/extract_candidates.py](scripts/extract_candidates.py) when FFmpeg is available.
- Use adjacent-frame similarity only as a first-pass deduplication signal. Do not assume visual difference equals instructional value.
- Review candidates in contact sheets. Select the smallest set that covers all important concepts and operations.
- Prefer screenshots that show a result, contrast, state change, diagram, exact setting, or error. Reject cursor-only changes, repeated talking heads, blurred transitions, and unrelated decorative frames.
- Record the selected frame's exact timestamp and evidence type in the source map.

### 5. Design the lesson before writing

- Classify the material as conceptual, procedural, or hybrid.
- State the learner's final capability in one sentence.
- Build the chapter order from conceptual dependency, not recording order.
- Allocate every distinct teaching unit to a chapter. Do not merge units merely because they share a tool name or production stage.
- Use one running case when it reduces cognitive load.
- Define unfamiliar terms before using them.
- For every major chapter, answer:
  1. What problem is being solved?
  2. Why does the problem occur?
  3. What model or principle explains it?
  4. What should the learner do?
  5. What should the learner observe?
  6. How can the learner verify completion?
  7. What commonly goes wrong?
  8. Why does the next chapter follow?

Do not begin prose until the outline passes the editorial gate in [references/editorial-method.md](references/editorial-method.md).

### 6. Write the canonical Markdown

- Treat Markdown as the source of truth for HTML, PDF, and Obsidian.
- Add source anchors immediately before the claim, step, code block, or figure they support:

```markdown
<!-- video-analyze: {"source":"lesson-01","start":"00:12:34.500","end":"00:13:08.200","evidence":"transcript+screen","frames":["assets/07-settings.jpg"]} -->
```

- Keep anchors machine-readable JSON on one line.
- Do not show ordinary timestamps in the prose or image captions.
- Label uncertainty and distinguish source content from explanatory additions.
- Paraphrase copyrighted narration. Quote only short passages when the exact wording is necessary.
- Follow the chapter and figure specifications in [references/output-contract.md](references/output-contract.md).
- For extended courses, draft and review complete dependency modules under `work/module-drafts/`, then integrate them into the canonical Markdown. Do not compress the entire course in one final-generation pass.
- Run the scale review before HTML generation. If the body remains similar in size and depth to a much shorter guide, require evidence from the coverage manifest that the extra source was truly redundant.

### 7. Create the HTML

- Generate HTML from the canonical Markdown; do not maintain a second editorial text.
- Strip `video-analyze` source comments from the published HTML.
- Use a subject-specific visual language. If a suitable frontend-design skill is available, invoke it and follow its instructions.
- Provide semantic headings, readable line lengths, responsive tables/code/images, print styles, and meaningful figure captions.
- Keep the course topic as the HTML `<title>` and first `<h1>`.
- Validate in a real browser at desktop and phone widths:
  - every image loads;
  - no horizontal overflow;
  - navigation and expandable content work;
  - the console has no errors or warnings;
  - source-anchor comments are absent.

### 8. Create and inspect the PDF

- Generate the PDF from the validated HTML print layout.
- Apply print rules that keep headings with following content, avoid clipped code and tables, and preserve readable screenshots.
- Invoke the PDF skill when available.
- Render every final page to PNG and visually inspect every page. Use [scripts/render_pdf_review.py](scripts/render_pdf_review.py) to create page images and contact sheets.
- Do not deliver a PDF with clipping, overlap, broken glyphs, blank pages, orphan labels, or unreadable screenshots.

### 9. Sync to Obsidian

- Follow [references/obsidian-sync.md](references/obsidian-sync.md).
- Copy the canonical Markdown, selected assets, HTML, and PDF into one topic folder.
- Update the relevant index or MOC so the guide is discoverable.
- Preserve relative image paths and useful frontmatter.
- Do not automatically create a transcript note, provenance note, parallel archive edition, or many small knowledge cards.
- Record source anchors in the Markdown so a later AI can answer “这个知识在视频哪里？”
- Append the vault's required audit event and use the configured task-archive workflow for material work.

### 10. Run final gates and hand off

Run [scripts/validate_package.py](scripts/validate_package.py) with source-anchor enforcement. For extended courses, also pass `--require-coverage-manifest --coverage-manifest work/coverage-manifest.json`. Confirm:

- course title is topic-only and consistent across Markdown, HTML, and PDF;
- the guide is explanatory rather than chronological;
- all important concepts have enough context and verification;
- every expected source unit is accounted for, and every included unit has a direct Markdown source anchor;
- extended-course depth reflects its distinct teaching units rather than a fixed article-size ceiling;
- screenshot coverage is complete without redundancy;
- all local assets exist;
- hidden source anchors parse as JSON and do not leak into HTML;
- HTML passes desktop/mobile browser checks;
- every PDF page passed visual review;
- Obsidian copies match the delivered files;
- temporary services are stopped;
- user originals were not deleted.

If any gate cannot pass, report the precise limitation instead of claiming completion.

## Default deliverables

```text
deliverables/
├── <course-topic>.md
├── <course-topic>.html
├── <course-topic>.pdf
└── assets/
```

Internal `work/` files are not reader deliverables. Retain or remove downloaded copies only under an explicit retention policy; never auto-delete user-provided originals.
