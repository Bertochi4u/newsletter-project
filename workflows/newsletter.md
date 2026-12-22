# Newsletter: "Daha's Vault"

## Objective
Given a topic, research it, write a sourced newsletter, build infographics, render email-safe HTML in the brand style, and leave a **Gmail draft** for the user to review. Never send automatically.

## Required inputs
- **Topic** (required)
- Optional: audience, tone, length (default ~600-900 words, 2-3 infographics), angle, recipients for the draft (default: the user's own address)

## Tools
| Step | Tool |
|---|---|
| Logo PNG (only if logo.svg changed) | `tools/render_logo.py` |
| Charts | `tools/build_infographics.py` |
| Upload images | `tools/upload_images.py <issue-slug>` |
| Render HTML + plain text | `tools/render_newsletter.py` |
| QA screenshots | `tools/preview_screenshot.py` |
| Gmail draft | Gmail connector `create_draft` (agent calls it directly) |

Run tools with `.venv\Scripts\python.exe`. Brand lives in `config/brand.json`; template in `templates/newsletter.html.j2`.

## Steps
1. **Research.** Use WebSearch/WebFetch. Gather 5+ distinct, reputable sources, favouring primary sources and recent data. Note each stat's source and date.
2. **Verify.** Any stat or claim backed by a single source is either corroborated, attributed explicitly in the text ("according to X"), or dropped. Never invent numbers.
3. **Write `.tmp/content.json`** following the schema below. Voice: clear, concrete, confident, no hype. Provide 3-5 subject-line options to the user; put the chosen one in `subject`, and a 40-90 character `preheader`.
4. **Infographics.** Put 2-3 specs in `infographics` (data from step 2, each with a `source`), then reference each from a section `image` with `file` and descriptive `alt`. Run `build_infographics.py`.
5. **Render + QA.** Run `render_newsletter.py`, then `preview_screenshot.py`. Read both PNGs; fix any layout, text-overflow or readability problems. HTML must stay under 102 KB (Gmail clips beyond that).
6. **Render the Gmail version:** `render_newsletter.py --cid` writes `.tmp/newsletter_cid.html` (images as `cid:attN`) and `.tmp/attachments.json` (attachment order, paths, sha256). Hosted R2 URLs are NOT used for Gmail drafts (see quirks). `upload_images.py` is only needed for an archive or a future ESP.
7. **Create the Gmail draft** with `htmlBody` = `newsletter_cid.html`, `body` = the `.txt` plain text, and `attachments` built from `attachments.json` in order: each `{"content": "sha256:<sha256>:<path>", "filename": ..., "mimeType": "image/png", "inline": true}`. Subject = `subject`. Recipient defaults to the user.
8. **Report** to the user: draft created, chosen subject plus alternatives, sources list, and anything uncertain or single-sourced.

## content.json schema
`subject, preheader, date, kicker, title, intro` (strings); `key_stats` (optional list of `{value, label}`, 3 max); `infographics` (list of `{id, type: bar|hbar|donut|line, title, subtitle, labels, values, unit, source, highlight?}`); `sections` (list of `{heading, paragraphs[] (HTML allowed), bullets[]?, image?{file, alt, caption?}, quote?{text, author}}`); `takeaways[]`; `sources[]` of `{title, url}` (at least one; the renderer fails without).

## Rules and edge cases
- **Never auto-send.** Draft only.
- **Never delete uploaded images.** Sent emails keep loading them from those URLs. Changing hosts affects only new issues (add a function to `PROVIDERS` in `upload_images.py`, set `IMAGE_HOST`).
- Every chart and every stat needs a source. Alt text on every image.
- Do not copy source text verbatim; summarize and attribute.
- If research yields thin or conflicting data, say so in the newsletter and to the user instead of padding.
- Charts and text must stay readable at 375px wide.
- Paid/credit-consuming calls: ask the user before re-running.
- Footer address in `config/brand.json` is still a placeholder; fill in a real one (and add an unsubscribe mechanism) before sending to more than a handful of people.

## Lessons from the first real run (gacha games 2027, 2026-12-21)
- WebSearch summaries conflict and can be wrong on dates. Verify key facts by reading the pages (web-fetch agent, several in parallel), and report each agent's findings as research only.
- Some sites return HTTP 403 to fetchers (FoxData did). Do not retry; drop the numbers from that source rather than quoting the search snippet.
- When sources disagree (a date, a monetization model), say so in the newsletter and name both sources. Single-source claims get labelled "single source".
- Charts must only use numbers actually read from a page. Our own tallies are fine if labelled "our tally" with the source page.
- Never invent or paraphrase a quote into a pull-quote. Omit `quote` unless it is a real attributed quote.
- Check chart PNGs visually before drafting: long titles and horizontal-bar labels used to clip (now auto-shrinks / leaves a left margin).

## Known quirks (update as learned)
- Jinja autoescape breaks CSS font stacks containing quotes; fonts are output with `|safe` in the template.
- SVG gradients on perfectly vertical/horizontal lines need `gradientUnits="userSpaceOnUse"` or the line vanishes.
- premailer drops `<!DOCTYPE html>` and strips `!important` inside `@media`; `render_newsletter.py` restores both (without it, mobile overrides lose to inline styles).
- **The Gmail connector's `create_draft` removes every `<img>` that is not an inline attachment (`cid:attN`).** Remote R2 URLs showed up as blank gaps. Always use `--cid` + inline attachments for drafts. (Found 2026-12-21 from the user's screenshots.)
- Gmail desktop dropped the `background` shorthand on the black masthead/takeaways cells, leaving gold/cream text on white. The template now sets `bgcolor` attributes plus `background-color` on every colored cell.
- Gmail's Android app in dark theme force-inverts email colors and cannot be opted out of. Design for it: black/gold sections stay readable; check the draft in dark mode on a phone.
- Gmail dark mode (Android) inverts MOSTLY-DARK images even when fully opaque (black vault logo turned white with a white square); bright opaque images (cream charts) are left alone. The email logo is therefore a bright gold tile with black line art: `assets/logo_email.svg` -> `logo_email.png` via `render_logo.py`. Keep every email image bright/opaque; never ship a dark-background image.
- When editing files from PowerShell, a literal backtick-n inside a single-quoted string is NOT a newline; it corrupted the template head once. Use the Edit tool.
- Gmail connector may need re-authorizing mid-session (user does this in claude.ai connector settings or `/mcp`); retrying the call afterwards works. `create_draft` takes the full HTML as a parameter, so keep the HTML small.
- Gmail strips inline SVG and ignores local file paths, so images must be PNGs at public URLs.
- Windows: use the project `.venv`; system Python was not installed originally (installed via winget, Python 3.12).

## Open items
- R2 upload and Gmail draft verified with the sample issue (2026-12-21). Still to confirm: how the draft looks in Gmail web and mobile.
- Real footer address / unsubscribe approach.
