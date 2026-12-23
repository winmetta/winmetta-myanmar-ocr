# Labeling service for invited volunteers (future, on hold)

**Status:** on hold since 2026-12-23. Nothing is built or deployed. For now, label lines locally.

## Label locally for now

```bash
just label-prepare   # once: find lines, draft them and write the queue
just label-serve     # the labeling page at http://127.0.0.1:6030
just label-stop
just label-export    # verified lines in PyLaia format
```

`label-prepare` needs the extra setup in [AGENTS.md](../AGENTS.md) ("Labeling tool"). Labels are written to
`data/label/labels.jsonl`, which git ignores and nothing can rebuild, so keep a private backup of it.

## The idea

A web app where invited volunteers sign in and help label OCR lines, modeled on
[audio-recording-service](https://github.com/winmetta/audio-recording-service), so people without this repo
set up can help. The labels should serve Tesseract and other OCR or AI tools later.

1. An admin imports line images and invites volunteers.
2. A labeler gets a line and types or corrects it, with the local page's buttons: **Save & next**, **Skip**,
   **Back** and **Not a text line**.
3. A reviewer accepts it, edits it or sends it back.
4. Accepted lines are exported back here for training.

Roles: admin, reviewer and labeler. Screens in English and Burmese.

## Design notes

- **Keep facts, not one tool's format.** For each line store the page image, the line's position, the Unicode
  text with its spaces, who checked it, and the source and its rights. Each tool gets its own export:
  [tesstrain](https://github.com/tesseract-ocr/tesstrain) takes a line image and a `.gt.txt` file, and
  `label-export` already writes PyLaia files.
- **The rules here still apply.** The train/test split stays frozen by page, drafts are never labels, and no
  text from Google services goes into labels. Proposed: show a draft on training lines, a blank box on test lines.
- **Import local labels.** Lines labeled locally before then should import into the service.
- **Reuse.** audio-recording-service has sign-in, invitations, roles and review, but it runs only on a
  developer's machine. A production database, real email or other sign-in, and hosting are still to be built.
  A separate repository is the likely choice.

## Alternatives looked at (2026-12-23)

- **[Label Studio Community](https://labelstud.io/guide/label_studio_compare):** ready now with an
  [invite link](https://labelstud.io/guide/signup), but no roles or review workflow, everyone sees every
  project, and it needs a server. The strongest alternative for a few trusted helpers.
- **[eScriptorium](https://escriptorium.readthedocs.io/en/latest/users/):** made for transcribing documents,
  with email invitations. It needs a server, and we did not find a review step.
- **Public labeling with no sign-in** (inside the typing practice mini app): not chosen. It publishes the
  images and needs abuse and quality controls.

## Before picking it up

- **Rights.** Showing page images to volunteers, and publishing a model or data trained on them, are unchecked
  for the current sources. KBRL labels its online access non-commercial.
- **Volunteers:** how many, and who reviews.
- **Sign-in:** email links need an email service; Google sign-in may be easier for some volunteers.
- **Terms:** volunteers agree how their typed text may be used.
- Deploying it creates cloud resources, which needs explicit approval.
