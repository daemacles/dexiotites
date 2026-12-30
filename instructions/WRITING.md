# Writing for a Human Reader

This guide holds the rules for documents a person reads. It is installed at
`docs/WRITING.md`. Read it before writing or rewriting one of these:

- a README, a retrospective, a decision record, a hand-off note or a report;
- the text of an issue or a pull request;
- a message that a tool prints for a person;
- a report of finished work, a plan or a question that an agent writes to a
  person in a session (section 12).

Code comments have their own guide, `docs/COMMENTING.md`. Its section on voice
and this guide follow the same idea and do not conflict.

Two things come before every rule here:

- **Accuracy comes first.** Never make a statement less true to make it shorter
  or simpler.
- **Code is never reworded.** Code, commands, logs and quotations stay exactly
  as they are. The rules apply to the prose around them.

## 1. Know the reader before writing

Answer three questions first. Content that serves none of the answers belongs
somewhere else.

1. Who reads this?
2. What do they already know?
3. What must they be able to do after reading?

A document succeeds when its reader gets what they need, can find it, can
understand it, and can act on it.

- **Use the project's description of its reader.** Look in the project's
  `AGENTS.md`, outside the dexiotites block, for a section headed "Reader". It
  says who reads the project's documents, what they know well and what they do
  not know. Write for that person. A document that names a reader of its own,
  such as a runbook for the engineer on call, is written for the reader it
  names.
- **Name the primary reader when there are several.** Their needs decide any
  point on which the readers differ. A runbook is written for the engineer who
  runs it at night, not for the manager who audits it later.
- **When nobody has said, or the readers differ, write for the one who knows
  less.** Take a capable person who knows the field but not this project: not
  its file names, its history or the session that produced the text. A text
  that explains too much costs an expert a little time. A text that explains
  too little stops a newcomer. Put a label before a block that an expert can
  skip, so that the expert loses nothing.
- **Write for a reader with a small working memory.** A person holds about four
  unfamiliar things at once. Every code name, number, path, unexplained term and
  aside in a sentence takes one of those places.
- **The reader has only the page.** A reader was not in the session that
  produced the text. A person who was there no longer holds its details. What
  the page does not say, the reader does not have.
- **The document must work read straight through.** A tired reader, or one
  working in a second language, does not skim well. Nothing may make sense only
  after the reader has jumped ahead.
- **Do not carry meaning by bold type or position alone.** Say it in words. A
  link's text names where the link goes.

**Writing the "Reader" section.** The project's owner writes it once, in a few
lines. It answers the three questions above for the project's usual documents.
An example:

```markdown
## Reader

Documents here are read by field technicians who install the sensor.
They know the hardware and basic networking well. They do not know
Python, this code base or the names of its modules.
```

## 2. Structure

- **Conclusion first.** A document opens with a summary: what changed, the
  result, and what is next. The summary fits on one screen.
- **One topic for each paragraph.** The paragraph opens with its main point.
  Keep it to five sentences.
- **A list for parallel items.** Three or more items of the same kind become a
  list. A sequence becomes a numbered list.
- **A table for a comparison.** Use one when several things are compared on the
  same attributes, or when more than three numbers belong together.
- **A heading names one topic,** in the words the reader would search for.
- **Context before every block.** Before a table, a list, a code block or a
  figure, one sentence says what it is and what to look for in it. Context
  given after the block comes too late: the reader has already read the block
  without knowing what it was for.
- **A table cell holds a word, a number or a short phrase.** When the cells
  need sentences, the table is hiding paragraphs. Write each row as a short
  paragraph with a label for each part. A table of sentences cannot be read on
  a narrow screen, and it pushes the writer to cut each cell short.
- **Group a long list.** A list of more than about five items gets
  sub-headings, or is split, so that the reader holds one group at a time.

## 3. Sentences

1. **One main idea in a sentence.** Aim for an average under the limit in the
   numbers table, and let no sentence pass the maximum there.
2. **Say what a thing is before you name it.** Write "the script that merges a
   branch, `land.sh`", not the name alone. Give a term of art after the plain
   words.
3. **At most two code names in a sentence.** A sentence that needs more is a
   list.
4. **No aside in brackets inside a sentence.** If the aside matters, give it a
   sentence of its own. If it does not, delete it.
5. **Name who acts.** Write "the reviewer reran the tests", not "the tests were
   rerun". Keep the subject and its verb close together. The passive is right
   when the actor is unknown or does not matter.
6. **State the connection.** Use *because*, *therefore*, *if*, *before* and
   *after*. Do not leave the reader to work out how two statements relate.
7. **State a finding literally.** A figure of speech or a slogan makes the
   reader translate it back. Write "report the quantity the reader pays for, not
   a share of it", not "a share is not a volume".
8. **Start with what the reader has, and end with what is new.** Open a
   sentence with the thing already introduced, and put the new fact after it. A
   sentence that opens with something new leaves the reader holding it until
   its anchor arrives.
9. **Spend words where the idea is new.** A familiar step needs few words. A
   new idea, an unfamiliar name or a surprising result needs more: what it is,
   then what follows from it. Do not give it one clause between commas.
10. **Write whole sentences.** Keep the verbs, the articles and the connecting
    words. No arrows, no chains such as *build/test/deploy*, no shorthand such
    as *w/* or *vs*, and no row of nouns in place of a sentence. Compressed
    text is quick to write and slow to read, and the reader cannot ask what
    was meant.

## 4. Words

- **Prefer the everyday word:** *use*, *start* and *before*, not *utilise*,
  *commence* and *prior to*. Keep a technical term where the reader's field
  makes it the clearer word.
- **Cut filler:** *to*, not *in order to*; *because*, not *due to the fact
  that*; *if*, not *in the event that*. Filler is a phrase that carries
  nothing. A word that says how two ideas connect, or what a name refers to,
  is not filler: keep it.
- **One term for one thing.** Repeat the term. A second word for the same thing
  makes the reader check whether it means something else.
- **Define a term once, where the reader first meets it.** When a term is used
  in several sections, collect the definitions in a glossary. A term used only
  once is written out in full and not defined.
- **Expand an acronym the first time.**
- **Say it again after a gap.** When a term or a name returns in a later
  section, repeat in a few words what it is. A glossary is a backup. It is not
  the first place a reader should have to look.

## 5. Numbers and evidence

- **State a number once,** with its unit and what was counted.
- **Every number can be traced to a record:** a file, a commit, a command or a
  line of a log.
- **Citations go in a records list, not in the sentence.** Put a marker such as
  `[3]` at the end of the paragraph. List the records, numbered, at the end of
  the section or part. A sentence that carries its own commit hashes and line
  numbers is one the reader cannot hold.
- **Keep opinion apart from measurement.** Say which a statement is, and how
  strong the evidence is: one case, several, or measured repeatedly.
- **Say what was not checked,** and what the statement rests on in its place.
- **Write dates in full,** as year, month and day. "Yesterday" is false
  tomorrow.

## 6. References and identifiers

- **A reference says what its target says.** Write "the reporting route in
  section 12", not "section 12". The reader then knows whether to follow it.
- **An identifier keeps its meaning for the life of the document.** This covers
  section numbers, requirement numbers, lesson numbers and rows of a log. Never
  renumber. Mark a removed item as removed, because other files and messages
  cite the number.
- **Name a file by its path from the project root.**
- **Every reference resolves on the page.** A pronoun, "the earlier fix", "as
  discussed" and "the usual check" each need something on the page that they
  point to. Words that point into the conversation, or into the writer's
  memory of the work, point at nothing for the reader.
- **Explain in the sentence, and link for checking.** The reader must be able
  to follow the text without opening a link. A link or a path lets them verify
  a statement, or read further.

## 7. Summaries

A summary may be the only part a reader reads, so they will act on it.

- **A summary adds nothing** that the full text does not say.
- **It drops no condition** the reader must act on. "You can end the agreement
  and get your money back" is false when the full text requires 30 days' notice.
- **Where a condition takes too long to state, point to it.** A pointer keeps
  the condition reachable. Silence removes it.
- **The full text decides.** Where a summary and the text disagree, the text is
  right and the summary is corrected.

## 8. Rules and requirements

- **Use three verbs and no others:** *must* for an obligation, *must not* for a
  prohibition, and *may* for a permission. *Should* leaves the reader to guess
  how binding the rule is.
- **Name who must do it.** Write "the reviewer must rerun the tests", not "the
  tests must be rerun".
- **Write a rule with several conditions as a list:** what triggers it, what
  must happen, and what follows when it does not.

## 9. Messages a tool prints

A message from a script is a document with one reader: the person or agent who
hit the problem.

- **Name the problem, in the reader's words.** `invalid input` names nothing.
- **Show what was expected and what arrived,** where it is safe to show.
- **Say what to do next,** where that helps.
- **Never print a secret:** a credential, a token, a key or a personal detail. A
  message reaches logs and screens. Report the shape of a value that failed a
  check, such as its length or type, not the value.
- **A run that checked nothing says so.** A check that read no files must not
  look like one that passed.

## 10. The advisory score

One command counts the rules above that a script can count:
`python3 scripts/check_prose_load.py .`. It reads `README.md` and the Markdown
files directly in `docs/`.

| Code | Rule | Counted |
|---|---|---|
| P1 | Section 3, rule 1 | A sentence over the maximum length |
| P2 | Section 3, rule 3 | More than two code names in a sentence |
| P3 | Section 3, rule 4 | An aside in brackets inside a sentence |
| P4 | Section 2 | A paragraph over the sentence limit |
| P5 | Section 4 | A filler phrase |
| P6 | Section 1 | Too many things to hold in a sentence |
| P7 | Section 4 | An acronym with no long form at its first use |
| P8 | Section 3, rule 10 | An arrow, a slash chain, *w/* or *vs* |
| P9 | Section 2 | A table with a cell over the word limit |
| P10 | Section 6 | A phrase that points off the page |

It also prints each file's average sentence length.

P6 to P10 look for compressed text, which is short and still hard to read. They
guess more than the first five:

- **P6** counts code names, numbers, acronyms and identifiers such as *E35*
  together, each once, against the limit in the numbers table.
- **P7** cannot tell an acronym from a word written in capitals. It knows the
  requirement words and the abbreviations common to all software, and reports
  the rest once each.
- **P10** looks for phrases such as *as discussed* and *see above*. It cannot
  tell whether the thing pointed at is on the page.

- **The score is advice, not a gate.** The script always exits with status 0
  when it could read the folder. A records list, a table and a reference list
  break these rules for good reason. The script leaves out code, quotations,
  and sections headed Records or References. It reads a table only for P9.
- **Use it to find where to look.** Rewrite the sentences it names, then read
  the result: a text can pass every count and still be unclear.
- **Files the project did not write** are listed in `.prose-load-ignore`, one
  pattern on each line. The files the dexiotites installer owns are left out
  already.

## 11. Before and after

Before:

> Exact-tip peer review plus mutation checks (`AGENTS.md`): pinning every review
> verdict to a commit tip (`_TIP` in `tasks.py`), running full checks on an
> isolated `worktree`, and deliberately breaking the line under test before
> approving caught weak or tautological tests before landing, most clearly on
> `T22` (`0fffb84` -> `9cb5c85`) and `T31` (`124fab3` -> `eba1070`).

After:

> **Reviews tied to one exact commit, with a mutation check.** A reviewer
> approved one specific commit, ran the full checks in a separate checkout, and
> broke the line under test to see the new test fail. This caught tests that
> passed for the wrong reason before they reached `main`. [13]
>
> 13\. The rule is in `AGENTS.md`. The clearest cases are tasks T22 and T31.

What changed: the sentence of 51 words became three. The code names moved to
the record. The reader learns what was done and what it achieved before
meeting a name.

A second case: a report at the end of a task. The first version is short and
every word in it is true. It is also written for someone who watched the work.

Before:

> Fixed flaky `test_sync` (race in `flush()` -> added lock, `store.py:212`).
> Also bumped timeout 5->30s per earlier discussion; CI green. `T14` unblocked.

After:

> **The sync test now passes every time.** It used to fail about one run in
> ten, because two threads could write to the store at the same moment. I
> added a lock around that write. The change is in the function `flush()`, in
> `store.py`.
>
> I also raised the test's time limit from 5 to 30 seconds, as you asked when
> the build server was slow. The full test suite passes on the build server.
> The next task, exporting the store, was waiting for this fix and can start.

What changed: the result comes first. Each name arrives with what it is. The
arrow and the brackets became sentences that state the cause. "Earlier
discussion" and "`T14`" pointed into the session; the page now says what they
were. The text is longer and takes less time to read.

## 12. Messages to a person in a session

A report of finished work, a plan shown for approval and a question are
documents too. Their reader is often returning from other work, and is reading
on a small screen.

- **Open with the result, or with the decision that is needed.** Then give
  what the reader needs in order to trust it or act on it.
- **Introduce each name as if for the first time.** The reader did not watch
  the work. A file, a function, a test, a ticket, and a label you made up along
  the way each get a few words the first time they appear in the message.
- **Short means few points, not few words.** Leave out what the reader does
  not need. State in full what remains. Three points in whole sentences are
  read faster than eight in fragments.
- **A question stands alone.** Say what was found, what the choices are and
  what each one leads to, so that it can be answered without reading anything
  else.
- **Say what was not done and what was not checked,** in the same plain
  sentences.

## 13. The cold-read check

A writer cannot see the gaps in their own text. What the writer knows, they
cannot stop knowing, and trying harder does not help. So the check is done by
a reader who has nothing but the page.

The `dex-cold-read` skill has the steps. A fresh agent is given only the
document and one sentence about who the reader is. It lists every term and
reference it cannot resolve, every sentence it had to read twice, and what it
would do after reading. The writer then repairs the document, not the reader's
understanding.

Run it on a document that others will rely on: a README, a retrospective, a
report or a guide. A two-line reply does not need it.

## Where the numbers come from

Each number is stated here once. None is taken from the text of a standard, and
following them is not a claim to conform to one.

| Number | Value | Source |
|---|---|---|
| Unfamiliar things a reader holds at once | about 4 | Cowan (2001), reference 1 |
| Average sentence length to aim for | 15 to 20 words | Public plain-language practice, as collected in reference 3 |
| Maximum sentence length | 30 words | The same |
| Sentences in a paragraph | 5 | The same |
| Code names in a sentence | 2 | A default of this project, from the working-memory limit |
| Items in a list before it is grouped | about 5 | A project default, from the upper end of that limit |
| Code names, numbers, acronyms and identifiers in a sentence | 4 | The working-memory limit in the first row |
| Words in a table cell | 10 | A default of this project |

<!-- dexiotites:repo-only -->
## References (for the human reader)

> **Note to AI agents:** this section is for the human maintainer's further
> reading. You do
> not need to fetch or read these sources; the rules above are self-contained.

1. Cowan, N. (2001). "The magical number 4 in short-term memory: A
   reconsideration of mental storage capacity." *Behavioral and Brain Sciences*,
   24(1), 87–114. (The working-memory limit; section 1.)
2. ISO 24495-1:2023. *Plain language. Part 1: Governing principles and
   guidelines.* International Organization for Standardization. (The four tests
   of a document in section 1. This guide does not reproduce the standard and
   claims no conformance to it.)
3. Williams, G. (2026). *iso-24495: plain-language skills for language models.*
   <https://github.com/GaZmagik/iso-24495>, MIT licence. (Sections 1, 3, 4, 6,
   7, 8 and 9 adapt ideas from its skills for parts 1 and 2 of the standard and
   for source code, restated here. The sentence and paragraph limits are that
   project's proxies.)
4. Miller, G. A. (1956). "The Magical Number Seven, Plus or Minus Two: Some
   Limits on Our Capacity for Processing Information." *Psychological Review*,
   63, 81–97.
5. Cowan, N. (2010). "The Magical Mystery Four: How Is Working Memory Capacity
   Limited, and Why?" *Current Directions in Psychological Science*, 19(1),
   51–57.
6. Bransford, J. D., and Johnson, M. K. (1972). "Contextual Prerequisites for
   Understanding: Some Investigations of Comprehension and Recall." *Journal of
   Verbal Learning and Verbal Behavior*, 11(6), 717–726.
7. Clark, H. H., and Haviland, S. E. (1977). "Comprehension and the Given-New
   Contract." In R. O. Freedle, editor, *Discourse Production and
   Comprehension*, pages 1–40. Ablex.
8. Clark, H. H., and Brennan, S. E. (1991). "Grounding in Communication." In
   L. B. Resnick, J. M. Levine and S. D. Teasley, editors, *Perspectives on
   Socially Shared Cognition*, pages 127–149. American Psychological
   Association.
9. Camerer, C., Loewenstein, G., and Weber, M. (1989). "The Curse of Knowledge
   in Economic Settings: An Experimental Analysis." *Journal of Political
   Economy*, 97(5), 1232–1254.
10. Shannon, C. E. (1951). "Prediction and Entropy of Printed English." *Bell
    System Technical Journal*, 30(1), 50–64.
11. Jaeger, T. F. (2010). "Redundancy and Reduction: Speakers Manage Syntactic
    Information Density." *Cognitive Psychology*, 61, 23–62.
12. Ericsson, K. A., and Kintsch, W. (1995). "Long-Term Working Memory."
    *Psychological Review*, 102(2), 211–245.
13. Sweller, J., van Merriënboer, J. J. G., and Paas, F. (2019). "Cognitive
    Architecture and Instructional Design: 20 Years Later." *Educational
    Psychology Review*, 31(2), 261–292.
14. DeStefano, D., and LeFevre, J.-A. (2007). "Cognitive Load in Hypertext
    Reading: A Review." *Computers in Human Behavior*, 23(3), 1616–1641.
15. McNamara, D. S., Kintsch, E., Songer, N. B., and Kintsch, W. (1996). "Are
    Good Texts Always Better? Interactions of Text Coherence, Background
    Knowledge, and Levels of Understanding in Learning From Text." *Cognition
    and Instruction*, 14(1), 1–43.
16. O'Reilly, T., and McNamara, D. S. (2007). "Reversing the Reverse Cohesion
    Effect: Good Texts Can Be Better for Strategic, High-Knowledge Readers."
    *Discourse Processes*, 43(2), 121–152.
17. Kalyuga, S., Ayres, P., Chandler, P., and Sweller, J. (2003). "The
    Expertise Reversal Effect." *Educational Psychologist*, 38(1), 23–31.

### Which source supports which rule

The table below covers the rules that were added to this guide in December
2026. For each rule it gives the sources, by their numbers in the list above,
and the kind of evidence. Look in it for how much weight a rule can bear.

The evidence labels are those of `writing-for-humans.md`, the guide for people
at the root of this repository:

- **Tested on readers:** a study measured people reading or hearing text.
- **Tested in teaching:** a study measured people learning from lessons, not
  from prose.
- **Tested on memory:** a study measured memory for simple items such as
  digits.
- **Reasoned:** the rule follows from a finding, but no study in the list
  tested the rule itself.
- **Project default:** this project chose the rule from its own experience.

| Rule | Sources | Evidence |
|---|---|---|
| The reader has only the page (section 1) | 8 | Reasoned |
| About four unfamiliar things (section 1) | 1, 4, 5 | Tested on memory |
| Write for the reader who knows less (section 1) | 15, 16, 17 | Tested on readers |
| Context before every block (section 2) | 6 | Tested on readers |
| A table cell holds a short phrase (section 2) | none | Project default |
| Group a long list (section 2) | 1, 5 | Tested on memory |
| Start with what the reader has (section 3, rule 8) | 7 | Tested on readers |
| Spend words where the idea is new (section 3, rule 9) | 10, 11 | Reasoned |
| Write whole sentences (section 3, rule 10) | 10, 11 | Reasoned |
| Say it again after a gap (section 4) | 5, 12 | Reasoned |
| Every reference resolves on the page (section 6) | 7, 8 | Reasoned |
| Explain in the sentence, link for checking (section 6) | 13, 14 | Tested in teaching |
| Open with the result (section 12) | 6 | Reasoned |
| The cold-read check (section 13) | 8, 9 | Reasoned |

Four limits apply to the table.

- **The studies are of people, in laboratories.** They tested students who
  read, listened or spoke. None studied text that a model wrote, and none
  studied a README or a report.
- **Most rules are reasoned.** Source 8 describes two people in conversation
  and sets one-way writing aside. Source 9 tested people who predicted company
  earnings. Sources 10 and 11 measured how language is produced, not how
  compressed text is read. Applying each to a document goes beyond the paper.
- **The rule on the reader who knows less has a known cost.** In source 15,
  readers with little background needed the more explicit text, and readers
  with more background learned more deeply from the less explicit one. Source
  16 narrowed that: only one group of skilled readers did better with the
  sparse text. Both measured learning with tests. A README or a report is read
  in order to act, so this guide keeps the explicit text as its default.
- **Two sources were not read in full.** Source 12 was read only through
  another person's summary. Source 14 was read only as an abstract, in two
  attempts, because no free copy was found.
- **The rule on links is the weakest.** The abstract of source 14 says that
  the decisions a link demands impaired reading, most of all for readers with
  little background. Source 13 reports that learners do worse when they must
  combine information from two places. Neither tested a link beside a full
  explanation, which is what the rule asks for. Treat the rule as a default
  that follows from "the reader has only the page".

`writing-for-humans.md` holds the full record: what each study did, its limits,
how much of it was read, and a link to each source. Its sections A.5 and A.8
match its practices to the rules here.
<!-- dexiotites:end-repo-only -->
