# Writing for Humans

This guide is meant to help you learn how to write about complicated topics in
a way that is easily understood. Its content is based on research into how
people read, remember and learn. To make that research usable in practice, the
guide is organised as a checklist of 14 practices.

The research does not support every practice equally: some practices are backed
by data from studies, while others are conclusions drawn from a finding that no
study has tested directly. Each practice states which kind it is, so that you
can judge how much weight to give it.

The guide is intended for anyone who writes for other people, whether the
document is a report, a tutorial, a long message or the file that introduces a
project. It can be used in two ways.

- **As a tutorial.** Read sections 2 and 3 once, to understand the reasoning
  behind the practices.
- **As a checklist.** From then on, run down the checklist in section 1 before
  you share a draft.

**Short on time?** Use practices 1, 4, 5 and 11, which have the strongest
evidence because each was tested on people who were reading or listening to
text.

**Working in the dexiotites project? Read this.** The project's own writing
rules are in the file `instructions/WRITING.md`, and this guide does not replace
them. It supplies the research behind those rules and adds a few practices,
which section A.8 of Appendix A lists. Other readers can skip this paragraph.

## Contents

Every section and subsection is numbered, and each entry below links to it.

- [1. The checklist](#1-the-checklist): the 14 practices in short form, each
  linked to its full description
- [2. The idea behind the checklist](#2-the-idea-behind-the-checklist): four
  findings that explain why the practices work
  - [2.1 Finding 1: a reader can hold about four new things at a time](#21-finding-1-a-reader-can-hold-about-four-new-things-at-a-time)
  - [2.2 Finding 2: a familiar idea takes one place, and a new idea takes several](#22-finding-2-a-familiar-idea-takes-one-place-and-a-new-idea-takes-several)
  - [2.3 Finding 3: a reader understands a new thing by connecting it to a known thing](#23-finding-3-a-reader-understands-a-new-thing-by-connecting-it-to-a-known-thing)
  - [2.4 Finding 4: the curse of knowledge](#24-finding-4-the-curse-of-knowledge)
  - [2.5 What information theory adds](#25-what-information-theory-adds)
  - [2.6 What research on language models adds](#26-what-research-on-language-models-adds)
- [3. The practices](#3-the-practices): each practice in full, with a test, an
  example and the research
- [Appendix A: Why these practices](#appendix-a-why-these-practices): how the
  practices were chosen, how strong the evidence is, and the limits
  - [A.1 How the sources were found](#a1-how-the-sources-were-found)
  - [A.2 How a practice was chosen](#a2-how-a-practice-was-chosen)
  - [A.3 Why the guide has this form](#a3-why-the-guide-has-this-form)
  - [A.4 How strong the evidence is](#a4-how-strong-the-evidence-is)
  - [A.5 The record for each practice](#a5-the-record-for-each-practice)
  - [A.6 Where practices pull against each other](#a6-where-practices-pull-against-each-other)
  - [A.7 Where this guide breaks its own practices](#a7-where-this-guide-breaks-its-own-practices)
  - [A.8 What this guide adds to the project's rules](#a8-what-this-guide-adds-to-the-projects-rules)
  - [A.9 What was left out](#a9-what-was-left-out)
  - [A.10 Limits of this guide](#a10-limits-of-this-guide)
  - [A.11 Notes for a later version for agents](#a11-notes-for-a-later-version-for-agents)
- [Appendix B: Information theory and language models](#appendix-b-information-theory-and-language-models):
  optional background reading
  - [B.1 How much of English is redundant](#b1-how-much-of-english-is-redundant)
  - [B.2 Languages that pack more into a syllable are spoken more slowly](#b2-languages-that-pack-more-into-a-syllable-are-spoken-more-slowly)
  - [B.3 Speakers spread information evenly](#b3-speakers-spread-information-evenly)
  - [B.4 What this means for a writer](#b4-what-this-means-for-a-writer)
  - [B.5 How language models handle language](#b5-how-language-models-handle-language)
- [References](#references): every source, with a link and a note on how much of
  it was read

## 1. The checklist

The checklist has four groups. Each numbered line is the short form of one
practice, and the line is a link to the full description of that practice in
section 3. Every full description includes a test, named **Check**, that tells
you whether the line has been done. A short note after each group explains why
the practices in that group work.

When a line tells you to do something, actually do it. For example, "pick one
reader and write down what they know" means that you imagine a real reader and
physically write down who they are. You then list what you can reasonably
expect them to know. The written note gives you something to look at while you
work, and it keeps your goal in view.

**Know your reader**

1. [Pick one reader and write down what they know.](#practice-1-pick-one-reader-and-write-down-what-they-know)
2. [When readers differ, write for the one who knows less.](#practice-2-when-readers-differ-write-for-the-one-who-knows-less)
3. [Ask someone who was not there to read the draft.](#practice-3-ask-someone-who-was-not-there-to-read-the-draft)

*Why these work:* the right amount of explanation depends on who is reading,
and you cannot judge that from the inside, because you cannot set aside what
you already know. A person who was not there arrives at the page without your
knowledge or your assumptions, so they find the gaps that you can no longer
see.

**Put things in order**

4. [Say the topic and the main point first.](#practice-4-say-the-topic-and-the-main-point-first)
5. [Start each sentence with the known and end with the new.](#practice-5-start-each-sentence-with-the-known-and-end-with-the-new)
6. [Teach the parts before the whole.](#practice-6-teach-the-parts-before-the-whole)

*Why these work:* a reader understands a new fact by attaching it to something
they already hold. If the thing it should attach to has not arrived yet, the
new fact has nowhere to go, and the reader must carry it unattached until the
missing piece appears.

**Keep the load small**

Load is the amount that a reader must hold in mind at one time.

7. [Bring in no more than four new things in a paragraph.](#practice-7-bring-in-no-more-than-four-new-things-in-a-paragraph)
8. [Give a new idea a name, then use that name consistently.](#practice-8-give-a-new-idea-a-name-then-use-that-name-consistently)
9. [Explain a term in the place where you use it.](#practice-9-explain-a-term-in-the-place-where-you-use-it)
10. [Bring back what the reader needs after a gap.](#practice-10-bring-back-what-the-reader-needs-after-a-gap)

*Why these work:* in memory experiments, people could keep only about four
unfamiliar items in mind at once, and when more items arrived, earlier ones
were lost. That limit is the source of the number four in line 7. A name
gathers several items into one, and an explanation placed beside a term saves
the reader a search. A gap, in line 10, is any stretch long enough for the
reader to have let an idea go. A new section, a long example, or about a page
of other material would each count as a gap.

**Say enough**

11. [Say how ideas connect.](#practice-11-say-how-ideas-connect)
12. [Spend your words on what is new, and do not cut words only to be brief.](#practice-12-spend-your-words-on-what-is-new-and-do-not-cut-words-only-to-be-brief)
13. [Show a worked example.](#practice-13-show-a-worked-example)
14. [Let a figure show the structure, and let its text say what to notice.](#practice-14-let-a-figure-show-the-structure-and-let-its-text-say-what-to-notice)

*Why these work:* think of words as a budget, and spend them where they buy the
most understanding. A reader who is new to a topic depends on connections that
are stated explicitly, and the shortest possible phrasing removes exactly those
connections. Practice 14 explains how a figure and the surrounding text can
share the work without repeating each other.

## 2. The idea behind the checklist

Four findings explain most of the practices. Three of them describe what it is
like to be a reader who is encountering new ideas, and the fourth describes a
blind spot that every writer has. Knowing the four findings makes the checklist
easier to remember, because each practice follows from at least one of them.

Two terms are used from here on. A *novice* reader is someone who knows little
about the topic of the document, and an *expert* reader is someone who already
knows it well. Both words describe knowledge of that one topic and say nothing
about intelligence or reading ability.

### 2.1 Finding 1: a reader can hold about four new things at a time

Experiments have shown that people have a small mental workspace, called
*working memory*, which holds whatever they are actively thinking about. In
carefully controlled tests with lists of simple items, young adults could hold
only three to five items in working memory at once. [3]

### 2.2 Finding 2: a familiar idea takes one place, and a new idea takes several

Working memory does not count words. It counts units, and a unit can be large
or small. An idea that you have encountered many times behaves as a single
unit, however much it contains, and researchers call such a unit a *chunk*.
With repeated exposure, the parts of an idea fuse together until the idea
becomes something that you "just know". [1][4]

An idea that is unfamiliar to the reader has not fused yet, so the reader must
hold its parts individually. The figure below shows an example of the
difference between a writer's mental model and the way a novice reader might be
trying to hold the same idea. Notice the count under each side.

```
  What the writer holds            What the reader holds
  ---------------------            ---------------------
  [ "snapshot" ]                   [ a copy ]  [ of the database ]
  a term of art the writer         [ made each night ]  [ kept a week ]
  already knows

  1 chunk                          4 items
```

A single word from the writer has filled the novice reader's working memory,
and a second unfamiliar term in the same sentence would push something out.

### 2.3 Finding 3: a reader understands a new thing by connecting it to a known thing

When a reader encounters a new fact, they look back for something that the fact
can attach to. If the text supplied that anchor a moment ago, the connection is
quick. If no anchor is available, the reader has to infer what the connection
is, and measurements of reading time show that the inference slows them down.
[9]

### 2.4 Finding 4: the curse of knowledge

This finding deserves the most attention, because it explains why the first
three are so difficult to act on.

> **Once you know something, you cannot easily imagine not knowing it.**
> Researchers call this the *curse of knowledge*.

The name comes from a 1989 study by three economists, Colin Camerer, George
Loewenstein and Martin Weber. Participants were given a fact and were then
asked to predict the judgments of other people who had not been given it. Their
predictions were consistently pulled toward the fact that they knew. They were
paid for accuracy and the pull remained, and feedback on their results did not
remove it either. [14]

For a writer, the consequence is uncomfortable. Your own draft will always seem
clearer to you than it really is, because you supply the missing pieces without
noticing that they are missing. The term that feels ordinary to you is new to
your reader, and the step that you omitted as obvious is the step where your
reader stops.

A familiar illustration is giving directions in your home town. You say "turn
left where the bakery used to be", and the instruction is complete for you and
useless for a visitor. Nothing about the sentence felt incomplete as you said
it, and that feeling of completeness is the curse at work.

Effort alone does not solve the problem, because its cause is not carelessness.
The practices in the first group of the checklist are the defences against it.
You write down what the reader knows, so that you are not relying on your own
sense of what is obvious. You also ask a fresh reader to find the gaps that you
cannot see.

### 2.5 What information theory adds

Information theory is the study of how messages carry information, and it
explains why a short text is not necessarily a clear one.

Much of written English can be predicted from what came before. The engineer
Claude Shannon measured this property in 1951 and estimated that roughly three
quarters of the letters in ordinary text are predictable. This predictable
share is called *redundancy*. Redundancy is not waste, because it allows a
reader to recover when a word is missed or misread. [16]

It follows that a writer who reduces a text to its shortest form removes some
of what protects the reader. No study in the reference list tested that
conclusion on readers, so it is a reasoned step and not a measured result.
Practice 12 rests on this conclusion, and Appendix B explains the underlying
studies for a reader who wants to learn more.

### 2.6 What research on language models adds

A language model is a program that produces text, such as a chat assistant. Many
documents are now drafted with the help of a language model. A writer may
therefore reasonably ask whether research on how these programs process language
offers any advice about writing for people. Three studies of that kind are in
the reference list, and the short answer is that they do not yield a writing
practice. They are interesting in their own right, and Appendix B describes what
they found. [20][21][22]

One aside may prevent a confusion. A language model reads text in pieces called
*tokens*, and a common rule of thumb says that one token is about three
quarters of an English word. That figure is an approximation and does not come
from the reference list. It is also unrelated to Shannon's three quarters,
which measures how predictable letters are, so the two numbers match only by
coincidence.

## 3. The practices

Each practice from the checklist above is described here in full, and each
description has the same four parts.

- **Do** says what to do.
- **Check** is a test that a second person can apply to the draft.
- **Example** shows a weak version and a better one.
- **Why** gives the research, and opens with a label for the kind of evidence.

The four labels are listed below, and Appendix A says more about each one.

- *Tested on readers:* a study measured people reading or hearing text.
- *Tested in teaching:* a study measured people learning from lessons.
- *Tested on memory:* a study measured memory for simple items.
- *Reasoned:* the practice follows from a finding, but no study tested it.

The examples all share one topic, so that you only have to learn it once. The
topic is a team that keeps backup copies of its database, where a database is
the store of a program's data.

### Practice 1: Pick one reader and write down what they know

**Do.** Before you write, name one reader. Write a short note containing two
lists: what this reader already knows about the topic, and what they do not
know. Keep the note beside the draft and consult it while you work.

**Check.** The note exists and names one reader. Every term on its "does not
know" list is explained in the draft.

**Example.** A note made before writing:

> Reader: a new member of the team. Knows: how to use our program. Does not
> know: what a backup is, where ours are kept, or who checks them.

**Why.** Evidence: tested on readers. The right amount of explanation depends
on the reader. In a 1996 study led by the psychologist Danielle McNamara, 56
students aged 10 to 15 read a text about heart disease in one of four versions.
The full version stated the connections between its ideas explicitly, while the
sparse version omitted them and was about a third shorter. [11]

Novice readers, who knew little about the heart, did better with the full
version. They remembered less of the sparse version, and reading it changed
their understanding of the topic less. [11]

Expert readers showed a divided result. On questions about individual facts,
they also did slightly better with the full version, although that difference
was not statistically reliable. On questions that required two ideas to be
combined, or a problem to be solved, they did better with the sparse version.
The authors' explanation is that the gaps forced these students to draw on what
they already knew. [11]

A similar reversal appears across many kinds of teaching material, where
assistance that benefits a novice can hold back an expert. Researchers call it
the *expertise reversal effect*. [8]

No version of a text is therefore best for everyone, and a version can only be
best for a particular reader. The study compared versions of a text. It did not
test the written note, which is a reasoned step from the finding.

### Practice 2: When readers differ, write for the one who knows less

**Do.** Include everything that the novice reader will need. Put background
material in a block of its own, with a label that tells the expert reader that
they can skip it.

**Check.** A novice reader can follow the draft when they read every block. An
expert reader can follow it when they skip the labelled blocks. Each label says
who the block is for.

**Example.** A label that lets a reader skip:

> **New to backups? Read this first.** A backup is a copy of our data, kept in
> a second place. If the first copy is lost, we use the second one.

**Why.** Evidence: tested on readers, and reasoned for the label. The two
possible mistakes do not cost the same. A novice reader often cannot fill a gap
at all, whereas an expert reader can skip a block, provided that a label shows
them where it is.

A blunt form of this advice is to write as though for a small child who knows
nothing. The research supports a milder form, because excessive explanation has
a cost of its own. Text that repeats what a person already knows is difficult
to ignore. In the heart-disease study from practice 1, expert readers answered
the deeper questions less well after reading the full version. [8][11]

A later study suggests that this cost is narrow. In 2007, Tenaha O'Reilly and
Danielle McNamara gave 143 college students either a full version or a sparse
version of a text about cell division. They also tested each student's general
reading ability. Among the expert readers, only those with weaker general
reading ability did better with the sparse version. Those with stronger reading
ability did better with the full version. [12]

That study used a single text, as its authors acknowledge. They recommend
writing a text to fit what its readers already know. No study in the reference
list tested labels, so the label is a reasoned step. [12]

### Practice 3: Ask someone who was not there to read the draft

**Do.** Give the draft to a person who took no part in the work. This guide
calls that person a *cold reader*. Ask the cold reader to mark each place where
they stopped, guessed or read twice. Then repair the page itself, and resist
the urge to explain the gap to them in person, because your later readers will
not have you beside them.

**Check.** A copy with the cold reader's marks exists. Each mark has a matching
change in the draft.

**Example.** A cold reader's mark, and the fix:

> Mark: "The second paragraph says 'the vault'. I do not know what that is."
>
> Fix: "We keep the copies in a second building, which we call the vault."

**Why.** Evidence: reasoned. The curse of knowledge, described in section
2.4, does not yield to effort. In the study that named
it, people who knew a fact could not set it aside when they predicted what
others would think. Being paid for accuracy and being shown their results made
no difference. [14]

That study concerned predictions of company earnings and not writing, so
applying it to writers is a reasoned step.

A second source explains why the gaps matter more on a page than in
conversation. The psychologists Herbert Clark and Susan Brennan observed that a
listener can interrupt and ask, whereas a reader cannot. In a letter or an
email, a misunderstanding is slow and costly to repair, so the writer has to
find the problems before sending. [13]

In the dexiotites project, the skill in `skills/dex-cold-read` performs this
job by giving the page to a program that has seen nothing else.

### Practice 4: Say the topic and the main point first

**Do.** Open the document by stating what it is about and what its main point
is. Do the same at the top of each section, and give each one a title that
names its topic.

**Check.** Read only the title and the first two sentences of the document. You
can say what it is about and what it claims. The same test works on each
section.

**Example.**

> Before: Copy it every night. Keep seven. Open one each month to check it.
>
> After: **Backups.** We copy the database every night and keep the last seven
> copies. Each month we open one copy to check that it works.

**Why.** Evidence: tested on readers. A topic helps most when it comes first.
In 1972, the psychologists John Bransford and Marcia Johnson reported four
studies in which people listened to a passage that was difficult to follow
without knowing its subject. Some listeners were told the topic before the
passage, some afterwards, and some not at all. [10]

In one of the studies, the passage described washing clothes without ever
naming the activity. Listeners who were told the topic first recalled about 6
of its 18 ideas. Listeners who were told the topic afterwards recalled fewer
than 3, which was no better than those who were never told. [10]

The passages were deliberately written to be vague, and people heard them once
instead of reading them, so the effect on ordinary text is probably smaller.
The studies also tested whole passages. Applying the same rule to each section
of a document is a reasoned step.

### Practice 5: Start each sentence with the known and end with the new

**Do.** Begin a sentence with something the reader has already encountered, and
put the new fact at the end.

**Check.** The first few words of each sentence point to something earlier on
the page, or to something on the "knows" list from practice 1.

**Example.**

> Before: A snapshot is what the nightly job makes. Seven of them are kept.
>
> After: A program copies the database every night. We call each copy a
> snapshot. We keep seven snapshots.

**Why.** Evidence: tested on readers. This practice follows directly from
Finding 3, in section 2.3. The psychologists Herbert Clark and Susan Haviland
proposed that a reader divides each sentence into a known part and a new part.
The reader searches memory for the known part and then attaches the new part to
it. Speakers and listeners both expect sentences to work this way, and Clark and
Haviland called the shared expectation the *given-new contract*. [9]

When the known part is missing, the reader must construct a connection, and
constructing it takes time. One experiment timed people as they read a sentence
saying that the beer was warm. When the previous sentence had mentioned the
beer, they took about 0.84 seconds. When the previous sentence had mentioned
only picnic supplies, they took about 1.02 seconds, because they first had to
infer that the beer was among the supplies. [9]

### Practice 6: Teach the parts before the whole

**Do.** When an idea has several parts that work together, explain each part
separately first. Then show how the parts connect.

**Check.** No sentence brings in two new parts at once. Each new part has a
sentence of its own before another new part depends on it.

**Example.**

> Before: The nightly job writes a snapshot to the vault, where the checker
> reads it back and compares it with the live database.
>
> After: Four things work together. The nightly job is a program that runs
> every night. A snapshot is a copy of the database. The vault is the second
> building, where we keep snapshots. The checker is a program that tests a
> snapshot.
>
> Each night, the nightly job makes a snapshot and writes it to the vault.
> Then the checker reads the snapshot back and compares it with the live
> database.

**Why.** Evidence: tested in teaching. Parts that must be considered together
fill working memory quickly, as Finding 1 and Finding 2, in sections 2.1 and
2.2, would predict. In
teaching studies reviewed by the psychologist John Sweller and his colleagues,
novice learners learned more when they studied the parts separately before they
studied the whole. Expert learners showed no gain, which is the expertise
reversal effect from practice 1 appearing again. [7][8]

### Practice 7: Bring in no more than four new things in a paragraph

**Do.** Count the new things in each paragraph, where a new thing is a term or
a name that this reader has not encountered. If you count more than four, split
the paragraph. Alternatively, combine some of the new things under one name
first, as practice 8 describes.

**Check.** Count the terms and names in each paragraph that the page has not
used before and that are not on the "knows" list from practice 1. No paragraph
has more than four.

**Example.**

> Before: The nightly job writes a snapshot to the vault, and the checker pages
> the person on call when a snapshot is past its keep-by date.
>
> After: The nightly job writes a snapshot to the vault. The vault is the
> second building, where we keep snapshots.
>
> The checker is a program that tests each snapshot. When a snapshot is older
> than a week, the checker sends a message to the person on call.

**Why.** Evidence: tested on memory. The number four comes from the
psychologist Nelson Cowan, who reviewed many experiments and concluded that
working memory holds three to five chunks in young adults. An older and more
famous estimate of seven came from George Miller in 1956, and Miller himself
suspected that his seven was partly a coincidence. [1][2][3]

The count depends on the reader, because a familiar pattern is a single chunk.
In a well-known experiment by William Chase and Herbert Simon, three chess
players looked for five seconds at a board taken from a real game. The master
replaced about 16 pieces correctly, and the beginner about 4. When the pieces
were arranged at random, the master's advantage disappeared. [4]

The master's memory was therefore no larger than the beginner's. The master
perceived several pieces as one familiar pattern, and each pattern occupied a
single place in working memory.

These experiments used lists and chess boards, not prose. Counting four new
things in a paragraph is this guide's rule of thumb, and no study tested it.

### Practice 8: Give a new idea a name, then use that name consistently

**Do.** After you explain a new idea, give it a short name. Use that exact name
every time the idea returns, and do not vary it for the sake of style.

**Check.** List the ideas that the draft names. Each idea has one name, and no
other word in the draft stands for it.

**Example.**

> Before: The nightly copy is kept for a week. Each dump is checked. An image
> that fails the check is flagged.
>
> After: The nightly copy is called a snapshot. Each snapshot is kept for a
> week and checked. A snapshot that fails the check is flagged.

**Why.** Evidence: tested on memory for the name, and reasoned for using it
consistently. A name converts many parts into one chunk. In a small experiment
that George Miller described, people learned to rename each group of three
digits as a single digit. A string of 18 digits became a string of 6, and they
could then remember more of the original string. [1]

Using one name consistently is a reasoned step from the given-new contract in
practice 5. Each time a thing is mentioned, the reader looks back for exactly
one earlier thing that the mention could refer to. A second name therefore
looks like a second thing, and the reader spends effort deciding whether it is
one. [9]

### Practice 9: Explain a term in the place where you use it

**Do.** Explain a new term in the same sentence, or in the next one. Do not
send the reader to a glossary, another page or a link before they can follow
the text. A link is for a reader who wants to verify a claim or read further.

**Check.** Read the draft without opening any link or glossary. Each new term
is explained within one sentence of its first use.

**Example.**

> Before: Restore from the vault. See the glossary.
>
> After: Restore from the vault, which is the second building, where we keep
> snapshots.

**Why.** Evidence: tested in teaching, and tested on readers for links. When
two pieces of text make sense only together, the reader has to hold one piece
in working memory while locating the other. Teaching studies call this problem
*split attention*, and they find that learners do better when the two pieces
are placed side by side. [7]

Links carry a cost of their own. Two researchers, DeStefano and LeFevre,
reviewed the studies on reading text that contains links. They found that the
additional decisions which links demand tend to impair reading. The harm fell
mostly on readers with a small working memory and on novice readers. [15]

### Practice 10: Bring back what the reader needs after a gap

**Do.** When a term or a fact returns after a gap, restate in a few words what
it is. A gap is any stretch long enough for the reader to have let the idea go:
a new section, a long example, or about a page of other material.

**Check.** Take each term or fact that was explained in an earlier section.
Where a later section first uses it, a short reminder is present.

**Example.**

> Before: Section 5 opens: "Check the vault first."
>
> After: Section 5 opens: "Check the vault first. The vault is the second
> building, where we keep snapshots."

**Why.** Evidence: reasoned. To follow an argument, a reader may need to hold
an earlier point until it joins a later one. Nelson Cowan notes that a reader
who loses the earlier point understands less, or has to go back and read again.
[3]

One theory, from the psychologists Anders Ericsson and Walter Kintsch, proposes
that readers keep earlier text within reach by means of cues. A cue is a small
hint that brings a memory back. After an interruption, the reader needs
additional time to rebuild those cues. [5]

A reminder hands the reader a ready-made cue. That conclusion is a reasoned
step, because no study in the reference list tested reminders directly.

### Practice 11: Say how ideas connect

**Do.** State the connection between two facts explicitly instead of leaving
the reader to infer it. Use words such as *because*, *so*, *but*, *then* and
*for example*. Repeat the noun in place of *it*, *this* or *that* whenever the
reader could choose the wrong referent.

**Check.** Read each paragraph. For each sentence, you can say why it follows
the one before it. Where you cannot, a connecting word or a repeated noun is
missing.

**Example.**

> Before: The disk was full. The backup failed. Tuesday is gone.
>
> After: The backup failed because the disk was full. So we have no snapshot
> from Tuesday.

**Why.** Evidence: tested on readers. In the two studies described under
practices 1 and 2, the researchers constructed the full version of each text by
doing the things this practice lists. They replaced pronouns with nouns, and
they added connecting words, headings and sentences that state the theme. The
degree to which the parts of a text are explicitly connected is called its
*cohesion*. [11][12]

Novice readers benefited from the full version. In the 2007 study, on questions
that required two ideas to be combined, novice readers answered about twice as
many correctly. [12]

A missing connection costs time even between two simple sentences, as the beer
experiment in practice 5 demonstrates. [9]

### Practice 12: Spend your words on what is new, and do not cut words only to be brief

**Do.** Write complete sentences. Give a new or surprising idea more words than
a step the reader already expects. Think of words as a budget: the aim is not
to spend as few as possible, but to spend them where they buy the most
understanding.

The opposite habit is to *compress* a text, which means removing the small
words and leaving only the main ones. Do not use an arrow in place of a verb, a
sentence with no verb, or three or more nouns in a row.

**Check.** The running text has no arrows, no sentences without a verb, and no
run of three or more nouns. Labelled records and lists of references are
exempt.

**Example.**

> Before: Restore: pull snapshot -> verify hash -> swap.
>
> After: To restore, first copy the snapshot back from the vault. Next, check
> that the copy is complete. The check compares a short code, called a hash,
> with the code saved when the snapshot was made. If the two codes match, swap
> the copy in for the live database.

**Why.** Evidence: reasoned. People naturally add words where a listener needs
them. The linguist Florian Jaeger examined 6,716 recorded sentences in which
the speaker could either say the word *that* or omit it. Speakers included it
more often when the following part of the sentence was difficult to predict.
[19]

Jaeger and his colleague Roger Levy concluded that speakers distribute
information evenly across their words, so that no stretch of speech carries too
much at once. [18][19]

English as a whole has the same safety margin. As section 2.5 explained, roughly
three quarters of ordinary text is redundancy, and redundancy allows a reader to
recover from a slip. [16]

None of these studies tested readers who were given compressed text. The step
from the studies to this practice is therefore a reasoned one.

### Practice 13: Show a worked example

**Do.** After you state a rule or a method, show one complete case from
beginning to end, using real values.

**Check.** Each rule or method in the draft is followed by one complete case,
with values filled in.

**Example.**

> Before: Name each snapshot with its date.
>
> After: Name each snapshot with its date, in the order year, month, day. For
> example, the snapshot made on 5 March 2026 is named `snap-2026-03-05`.

**Why.** Evidence: tested in teaching. Novice learners learn more from studying
a solved problem than from solving the same problem unaided. Teaching studies
call this the *worked example effect*. For expert learners the benefit fades,
which is the expertise reversal effect once more. [7][8]

The studies compared solved problems with unsolved ones. They did not test an
example added to a passage of prose, so that application is a reasoned step.

### Practice 14: Let a figure show the structure, and let its text say what to notice

**Do.** A figure and its text have different jobs. The figure shows how things
are arranged or connected, which is difficult to express in words. The text
tells the reader what to look for in the figure. Begin by asking whether the
figure can be understood without any text.

- If it cannot, put the words on the figure, next to the parts they describe.
- If it can, do not describe the figure again in the text. Use the text only to
  point at what matters.

**Check.** No paragraph restates what a figure already shows. Every label sits
on or beside the part that it names. The text near each figure says what to
look for.

**Example.** The figure in section 2.2 carries
its labels on it, and the sentence before it says only what to notice.

> Before: A diagram of the backup system, followed by a paragraph that lists
> every box and arrow in the diagram.
>
> After: The same diagram with a label on each box, followed by one sentence:
> "Notice that the checker reads from the vault, not from the live database."

**Why.** Evidence: tested in teaching. Two results from teaching studies apply
here. The first is split attention, described in practice 9. When a diagram and
its text make sense only together, learners do better with the text placed on
the diagram. [7]

The second result covers the opposite case. When the text merely repeats the
diagram, learners do better with the diagram alone, because otherwise they
spend effort confirming that the two say the same thing. [7]

## Appendix A: Why these practices

This appendix explains how the practices were chosen and how strong the
evidence is for each one. It also says what was left out, and where the work
behind the guide is weak.

### A.1 How the sources were found

The sources were not found by a systematic search of the research. The list
began as a set of well-known papers on memory and reading that came up in a
conversation. Each paper was then looked up so that its details could be
checked. One more paper, source 12, was added because another source pointed to
it. Sources 10, 11 and 12 were first known only from summaries and were later
read in full.

Evidence against the practices was not searched for. Source 12 is the one case
where a later study narrowed an earlier one. A reader should therefore treat
the list as a set of landmark papers and not as a survey of the field. Most of
the core studies were run between 1956 and 2007, and most of them tested
students.

### A.2 How a practice was chosen

A practice had to pass three tests.

1. A source in the list supports it, or it is a short reasoned step from one.
2. A writer can act on it without special tools.
3. A second person can check whether it was done.

Advice that is common but has no source in the list was left out. Section A.9
names the main cases.

### A.3 Why the guide has this form

- **Fourteen practices.** Fourteen passed the three tests. They are arranged in
  four groups so that no group has more than four members, in line with
  practice 7.
- **The order of the groups.** The reader comes first, because several later
  practices cannot be applied until the writer knows who the reader is.
- **Do, Check, Example, Why.** The Do and the Check make a practice usable as a
  checklist line. The Example follows practice 13, and the Why keeps the tie to
  research visible.
- **One running example.** The backup system is explained once and reused, so
  that later examples introduce few new things.
- **A short reason after each group of the checklist.** A practice with its
  reason attached reads as a conclusion, and a practice without one reads as an
  arbitrary rule.

### A.4 How strong the evidence is

Each practice carries one of four labels, and the label is repeated at the
start of its Why.

- **Tested on readers.** A study measured people reading or hearing text.
- **Tested in teaching.** A study measured people learning from lessons, such
  as diagrams and solved problems. Prose was not the thing tested.
- **Tested on memory.** A study measured memory for simple items, such as
  digits or chess pieces.
- **Reasoned.** The practice follows from a finding, but no study in the list
  tested the practice itself.

### A.5 The record for each practice

Each record gives the evidence label, the sources and the main limit. The
records are written as labelled notes for looking things up, not as running
text.

**1. Pick one reader and write down what they know.** Evidence: tested on
readers. Sources: McNamara and others [11], and Kalyuga and others [8]. Limits:
the study used one text and 56 students, and the note with two lists is a
reasoned step.

**2. When readers differ, write for the one who knows less.** Evidence: tested
on readers, and reasoned for the label. Sources: Kalyuga and others [8],
McNamara and others [11], and O'Reilly and McNamara [12]. Limit: source 12 used
a single text, and the two studies measured the cost to expert readers
in different ways.

**3. Ask someone who was not there to read the draft.** Evidence: reasoned.
Sources: Camerer and others [14], and Clark and Brennan [13]. Limits: source 14
tested people predicting company earnings. Source 13 sets books and other
one-way writing aside, so applying it to a document goes beyond the paper.

**4. Say the topic and the main point first.** Evidence: tested on readers.
Source: Bransford and Johnson [10]. Limits: the passages were written to be
vague, and people heard them and did not read them. In the first study the
help was a picture, not a topic.

**5. Start each sentence with the known and end with the new.** Evidence:
tested on readers. Source: Clark and Haviland [9]. Limit: the tests used pairs
of short sentences.

**6. Teach the parts before the whole.** Evidence: tested in teaching. Sources:
Sweller and others [7], and Kalyuga and others [8]. Limit: expert learners
showed no gain.

**7. Bring in no more than four new things in a paragraph.** Evidence: tested
on memory. Sources: Miller [1], Cowan [2][3], and Chase and Simon [4]. Limits:
the tests used lists and chess boards, and the chess study had three players.
The count of four in a paragraph is this guide's choice.

**8. Give a new idea a name, then use that name consistently.** Evidence:
tested on memory for the name, and reasoned for using it consistently. Sources:
Miller [1], and Clark and Haviland [9].

**9. Explain a term in the place where you use it.** Evidence: tested in
teaching, and tested on readers for links. Sources: Sweller and others [7], and
DeStefano and LeFevre [15]. Limit: only the abstract of source 15 was read.

**10. Bring back what the reader needs after a gap.** Evidence: reasoned.
Sources: Cowan [3], and Ericsson and Kintsch [5]. Limit: source 5 was read only
through another person's summary.

**11. Say how ideas connect.** Evidence: tested on readers. Sources: McNamara
and others [11], O'Reilly and McNamara [12], and Clark and Haviland [9]. Limit:
in source 12, novice readers gained on one kind of question and not on
the other.

**12. Spend your words on what is new, and do not cut words only to be brief.**
Evidence: reasoned. Sources: Shannon [16], Levy and Jaeger [18], and Jaeger
[19]. Limit: none of the three tested readers of compressed text.

**13. Show a worked example.** Evidence: tested in teaching. Sources: Sweller
and others [7], and Kalyuga and others [8]. Limits: the gain fades for expert
learners, and the studies did not test examples in prose.

**14. Let a figure show the structure, and let its text say what to notice.**
Evidence: tested in teaching. Source: Sweller and others [7]. Limit: source 8
reports that expert learners needed less text than novice learners.

### A.6 Where practices pull against each other

Practices 10, 11 and 12 all add words, and the research behind practices 1 and
2 says that added words can cost the expert reader.

The guide settles this tension in two ways. First, practice 1 decides: add
words for the reader you named, not for every possible reader. Second, practice
2 asks for labels, so that an expert reader can skip a block. Neither
answer has been tested.

The authors of source 11 name the same risk. They write that writers often
underestimate their readers, and that a text which spells out too much is
annoying and also stops readers from working on what it says. [11]

### A.7 Where this guide breaks its own practices

- **Practice 12.** The records above and the reference list use labelled
  fragments, such as "Evidence: reasoned." They are notes to look things up in,
  not text to read through.
- **Practice 9.** The paragraph for the dexiotites project in the
  introduction names
  files that it does not explain. It is labelled so that other readers can skip
  it.
- **Practice 3.** The guide has had two cold readers. The first was a program,
  and the guide was changed after its report. The second was a person, who
  commented on the opening sections in two rounds, and those comments shaped a
  rewrite of the whole guide. Nobody has yet cold-read the rewritten text from
  start to finish.

### A.8 What this guide adds to the project's rules

This section is for readers who work in the dexiotites project. The project's
rules in `instructions/WRITING.md` already cover much of the same ground, and
no practice here goes against a rule there. Four things are new.

- Practice 2 says which way to lean when readers differ, and why.
- Practice 6, teaching the parts before the whole, has no matching rule.
- Practice 13, the worked example, has no matching rule.
- Practice 14, on figures, has no matching rule.

This guide also gives sources for three rules that the project's file states
without one. They are the order of known and new, the reminder after a gap,
and the rule against compressed text.

### A.9 What was left out

Five things were left out on purpose.

- **A limit on sentence length.** No source in the list tested one. The
  project's rules set a limit of 30 words, taken from plain-language practice.
- **The reading grade as a practice.** A reading grade is a score worked out
  from the length of sentences and the length of words. No source in the list
  supports it as a measure of understanding, and one source counts against it.
  In that study, the full version scored more than a grade harder than the
  sparse version, because stating connections makes sentences longer. Yet the
  full version was the one that helped more groups of readers. Section A.10
  gives this guide's own score. [12]
- **Sparse text for the expert reader.** One study found that expert readers
  understand a text more deeply when they must fill gaps themselves. A later
  study found a gain from sparse text only among expert readers with weaker
  general reading ability. The finding is too narrow to turn into a practice of
  its own. [11][12]
- **Speech with pictures.** Teaching studies found that a spoken explanation
  with a picture can beat a written one. That result does not apply to a
  written document. [7]
- **Live talk.** In live talk, each side can check that the other understood.
  This guide is about documents, where the reader cannot answer. [13]

### A.10 Limits of this guide

Six limits apply to the guide as a whole.

- **Reading depth.** Most sources were read through a tool that returns parts
  of a page. Five sources were read only as an abstract or as another person's
  summary, or not at all. The reference list marks how each one was read.
- **Numbers.** Many figures in the guide come from those partial readings, and
  two sources are scans in which some numbers were hard to read. Check a figure
  against the full paper before you rely on it.
- **A gap in the evidence.** Most of the research on load measured students
  learning from lessons. Applying it to a report is a step that the studies did
  not test.
- **The novice reader gains the most.** In the studies read here, the gains went
  mostly to novices. For an expert reader, the gain is smaller, and for some
  practices it is zero.
- **The reading grade.** The guide was scored with the Flesch-Kincaid formula,
  which uses words per sentence and syllables per word. An earlier draft scored
  near grade 4, and its short sentences left connections unstated, which worked
  against practice 11. This version was rewritten in longer, connected
  sentences, and its main text now scores about grade 8. Two programs that count
  syllables differently gave results a grade apart, so treat the figure as
  rough. A score of this kind shows sentence and word length only. It does not
  show that the guide is understood.
- **No test of the guide itself.** Nobody has measured whether writers who use
  this checklist are understood better.

### A.11 Notes for a later version for agents

This guide is written for people. A later version may be given to a program
that writes documents, which this project calls an agent. The table below shows
who could run each Check and what the Check needs. A script, in the table, is a
small program that counts patterns in the text.

| Practice | Who can run the Check | What it needs |
|---|---|---|
| 1 | a second reader | the reader note |
| 2 | a second reader | the reader note |
| 3 | a cold reader | the page only |
| 4 | a cold reader | the page only |
| 5 | a second reader | the reader note |
| 6 | a second reader | the reader note |
| 7 | a script, in part | the "knows" list |
| 8 | a script, in part | a list of named ideas |
| 9 | a script, in part | patterns for pointers |
| 10 | a script, in part | a list of named ideas |
| 11 | a cold reader | the page only |
| 12 | a script | patterns for arrows and noun runs |
| 13 | a second reader | the page only |
| 14 | a second reader | the page and its figures |

Four things are still missing for that work, and this guide does not supply
them.

- **The reader note must come first.** Five Checks need it, and an agent cannot
  run them until someone says who the reader is. A default reader is not
  defined here.
- **Exact patterns.** The guide does not define the patterns for an arrow, a
  run of nouns or a pointer to a glossary. Headings, lists, tables, code and
  references need to be exempt.
- **Blocking or advice.** The guide does not say which Checks stop a document
  and which only advise. The evidence labels could set that order.
- **Which rule wins.** Where this guide and `instructions/WRITING.md` differ in
  wording, the project has not yet said which one an agent follows.

## Appendix B: Information theory and language models

This appendix fills in sections 2.5 and 2.6, which introduced information
theory and language models in a few sentences each. You do
not need either part to use the checklist. Both are here because the
topics are worth exploring for their own sake.

### B.1 How much of English is redundant

In 1951, the engineer Claude Shannon measured how predictable English is. His
method was a guessing game, in which a person saw the start of a passage and
guessed the next letter. When the guess was wrong, the person was told the
right letter and carried on. [16]

The unit of the measurement is the *bit*, which is the amount of information in
one choice between two equally likely answers. If all 26 letters were equally
likely, each letter would carry about 4.7 bits.

Shannon found that the real figure is far lower when a person can see the 100
letters that come before the one being guessed. His estimate was between 0.6
and 1.3 bits for each letter. He gave the redundancy of English as roughly 75
percent, and noted that it may be higher. [16]

Redundancy is what lets you read a note with a smudged word, or follow a voice
on a bad phone line. For further reading, Shannon's 1948 paper "A Mathematical
Theory of Communication" is the starting point of the whole field, and the 1951
paper cites it.

### B.2 Languages that pack more into a syllable are spoken more slowly

In 2019, a team led by the linguist Christophe Coupé recorded 170 people
reading aloud in 17 languages. For each language, the team measured how much
information each syllable carries and how many syllables people speak each
second. [17]

Languages differ a great deal on the first measure. A syllable of Basque
carries about 4.8 bits, and a syllable of Vietnamese about 8.0. However, the
languages with more bits in each syllable were spoken more slowly.

When the two measures were multiplied, the languages came out close together,
at about 39 bits each second. The authors read this result as a limit on people
and not on languages. Speech that packs too much into each second is hard to
produce and hard to follow. [17]

### B.3 Speakers spread information evenly

The same balance shows up inside single sentences. The amount of information in
a word depends on how expected the word is. A word that the listener could have
guessed carries little, and a surprising word carries a lot. This measure is
called *surprisal*.

Two studies, by Roger Levy and Florian Jaeger, looked at places where English
lets a speaker add or drop a small word such as *that*. Speakers added the word
more often just before a surprising stretch, which gives the listener a little
more time. The idea that speakers keep the flow of information even is called
*uniform information density*. [18][19]

### B.4 What this means for a writer

Taken together, the three results suggest that human language is tuned to the
limits of the person receiving it. Language carries redundancy, and speakers
slow down where the content is heavy. A writer who compresses a text works
against that tuning.

This conclusion is a reasoned step and not a tested one. The studies measured
speakers and samples of text. They did not measure readers who were given
compressed text.

### B.5 How language models handle language

Three studies describe how language models deal with different languages. None
of them leads to a writing practice, so this section is for interest only.

**Cost differs by language.** A language model reads text as small pieces
called *tokens*. A study led by Aleksandar Petrov counted the tokens needed for
the same text in many languages. Some languages needed far more tokens than
English did, up to 15 times as many. The authors trace the gap to the text that
was used to build the programs that cut text into tokens. [20]

**The middle of a model leans toward English.** A second study, led by Chris
Wendler, looked inside a family of language models named Llama-2. The
researchers gave the models the start of a sentence in another language and
watched how the models arrived at the next word. Partway through a model's
work, the right word could already be read out. At that point, the English form
of the word was more likely than its form in the language of the sentence. [21]

The authors conclude that the model's inner store of ideas lies closer to
English than to other languages. [21]

**Ideas are shared across languages.** A third study, led by Jack Lindsey at
Anthropic, traced the steps inside a language model named Claude 3.5 Haiku. It
asked for the opposite of "small" in English, French and Chinese. The same
inner parts handled the ideas of smallness and of opposites in all three
languages. The parts that were specific to one language sat where the text
comes in and where it goes out. [22]

That study also found that the model treated English as its default language
for output. The authors warn that their method shows only a part of what the
model does. [22]

## References

Each entry says how much of the source was read for this guide. An *abstract*
is the short summary that a paper prints at its top. The sources that could be
opened were read on 13 December 2026, through a tool that returns parts of a
page.

1. Miller, G. A. (1956). "The Magical Number Seven, Plus or Minus Two: Some
   Limits on Our Capacity for Processing Information." *Psychological Review*,
   63, 81–97.
   [Full text of Miller's paper](https://labs.la.utexas.edu/gilden/files/2016/04/MagicNumberSeven-Miller1956.pdf).
   Read: the full text.
2. Cowan, N. (2001). "The Magical Number 4 in Short-Term Memory: A
   Reconsideration of Mental Storage Capacity." *Behavioral and Brain
   Sciences*, 24(1), 87–114.
   [Full text of Cowan's 2001 paper](https://memory.psych.missouri.edu/assets/doc/articles/2001/cowan-bbs-2001.pdf).
   Read: the opening part of the main article. The comments by other
   researchers that follow it were not read.
3. Cowan, N. (2010). "The Magical Mystery Four: How Is Working Memory Capacity
   Limited, and Why?" *Current Directions in Psychological Science*, 19(1),
   51–57.
   [Full text of Cowan's 2010 paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC2864034).
   Read: the full text. This is the best first paper to read on the limit of
   four.
4. Chase, W. G., and Simon, H. A. (1973). "Perception in Chess." *Cognitive
   Psychology*, 4(1), 55–81.
   [The 1971 preprint of the chess paper](https://iiif.library.cmu.edu/file/Simon_box00005_fld00354_bdl0001_doc0001/Simon_box00005_fld00354_bdl0001_doc0001.pdf).
   Read: the full preprint. It is a scan, and some of its numbers were hard to
   read.
5. Ericsson, K. A., and Kintsch, W. (1995). "Long-Term Working Memory."
   *Psychological Review*, 102(2), 211–245. No free copy was found.
   [A summary of the paper by Jim Davies](https://www.jimdavies.org/summaries/ericsson1995.html).
   Read: that summary only.
6. Sweller, J. (1988). "Cognitive Load During Problem Solving: Effects on
   Learning." *Cognitive Science*, 12(2), 257–285.
   [The publisher's page for Sweller's paper](https://doi.org/10.1207/s15516709cog1202_4).
   Read: nothing, because the page could not be opened. No practice rests on
   it. It is listed for further reading, as the paper that source 7 names as
   the first full statement of its theory.
7. Sweller, J., van Merriënboer, J. J. G., and Paas, F. (2019). "Cognitive
   Architecture and Instructional Design: 20 Years Later." *Educational
   Psychology Review*, 31(2), 261–292.
   [Full text of the 2019 review](https://core.ac.uk/download/237588613.pdf).
   Read: about the first three quarters.
8. Kalyuga, S., Ayres, P., Chandler, P., and Sweller, J. (2003). "The Expertise
   Reversal Effect." *Educational Psychologist*, 38(1), 23–31.
   [Full text of the expertise reversal paper](https://scispace.com/pdf/the-expertise-reversal-effect-5y3mqyx7oo.pdf).
   Read: the full text.
9. Clark, H. H., and Haviland, S. E. (1977). "Comprehension and the Given-New
   Contract." In R. O. Freedle, editor, *Discourse Production and
   Comprehension*, pages 1–40. Ablex.
   [Full text of the given-new chapter](https://web.stanford.edu/~clark/1970s/Clark,%20H.H.%20_%20Haviland,%20S.E.%20_Comprehension%20and%20the%20given-new%20contract_%201977.pdf).
   Read: most of the chapter. The reading times it reports come from
   experiments by Haviland and Clark in 1974.
10. Bransford, J. D., and Johnson, M. K. (1972). "Contextual Prerequisites for
    Understanding: Some Investigations of Comprehension and Recall." *Journal
    of Verbal Learning and Verbal Behavior*, 11(6), 717–726. No free copy was
    found.
    [A record of the paper](https://www.scilit.net/publications/040ac601d25073bdd60cbd5b850f2931).
    Read: the full text, from a scanned copy.
11. McNamara, D. S., Kintsch, E., Songer, N. B., and Kintsch, W. (1996). "Are
    Good Texts Always Better? Interactions of Text Coherence, Background
    Knowledge, and Levels of Understanding in Learning From Text." *Cognition
    and Instruction*, 14(1), 1–43. No free copy was found.
    [The publisher's page for the paper](https://doi.org/10.1207/s1532690xci1401_1).
    Read: the full text, from a scanned copy. The numbers were read by a
    program from the scan, so check them against the paper.
12. O'Reilly, T., and McNamara, D. S. (2007). "Reversing the Reverse Cohesion
    Effect: Good Texts Can Be Better for Strategic, High-Knowledge Readers."
    *Discourse Processes*, 43(2), 121–152. No free copy was found.
    [The publisher's page for the paper](https://doi.org/10.1080/01638530709336895).
    Read: the full text, from a copy of the paper.
13. Clark, H. H., and Brennan, S. E. (1991). "Grounding in Communication." In
    L. B. Resnick, J. M. Levine and S. D. Teasley, editors, *Perspectives on
    Socially Shared Cognition*, pages 127–149. American Psychological
    Association.
    [Full text of the grounding chapter](https://web.stanford.edu/%7Eclark/1990s/Clark,%20H.H.%20_%20Brennan,%20S.E.%20_Grounding%20in%20communication_%201991.pdf).
    Read: the full text.
14. Camerer, C., Loewenstein, G., and Weber, M. (1989). "The Curse of Knowledge
    in Economic Settings: An Experimental Analysis." *Journal of Political
    Economy*, 97(5), 1232–1254.
    [Full text of the curse of knowledge paper](https://www.cmu.edu/dietrich/sds/docs/loewenstein/CurseknowledgeEconSet.pdf).
    Read: the full text. The values in its figures could not be read.
15. DeStefano, D., and LeFevre, J.-A. (2007). "Cognitive Load in Hypertext
    Reading: A Review." *Computers in Human Behavior*, 23(3), 1616–1641. No
    free copy was found.
    [A record of the review](https://www.scilit.net/publications/a372aed3fde1dfe774230115e4cf7d5f).
    Read: the abstract only, as an index page gives it.
16. Shannon, C. E. (1951). "Prediction and Entropy of Printed English." *Bell
    System Technical Journal*, 30(1), 50–64.
    [Full text of Shannon's paper](https://sites.socsci.uci.edu/~rfutrell/teaching/itl-davis/readings/shannon1951prediction.pdf).
    Read: the full text.
17. Coupé, C., Oh, Y. M., Dediu, D., and Pellegrino, F. (2019). "Different
    Languages, Similar Encoding Efficiency: Comparable Information Rates Across
    the Human Communicative Niche." *Science Advances*, 5(9), eaaw2594.
    [Full text of the study of 17 languages](https://pmc.ncbi.nlm.nih.gov/articles/PMC6984970).
    Read: nearly all of it.
18. Levy, R., and Jaeger, T. F. (2007). "Speakers Optimize Information Density
    Through Syntactic Reduction." In *Advances in Neural Information Processing
    Systems 19*, pages 849–856.
    [The paper's page, with a link to the full text](https://proceedings.neurips.cc/paper/2006/hash/c6a01432c8138d46ba39957a8250e027-Abstract.html).
    Read: the abstract only.
19. Jaeger, T. F. (2010). "Redundancy and Reduction: Speakers Manage Syntactic
    Information Density." *Cognitive Psychology*, 61, 23–62.
    [Full text of Jaeger's paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC2896231).
    Read: about the first two fifths, which hold the method and the main
    result. The count of 6,716 sentences comes from this paper.
20. Petrov, A., La Malfa, E., Torr, P. H. S., and Bibi, A. (2023). "Language
    Model Tokenizers Introduce Unfairness Between Languages." In *Advances in
    Neural Information Processing Systems 36*.
    [The paper on tokenizers](https://arxiv.org/abs/2305.15425).
    Read: most of it.
21. Wendler, C., Veselovsky, V., Monea, G., and West, R. (2024). "Do Llamas
    Work in English? On the Latent Language of Multilingual Transformers." In
    *Proceedings of the 62nd Annual Meeting of the Association for
    Computational Linguistics*, pages 15366–15394.
    [The paper on Llama-2](https://aclanthology.org/2024.acl-long.820).
    Read: the abstract only.
22. Lindsey, J., and others (2025). "On the Biology of a Large Language Model."
    Anthropic, Transformer Circuits Thread.
    [Full text of the study of Claude 3.5 Haiku](https://transformer-circuits.pub/2025/attribution-graphs/biology.html).
    Read: the first half, which holds the part on languages.
