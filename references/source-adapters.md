# Source adapters

Use the least invasive authorized route that provides reliable timestamps, readable visuals, and complete audio.

## Decision order

1. Use a local file supplied by the user.
2. Use a platform transcript or subtitle track plus accessible visuals.
3. Use an authorized platform download.
4. Use an export or screen recording made by the user with permission.
5. If none is possible, stop and request one of the above.

Do not bypass DRM, login controls, paywalls, geographic restrictions, expiring access rules, or technical protection measures.

## Common intake record

Record these fields in `work/source/source-info.json`:

```json
{
  "platform": "bilibili|youtube|feishu|xiaoe|website|local",
  "source_id": "stable platform id or local fingerprint",
  "source_url": "URL when applicable",
  "title": "source title",
  "duration_seconds": 0,
  "language": "zh-CN",
  "acquisition_method": "local|platform-transcript|authorized-download|authorized-recording",
  "media_path": "work/source/video.mp4",
  "transcript_path": "work/transcript/segments.jsonl",
  "access_notes": "non-secret limitations",
  "retrieved_at": "ISO-8601 timestamp"
}
```

Never store cookies, passwords, tokens, or private download URLs in this file.

## Bilibili

- Invoke `bilibili-analyzer` when available and follow its current instructions.
- Confirm the requested page/part before analysis when a BV contains multiple pages.
- Prefer the highest useful authorized video stream and any available subtitle track.
- Treat the analyzer's extracted frames as candidates, not final teaching images.
- If the existing analyzer uses periodic frames plus adjacent similarity removal, add transcript anchors and semantic curation before final selection.
- Preserve BV/AV id, page number, CID when available, duration, and exact source URL.

## YouTube

- Prefer user-visible subtitles or the official transcript when complete.
- If an authorized downloader such as `yt-dlp` is already installed and the media is accessible without bypassing protection, use it for the video, subtitle files, metadata, and chapters.
- Do not use third-party “download sites” that require uploading credentials or session cookies.
- Preserve video id, channel, title, chapters, subtitle language, and source URL.
- Auto-generated captions require terminology cleanup and spot checks against the audio and screen.

## Feishu / Lark meetings and Minutes

- Invoke `lark-minutes` and `lark-vc` when available; follow their authentication, permissions, and domain-boundary instructions.
- For a meeting reference, locate the meeting first, then obtain its `minute_token`.
- Prefer `vc +notes --minute-tokens` for transcript, chapters, summary, and speaker-aware notes.
- Download the media through the authorized Minutes workflow only when screenshots or visual demonstrations are needed.
- If a meeting has a transcript but no recording, produce a text-led guide and state that visual evidence was unavailable.
- Preserve speaker identity only when useful and permitted. Do not expose private participant data in the published course.

## Xiaoe / 小鹅通

- Use only content the user can legitimately access in their account.
- Prefer platform-provided transcript, subtitle, course handout, or an authorized export.
- If normal browser playback is available but direct download is not, ask the user for an authorized local recording/export when visual analysis is necessary.
- Do not reverse engineer protected endpoints, decrypt media, copy session credentials, or evade playback restrictions.
- If only audio or transcript is available, create diagrams, tables, and text explanations; do not invent screenshots.

## Ordinary websites and embedded players

- Inspect the visible page for transcript, captions, downloadable resources, chapters, and accessible media URLs.
- Use browser controls only within the user's existing authorized session.
- Respect robots, access controls, and terms. Do not expose cookies or signed URLs.
- Prefer a user-provided local copy when the page is unstable or access expires.

## Local media

- Verify the path and preserve the original.
- Use `ffprobe` to record duration, resolution, frame rate, audio streams, and subtitle streams.
- Extract embedded subtitles before running ASR.
- Normalize a working copy only when required; never overwrite the original.
- For audio-only sources, skip frame extraction and design explanatory visuals from verified content only when helpful.

## Transcript hierarchy

Prefer:

1. human-edited official transcript;
2. platform captions with timestamps;
3. platform ASR;
4. local ASR.

Normalize to UTF-8 JSONL:

```json
{"start":12.4,"end":18.2,"speaker":"讲师","text":"...","confidence":0.94}
```

Keep the raw transcript and a cleaned transcript separately inside `work/`. The cleaned transcript may fix punctuation and terminology but must retain segment timing.

## Access failure response

State:

- what could not be accessed;
- whether the limitation is permissions, DRM, missing media, or unavailable transcript;
- what can still be produced from the accessible material;
- the exact user-provided artifact that would unblock full analysis.

Do not present an incomplete transcript-only result as a fully verified illustrated course.
