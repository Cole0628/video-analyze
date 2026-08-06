# Scaling and source coverage

Scale the guide from instructional complexity, not from a familiar template, an HTML file size, or the length of a previous guide.

## 1. Define source units

A source unit is the smallest recording unit that can disappear independently during editing, such as one video, playlist part, course lesson, meeting agenda block, or clearly separated demonstration.

Inventory every source unit before outlining. Record its duration, learning objective, evidence types, distinct operations or claims, and whether another unit genuinely duplicates it.

## 2. Classify extended courses

Treat the source as an **extended course** when any condition is true:

- total duration is at least 120 minutes;
- it contains at least 12 source units;
- it contains at least 10 distinct learning objectives;
- it teaches several independent workflows, tools, or project cases.

The default output remains a standalone learning guide. An overview, slide deck, executive summary, or quick-reference page may replace it only when the user explicitly asks for that format. Do not silently substitute an overview because the source is long.

## 3. Budget by teaching units

A teaching unit is one concept, decision, procedure, comparison, or case that a learner must understand or perform independently. Merge source units only when they support the same learning objective and add no distinct mechanism, operation, boundary, failure mode, or case evidence.

For every teaching unit, allocate the elements that apply:

- problem or learner question;
- cause or mental model;
- method or decision rule;
- observation or worked example;
- verification;
- failure and recovery;
- source evidence.

Do not set a universal words-per-minute quota. Duration includes pauses, repetition, demos, and promotion. Use duration only as a compression warning.

Run an explicit scale review when an extended course produces roughly the same body size or chapter depth as a one-hour guide. Pass only if the coverage manifest proves that the extra source is redundant or intentionally excluded. A list of topic names, screenshots, or short summaries does not count as teaching those topics.

## 4. Create a coverage manifest

Extended courses require `work/coverage-manifest.json`. Keep `unit_id` distinct from `source`: `unit_id` identifies the lesson, part, agenda block, or demonstration being accounted for; `source` remains the stable recording or platform ID used by hidden anchors.

When several units share one recording source, give every unit a valid, non-overlapping `start`/`end` range so one anchor cannot falsely prove coverage for all of them.

```json
{
  "expected_units": [
    {
      "unit_id": "lesson-01",
      "source": "course-video",
      "start": "00:00:00",
      "end": "00:12:00"
    },
    {
      "unit_id": "lesson-02",
      "source": "course-video",
      "start": "00:12:00",
      "end": "00:24:00"
    },
    {
      "unit_id": "promo",
      "source": "course-promo"
    }
  ],
  "coverage": [
    {
      "unit_id": "lesson-01",
      "status": "included",
      "chapters": ["Story contract"],
      "teaching_units": ["story-contract"]
    },
    {
      "unit_id": "lesson-02",
      "status": "deduplicated",
      "destination_unit": "lesson-01",
      "reason": "Repeats the same learning objective and demonstration."
    },
    {
      "unit_id": "promo",
      "status": "excluded",
      "reason": "Channel promotion with no instructional content."
    }
  ],
  "teaching_units": [
    {
      "teaching_id": "story-contract",
      "chapter": "Story contract",
      "source_units": ["lesson-01"]
    }
  ]
}
```

Use exactly one status per expected source:

| Status | Meaning | Required evidence |
|---|---|---|
| `included` | Distinct instructional material appears in the guide | Existing Markdown chapter, one or more teaching-unit IDs, and a hidden anchor whose source and timestamp overlap this unit |
| `deduplicated` | Another unit teaches the same objective with equal or stronger evidence | An included destination unit plus a concrete duplication reason |
| `excluded` | The unit has no material instructional value for the stated learner outcome | Concrete exclusion reason |

Do not use `deduplicated` for material that introduces a different tool, method, case, parameter boundary, failure, or result. Do not use `excluded` merely to keep the guide short.

Every teaching unit must point to an actual Markdown heading and at least one included source unit. Keep the mapping two-way: included coverage entries name their teaching units, and teaching-unit entries name their included source units.

## 5. Draft extended courses without a compression ceiling

Draft and review one dependency module at a time under `work/module-drafts/`. Each module must be complete enough to teach its allocated units before integration. Then merge the reviewed modules into the one canonical Markdown guide and remove repeated explanations at the seams.

Do not ask one generation pass to compress the entire evidence base into a polished final article. Do not shorten completed modules merely to make the final HTML resemble previous outputs.

## 6. Extended-course gate

Before publication, confirm:

- every expected source unit is accounted for exactly once;
- every `included` source has a direct hidden anchor in canonical Markdown;
- every distinct teaching unit has enough explanation to learn or perform it;
- project cases preserve their distinct decisions, operations, and failure evidence;
- the guide remains a learning document rather than a topic catalog or slide outline;
- consolidation removed true repetition without removing beginner context or operational detail;
- the HTML and PDF remain navigable at the resulting length.

Run `validate_package.py` with both `--require-coverage-manifest` and `--coverage-manifest work/coverage-manifest.json` for extended courses.
