# Editorial method

The output is a learning document, not a record of what happened on screen.

## 1. Model the learner

Write down:

- what the learner already knows;
- terminology likely to be unfamiliar;
- what they should be able to explain or perform afterward;
- whether they need principles, procedures, decision rules, or all three.

If a compact knowledge profile exists, use it. Otherwise inspect only topic-relevant notes and infer conservatively.

## 2. Classify the material

### Conceptual

Use for theory, strategy, frameworks, interviews, and lectures.

Organize as:

1. central question;
2. essential definitions;
3. causal model;
4. components and relationships;
5. examples and counterexamples;
6. application;
7. limits and open questions.

### Procedural

Use for software operation, coding, configuration, and demonstrations.

Organize as:

1. target outcome;
2. prerequisites and starting state;
3. mental model;
4. numbered stages;
5. expected result after each stage;
6. verification and failure recovery;
7. final checklist.

### Hybrid

Introduce each principle immediately before the operation it explains. Do not place all theory in a detached opening chapter.

## 3. Build a dependency outline

Inventory source units and create the coverage manifest defined in [scaling-and-coverage.md](scaling-and-coverage.md) before drafting an extended course.

Create a table before drafting:

| Chapter | Learner question | Teaching units | Required prior idea | Source segments | Visual evidence | Completion proof |
|---|---|---|---|---|---|---|

Reject the outline if chapter order merely mirrors timestamps.

## 4. Use an explanatory chapter pattern

Each major chapter should contain the elements that apply:

### Problem

Describe the concrete confusion, risk, or failed state.

### Cause

Explain why the problem occurs. Avoid labels without mechanisms.

### Model

Give the rule, relationship, or mental picture that makes the cause understandable.

### Method

Provide actions, decisions, examples, commands, or calculations.

### Observation

Tell the learner what they should see in the interface, result, or reasoning.

### Verification

Define how to know the stage is complete.

### Failure modes

Show common mistakes, why they fail, and how to recover.

### Transition

Explain why the next chapter is necessary.

Do not force all eight labels into every chapter. Preserve the logic even when prose headings vary.

## 5. Add context the recording assumes

Fill gaps that a viewer might infer from motion, prior knowledge, or earlier episodes:

- define tools and files before first use;
- state starting conditions;
- connect cause to action;
- expand skipped configuration steps;
- explain why an example matters;
- distinguish a demonstration choice from a universal rule;
- add safe verification steps.

Do not invent facts. Mark editorial explanations and current external additions in the source map.

## 6. Use one running case

For multi-stage material, choose one concrete case and carry it through the course. Use side examples only when they teach a different boundary or failure mode, and label them as such.

The running case should:

- be simple enough to remember;
- exercise the main decisions;
- produce observable intermediate states;
- end with a complete outcome.

## 7. Handle claims and evidence

Classify every important statement:

- **Source claim**: directly supported by transcript or screen.
- **Demonstrated result**: visible in the recording.
- **Editorial explanation**: added to make the lesson coherent.
- **Current verification**: checked against an authoritative present-day source.
- **Inference**: plausible but not stated or demonstrated.

Do not convert an opinion into a fact. Use qualifying language for inference.

## 8. Write for clarity

- Use one main idea per section.
- Prefer concrete nouns and verbs.
- Define jargon in plain language.
- Use tables for exact comparisons and mappings.
- Use diagrams only when relationships are easier to see than describe.
- Put code and commands near the step they support.
- Include units, versions, prerequisites, and exclusions when material.
- Avoid motivational filler, production commentary, and repeated summaries.

## 9. Add learning checks

End with:

- a concise mental model;
- a practical execution checklist;
- a glossary for non-obvious terms;
- self-test questions or exercises;
- limitations and update-sensitive points.

For procedural material, self-tests should ask the learner to diagnose or produce something, not merely recall labels.

## 10. Editorial gate

Do not draft until all are true:

- the course topic is stated without referring to the video or document format;
- the learner outcome is observable;
- prerequisite concepts appear before dependent steps;
- each important source segment maps to a chapter or is intentionally excluded;
- for extended courses, every expected source unit is accounted for exactly once in the coverage manifest;
- for extended courses, the planned depth scales with distinct teaching units, and any unusually high compression is justified by real duplication rather than a target article size;
- every planned screenshot has a specific teaching purpose;
- the outline contains verification and failure recovery;
- the running case is consistent;
- time-sensitive additions have an authoritative verification plan.
