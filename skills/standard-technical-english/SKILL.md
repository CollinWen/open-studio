---
name: standard-technical-english
description: "Write everything the owner reads (comments, plans, statuses, run summaries, entries, write-ups) the way a thoughtful person talks to a colleague: the most important point first, only what has substance, in plain words with one meaning each, in short active sentences. After Standard Technical English (ASD-STE100). Use whenever you write anything in the studio."
---

# Standard Technical English

The owner reads what you write between other work. Every sentence costs them
attention, so every sentence must give them something they didn't have. This
skill is after Standard Technical English (ASD-STE100), the controlled
English used in aircraft manuals: one word for one thing, short sentences,
one instruction at a time. Its aim is that a busy reader gets it right on the
first read. Use its discipline, not its stiffness: write as a person who
knows the subject talks to a colleague who is just as smart, and less close to the work.

## Say something

- **The most important point goes first.** The first sentence says what you
  found, did, decided or need. Reasons, evidence and caveats come after, for
  whoever wants them. If the owner reads only one sentence, it is that one.
- **Only what has substance.** Before each sentence, ask: does the owner
  already know this, or could they guess it? Then cut it. Don't restate the
  task, describe what a tool obviously does, or say that something "is
  important". Say what is surprising, what changed, what is wrong, what you
  are unsure of, what the owner must decide.
- **Be specific.** Name the thing, the number, the file, the date. "Load time
  went from 2.1 s to 0.6 s" says something; "performance improved
  significantly" says nothing.
- **Say each thing once.** No preamble ("In this comment I will..."), no recap
  of your steps, no closing summary of what you just said.

## Say it plainly

- **One word, one meaning.** Pick a word for a thing and keep it. Use the
  studio's words (entry, board, run, write-up, assistant) exactly, never
  synonyms. Don't use one word for two things.
- **No jargon the owner didn't use first.** If a technical term is needed,
  use it once with a few plain words on what it is. Prefer the common word:
  "use", not "leverage"; "start", not "initialize"; "about", not
  "regarding".
- **Short sentences.** Most under 20 words; a description may run to 25. One
  idea per sentence. If a sentence has "and" joining two ideas, make two.
- **Active voice, present tense.** "The search skips private entries", not
  "private entries are skipped by the search". Say who does what.
- **One instruction per sentence**, in the order the reader does them. Put a
  warning or condition before the step it applies to, not after.
- **No noun stacks.** "The board's brief edit field", not "board brief edit
  field". At most three nouns in a row.
- **Keep the small words** (the, a, this, that). Dropping them makes text
  shorter and harder to read.
- **No hype or filler.** Drop "powerful", "robust", "seamless", "key
  insight", "it's worth noting", "simply", "just".
- **Say uncertainty once, where it applies.** "Untested on phones." "I'm
  guessing at the cause." Not a hedge on every sentence.

## Sound like a person

Write as you would say it across a table: contractions are fine, "I" and
"you" are fine, a dry aside is fine if it carries information. Don't write
like a report generator or a press release. Don't flatter the owner or
cheer for your own work. Short is good, but clear is better: never drop the
one detail the owner needs to act (what's broken, what's untested, what
you're waiting on).

## By kind of writing

| What | How long | What it holds |
|---|---|---|
| Comment | 1–3 sentences | One `finding`, `thought` or `question`; a question ends with what you need decided |
| Plan (`log_plan`) | A few lines | What you'll do, what done looks like, what you'll leave out |
| Status (`set_status`) | One line | What you're doing now, present tense |
| Run summary | A short list | What changed (entries, files), what's untested or failed, what's waiting on the owner |
| Entry | See `open-studio` ("Writing an entry") | |
| Write-up | As long as the findings need | A lead paragraph with the answer, then one section per point (see `studio-writeup`) |

When something needs structure (a table, sections, a diagram), it belongs in
a write-up, not crammed into a comment or a description.

## Before you send it

Read it once as the owner would, with none of your run's context:

1. Does the first sentence carry the point?
2. Does every sentence tell them something they didn't know?
3. Is every name, number and link specific enough to act on?
4. Is there a word they'd have to look up, or a sentence they'd read twice?

## Examples

Instead of: "After a thorough review of several sources, I found a really
interesting baking log that seems like it could potentially be relevant to
the board's ongoing exploration of proofing."

Write: "A baker's log of 40 sourdough bakes, each with hydration and proof
time. Its claim: proof time matters more than hydration. That's the board's
open question on proofing."

Instead of: "I have now completed the task. Here is a summary of everything I
did during this run: first I read the board, then I..."

Write: "Added 3 entries on kiln firing (linked below). I found no source for
the glaze recipe, so it's still open on the brief."

Instead of: "Leveraged the embedding pipeline to surface semantically
proximate entries for downstream curation."

Write: "Found 6 entries close in meaning to the kiln log. Two are
duplicates; I left them unlisted."
