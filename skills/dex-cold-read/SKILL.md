---
name: dex-cold-read
description: Test whether a document for a person can be read without the session that produced it - a fresh reader that has only the page lists every term and reference it cannot resolve, every sentence it had to read twice, and what it would do after reading - then repair the document. Use before delivering a README, a retrospective, a report, a guide or the text of an issue that others will rely on; when the user asks whether a text is readable, asks for a cold read, or says they could not follow something you wrote. Not for a spec written by distill-spec, which has a cold read of its own, and not for reviewing code (dex-code-review).
---

# dex-cold-read

A writer cannot see the gaps in their own text. What the writer knows, they
cannot stop knowing, and trying harder does not help: in experiments, neither
payment for accuracy nor feedback removed the effect. An agent has the same
fault in a sharper form. Every file, name and decision of the session is in
front of it, and it writes as if they were in front of the reader too.

So the check is not done by the writer. It is done by a reader who has nothing
but the page. This skill runs that reader and then repairs the document.

Requirement IDs (PROC-n, READ-n, FIX-n) let a run be checked against this
skill. "Must", "must not", "should" and "may" are used in their RFC 2119
senses. When requirements conflict, decide in this order: how to work (PROC) >
the reader's side (READ) > the repair (FIX).

## Procedure

1. **Settle the document and its reader.** The document is the file the user
   names, or the one you are about to deliver. The reader is the person the
   document says it is for. If it does not say, look for a section headed
   "Reader" in the project's `AGENTS.md`, outside the dexiotites block. If
   there is none, ask the user who will read it, in one question, then **stop
   and wait for the user's reply**.
2. **Run the cold reader** (READ-1 to READ-4) with the prompt under "The
   reader's prompt".
3. **Sort what comes back** (FIX-1): each item is a gap in the document, or a
   thing this reader is right not to know and need not know.
4. **Repair the document** (FIX-2 to FIX-5). Change the text, in the place
   where the reader stumbled.
5. **Run the reader once more** if the first run found more than a few gaps. A
   repair can open a new gap. Use a new reader that has not seen the first
   version.
6. **Report to the user:** how many gaps the reader found, what you changed,
   what you left and why, and what the reader said it would do after reading.

## Requirements

### How to work (PROC)

- PROC-1: The reader MUST be a fresh context: a subagent, or a new session,
  that has none of this conversation.
- PROC-2: If no subagent tool is available, give the user the prompt and the
  document and ask them to run both in a new session and return the reply.
  Then **stop and wait for the user's reply**.
- PROC-3: You MUST NOT stand in for the reader yourself and call the result a
  cold read. If the user wants a check without a fresh reader, do it, and say
  in your report that it was a self-check and is weaker.
- PROC-4: Change only the document under test. Do not edit the files it
  describes.

### The reader's side (READ)

- READ-1: The reader gets the document's text and one sentence saying who the
  reader is. It gets nothing else: no file listing, no summary of the work, no
  explanation of terms.
- READ-2: The reader MUST NOT open the workspace, the git history or any other
  file. Say so in the prompt, because a subagent in a coding workspace can
  usually read files, and a term it looks up is a gap that goes unreported.
- READ-3: The reader does not rewrite the document. It reports.
- READ-4: Do not answer the reader's questions or explain anything to it. An
  explanation given to the reader repairs the reader. The document is still
  broken for the next one.

### The repair (FIX)

- FIX-1: Decide each reported item on one question: would the named reader
  know this without being told? If not, it is a gap. A cold reader knows less
  than most real readers, so some items are not gaps. Leave those, and list
  them in the report.
- FIX-2: Repair a term or a name by saying what it is, in a few plain words, at
  the place it first appears. Do not send the reader to a glossary or a link
  for something the sentence needs.
- FIX-3: Repair a reference that points at nothing by putting its target on
  the page: what "the earlier fix" fixed, what "the usual check" checks.
- FIX-4: Repair a sentence the reader had to read twice by splitting it, or by
  moving what the reader already has to its start.
- FIX-5: If the reader's account of what it would do differs from what the
  document is for, the opening is at fault. Rewrite the opening first, then
  look again at the rest.
- FIX-6: Follow `docs/WRITING.md` in every repair, if the project has it.

## The reader's prompt

Use this text. Put the one-sentence description of the reader where marked,
and the document after it.

> You are reading a document for the first time. The reader it was written for
> is: <one sentence>. Read it as that reader. You have only this text. **Do
> not read, search or inspect any file, the git history or the web.** Do not
> improve or rewrite the document. Report, quoting the words and giving the
> line or heading where each occurs:
> (1) every term, name, abbreviation, label or number that the text uses
> without saying what it is;
> (2) every reference to something you cannot find on the page, such as "the
> earlier fix", "as discussed", "the usual check", or a pronoun with nothing
> to point to;
> (3) every sentence you had to read twice, and what made you stop;
> (4) every place where something made sense only after you had read further
> on;
> (5) in three lines, what you now believe the document asks of you or tells
> you, and what you would do next.
> Be specific. If you found nothing for an item, say so.

## Not in this skill

- A judgement of whether the document is correct. The reader cannot know.
- A check of style or length. `python3 scripts/check_prose_load.py` counts
  some of that, if the project has it.
- A cold read of a spec. `distill-spec` has one, which asks its reader to plan
  an implementation.

## Checklist before reporting

- [ ] The reader was a fresh context, or the report says it was a self-check
      (PROC-1, PROC-3).
- [ ] The reader was told who it is reading as, and was forbidden other files
      (READ-1, READ-2).
- [ ] Nothing was explained to the reader (READ-4).
- [ ] Each gap was repaired in the text, where the reader stumbled (FIX-2 to
      FIX-4).
- [ ] Items left alone are listed with the reason (FIX-1).
- [ ] The report gives the reader's account of what it would do (step 6).
