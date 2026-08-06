# Output contract

Create one canonical learning package. The Markdown controls the HTML, PDF, and Obsidian copy.

## File set

```text
deliverables/
├── <course-topic>.md
├── <course-topic>.html
├── <course-topic>.pdf
└── assets/
    ├── 01-<meaningful-name>.jpg
    └── ...
```

Keep transcripts, source maps, candidate frames, contact sheets, browser screenshots, and validation renders under `work/` or `validation/`.

For extended courses, also keep `coverage-manifest.json` and reviewed module drafts under `work/`. They are internal controls, not reader deliverables.

## Markdown frontmatter

Use:

```yaml
---
title: Course topic only
aliases:
  - Useful alternate course name
type: course-guide
status: ready
source_platform: youtube
source_url: https://...
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags:
  - topic
---
```

Do not put “独立学习版”, “视频纪要”, “视频总结”, “AI 生成”, or reading-condition claims in `title`.

## Recommended document anatomy

Adapt section names to the subject:

```markdown
# {Course topic}

> {What this course teaches and what the learner will be able to do}

## Learning outcome
## Prerequisites and starting point
## Core mental model
## Chapter 1 ...
## Chapter 2 ...
## Complete workflow or application
## Common failures and recovery
## Checklist
## Glossary
## Self-test
## Limits and update-sensitive facts
## Sources and further study
```

Avoid a generic anatomy when the subject has a more natural structure.

For extended courses, use parts and chapter navigation as needed. Preserve one canonical learning guide, but let its depth grow with the number of distinct teaching units. Do not replace it with a deck, topic catalog, or executive summary unless the user requested that format.

## Hidden source anchors

Place one-line JSON comments directly before supported content:

```markdown
<!-- video-analyze: {"source":"p1","start":"00:08:14.200","end":"00:09:02.000","evidence":"transcript","frames":[]} -->
```

Allowed `evidence` values:

- `transcript`
- `screen`
- `transcript+screen`
- `editorial`
- `current-verification`
- `inference`

Required fields:

- `source`
- `start`
- `end`
- `evidence`
- `frames`

Use empty timestamps only for `editorial` or `current-verification`. Add `url` and `checked_at` for current external verification when useful.

The HTML generator must remove all `video-analyze` comments. The PDF inherits the cleaned HTML.

## Screenshot contract

Each selected image must:

- add instructional information;
- be sharp enough to read;
- show the state described nearby;
- use a meaningful filename;
- have accurate alt text;
- include a caption explaining what to notice, not merely what is visible;
- retain its exact source timestamp in the preceding hidden anchor.

Do not print frame numbers or timestamps in normal captions.

Use side-by-side comparison only when scale and crop make both images readable.

## Code and commands

- Transcribe source code faithfully when the recording is the evidence.
- Mark omissions with comments or ellipses.
- Do not silently “repair” source code and present it as original.
- Put corrected or expanded code in an explicitly editorial block.
- Preserve filenames, versions, and expected output.

## HTML contract

Require:

- course topic in `<title>` and first `<h1>`;
- responsive layout at desktop and phone widths;
- semantic headings and navigable table of contents for long guides;
- usable part and chapter navigation for extended courses;
- subject-specific visual language;
- readable type, code, tables, and captions;
- relative asset paths;
- no external runtime dependency unless necessary;
- print CSS;
- no hidden source-anchor comments;
- no broken images, console errors, or horizontal overflow.

The page may identify itself as a course or guide, but must not lead with how it was produced or whether the reader watched the source.

## PDF contract

Require:

- A4 or another user-requested page size;
- readable body text and screenshots;
- no clipped tables or code;
- no orphan labels;
- headings kept with at least part of their following content;
- stable colors and backgrounds in print;
- all pages rendered and visually reviewed after the final change.

## Obsidian contract

The Obsidian copy must:

- remain the same canonical Markdown;
- preserve source anchors;
- use working relative asset paths;
- link to HTML and PDF exports;
- appear in a discoverable topic index;
- avoid raw video, cookies, transcripts, or candidate-frame clutter.

## Completion report

Report only useful facts:

- final course title;
- links to HTML, PDF, Markdown, and Obsidian note;
- screenshot count;
- source-unit coverage counts for extended courses: included, deduplicated, and excluded;
- PDF page count;
- validation outcome;
- any material limitation.

Do not call internal artifacts “deliverables”.
