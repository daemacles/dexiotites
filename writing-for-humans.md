<!-- [Jim] this is an example of how I'll put comments into this doc. Unless specicified, comments refer to the following paragraph or reasonable new-line break. Ellipsis etc. should be interpreted as "no comment" for the corresponding text range. -->

# Writing for Humans
<!-- [Jim] My comments here are written immediately as I read through the document. A comment might already be addressed by you later on, so my comments should be taken as feedback from a fresh reader that hasn't gone through the entire document; that a comment represents confusion or ambiguity at the point its made, and a goal of this document is to be as confusion free as possible during a straight through reading  -->

This guide is a checklist for writing about hard topics so that people can
follow you. It has 14 practices, and each one is tied to research on how people
read, remember and learn.

<!-- [Jim] reworded: The ties are not all equally strong: some are backed by data from studies and others are conclusion from findings. Each practice... -->
The ties are not all equally strong. For some practices, a study tested
something close to the practice. For others, the practice is a reasoned step
from a finding, and no study tested it. Each practice says which kind it is.

The guide is for anyone who writes for other people: a report, a guide, a long
message, or the file that introduces a project. You can use it in two ways.
Read the practices once to learn them. After that, run down the checklist
before you share a draft.

**Short on time?** Use practices 1, 4, 5 and 11. They have the strongest
evidence, because each was tested on people reading or hearing text.

**Working in the dexiotites project? Read this.** The project's own writing
rules are in the file `instructions/WRITING.md`. This guide does not replace
those rules. It gives the research behind them and adds a few practices, which
Appendix A lists. Other readers can skip this paragraph.

## The checklist

The checklist has four groups. Each line is the short form of one practice, and
its number leads to the full practice further down. The full practice has a
test, named **Check**, that tells you whether the line is done.
<!-- [Jim] added: "When guided to 'do something', actually do it: E.g. 'Pick one reader and write down what they know.' means actually imagine a reader, physically write down who they are, and the write out what you reasonably expect they'd know. This gives you a visual artifact to refer to and keep your goal in mind." -->

**Know your reader**

1. Pick one reader and write down what they know.
2. When readers differ, write for the one who knows less. <!-- [Jim] Or, as my mom put it, "Write as though you were writing for a 2-year old who doesn't know anything.  -->
3. Ask someone who was not there to read the draft. <!-- [Jim] Here and elsewhere, it helps to give the "why"; in this case someone who was not there is coming in fresh and doesn't share (all) your biases. Stating the "why" for these practices helps cement them as logical conclusions rather than arbitrary maxims. However, the "why" shouldn't drown the "what" in noise. It's a fine line to walk. I suggest: at the end of each group give evidence: a sentence or two about the "why", what each practice is targeting. -->

**Put things in order**

4. Say the topic and the main point first.
5. Start each sentence with the known and end with the new.
6. Teach the parts before the whole.

**Keep the load small**

Load is how much the reader must hold in mind at one time.

7. Bring in no more than four new things in a paragraph. <!-- [Jim] when there's a threshold number like "four new things" include a brief justification for that number in the group evidence, like "experiments by [*]" and/or "more than four will likely be forgotten -->
8. Give a new idea a name, then keep the name. <!-- [Jim] and use it consistently  -->
9. Explain a term in the place where you use it.
10. Bring back what the reader needs after a gap. <!-- [Jim] give an intuition of what constitutes a gap -->

**Say enough**

11. Say how ideas connect.
12. Spend words on what is new, and do not compress. <!-- [Jim] "compress" itself is a new word in this document in this context. reword "Spend words on what is new, don't try to come up with the shortest possible phrase for its own sake if you don't know where your reader is coming from. Think of words as your currency, you have a limited amount, so spend them where they buy the most." -- Analogies are strong grounding mechanisms -->
13. Show a worked example. 
14. Let a figure and its text do different jobs. <!-- [Jim] what jobs do they have? This practice is too succinct to stand on its own. Give a pointer to where this idea is explored in more depth.  -->

## The idea behind the checklist

<!-- [Jim] reworded: There are four findings that explain most of the practices. Three have to do with understanding what it means to be a reader of new ideas, and the fourth about a writer's role. Knowing them will make the checklist easier to remember. -->
Four findings explain most of the practices. Three are about the reader, and
the fourth is about the writer. Read them once, and the checklist will be
easier to remember.

<!-- [Jim] reworded: ...experiments have shown that you have what is called *working memory* which is pretty small. This is memory used for *new* concepts, ideas or situations that aren't part of your regular experience. Repeated exposure to an idea converts how the brain treats it from working memory to what you "just know". -->
**A reader can hold about four new things at a time.** The part of memory that
holds what you are thinking about right now is small, and it is called *working
memory*. In careful tests with lists of simple items, young adults held three
to five items in working memory. [3]

**An item can be large or small.** A familiar idea counts as one item, however
much is inside it. An item of this kind is called a *chunk*. An idea that is
new to the reader is not a chunk yet, so the reader must hold its parts one by
one. [1][4]

The figure below shows the result<!-- [Jim] ...shows an example of the difference between a writer's mental model and how a novice reader might be trying to understand it -->. Notice the count under each side.

```
  What the writer holds            What the reader holds
  ---------------------            ---------------------
  [ "snapshot" ]                   [ a copy ]  [ of the database ]
  *snapshot* is a term-of-art      [ made each night ]  [ kept a week ]

  1 chunk                          4 items
```

**A reader understands a new thing by connecting it to a known thing.** The
reader looks back for something that the new fact can attach to. When nothing
is there, the reader has to guess the connection, and guessing takes time. [9]

<!-- [Jim] The "curse of knowledge" is a concept that is worth making very clear. In my experience it is the cause of most miscommunication problems. It's worth spending more mental energy on than the paragraph here which doesn't significantly stand out from its surroundings. -->
**A writer cannot see their own gaps.** What you know, you cannot stop knowing,
so your draft seems clearer to you than it is. This is called the *curse of
knowledge*. [14]

### What information theory adds

Information theory is the study of how messages carry information. It explains
why a short text is not always a clear one.

<!-- [Jim] "the engineer" -> give an actual name so the reader can search and follow up if they're interested. Also add as an interesting aside that for LLMs, a token is often approximated at 0.75 of a word. -->
Much of written English can be guessed from what came before. The engineer who
first measured this put the share at roughly three quarters of the letters.
This guessable share is called *redundancy*. Redundancy is not waste, because
it lets a reader recover when a word is missed or misread. [16]

<!-- [Jim] "that is a reasoned step" - 'that' pronoun unclear -->
So a writer who compresses a text removes some of what protects the reader.
That is a reasoned step, not a tested one. Practice 12 comes from it, and
Appendix B explains the studies for a reader who wants to learn more.

### What research on language models adds

<!-- [Jim] "Much text is now drafted by one" out of context assertion. Why does the reader of this document care? much text of what? by one - which one? -->
A language model is a program that writes text, such as a chat assistant. Much
text is now drafted by one. Three studies of how language models handle
different languages are in the reference list. They are worth reading, but none
of them gives a writing practice. Appendix B says what they found. [20][21][22]

## The practices

<!-- [Jim] reworded: "Each practice from the checklist above..." - don't forget to keep referencese within this document consistently applied. As stated "Each practice" is a gap back to the pracitices above separated by information theory, LLM research, etc. -->
Each practice has the same four parts.

- **Do** says what to do.
- **Check** is a test that a second person can apply to the draft.
- **Example** shows a weak version and a better one.
- **Why** gives the research. It opens with a label for the kind of evidence.

The labels are these four. Appendix A says more about each.

- *Tested on readers:* a study measured people reading or hearing text.
- *Tested in teaching:* a study measured people learning from lessons.
- *Tested on memory:* a study measured memory for simple items.
- *Reasoned:* the practice follows from a finding, but no study tested it.

The examples share one topic: a team that keeps backup copies of its database.
A database is the store of a program's data.

### 1. Pick one reader and write down what they know

**Do.** Before you write, name one reader. Write a short note with two lists:
what this reader already knows about the topic, and what they do not know. Keep
the note with the draft.

**Check.** The note exists and names one reader. Every term on its "does not
know" list is explained in the draft.

**Example.** A note made before writing:

> Reader: a new member of the team. Knows: how to use our program. Does not
> know: what a backup is, where ours are kept, or who checks them.

**Why.** Evidence: tested on readers. The right amount of explanation depends
on the reader. In one study, 56 students aged 10 to 15 read a text about heart
disease in one of four versions. The full version spelled out the connections
between its ideas. The sparse version left them out, and it was about a third
shorter. [11]

Students who knew less about the heart did better with the full version. They
remembered less of the sparse version, and reading it changed their picture of
the topic less. [11]

Students who knew more showed a split result. On questions about single facts,
they too did a little better with the full version, though that difference was
not a reliable one. On questions that needed two ideas to be joined, or a
problem to be solved, they did better with the sparse version. The authors'
explanation is that the gaps made these students use what they knew. [11]

A similar switch appears across many kinds of teaching material, and it is
called the *expertise reversal effect*. [8]

So no version of a text is best for everyone. A version can only be best for a
given reader. The study tested versions of a text. It did not test the note,
which is a reasoned step.

### 2. When readers differ, write for the one who knows less

**Do.** Include everything that the reader who knows less will need. Put
background in a block with a label that tells the reader who knows more that
they can skip it.

**Check.** A reader who knows less can follow the draft when they read every
block. A reader who knows more can follow it when they skip the labelled
blocks. Each label says who the block is for.

**Example.** A label that lets a reader skip:

> **New to backups? Read this first.** A backup is a copy of our data, kept in
> a second place. If the first copy is lost, we use the second one.

**Why.** Evidence: tested on readers, and reasoned for the label. The two
mistakes do not cost the same. A reader who knows less often cannot fill a gap
at all. A reader who knows more can skip a block, if a label shows them where it
is.

Without a label, the reader who knows more also pays. Text that repeats what a
person knows is hard to ignore. In the heart-disease study of practice 1,
students who knew more answered the deeper questions less well after the full
version. Its authors warn that writing which spells out too much keeps readers
from thinking for themselves. [8][11]

A later study suggests that this cost is narrow. It gave 143 college students a
full version or a sparse version of a text about how cells divide. It also
tested how well each student read in general. Among the students who knew more,
only the weaker readers did better with the sparse version. The stronger
readers did better with the full version. [12]

That study used a single text, as its authors point out. They advise writing a
text to fit what its readers already know. [12]

No study in the list tested labels. The label is a reasoned step.

### 3. Ask someone who was not there to read the draft

**Do.** Give the draft to a person who took no part in the work. This guide
calls that person a *cold reader*. Ask the cold reader to mark each place where
they stopped, guessed or read twice. Then fix the page. Do not explain the gap
to them in person.

**Check.** A copy with the cold reader's marks exists. Each mark has a matching
change in the draft.

**Example.** A cold reader's mark, and the fix:

> Mark: "The second paragraph says 'the vault'. I do not know what that is."
>
> Fix: "We keep the copies in a second building, which we call the vault."

**Why.** Evidence: reasoned. The curse of knowledge does not yield to effort. In
one set of tests, people who knew a fact had to predict what other people, who
did not know the fact, would guess. Their predictions leaned toward the fact
they knew. They were paid for accuracy, and the lean remained. Telling them
their results did not remove it either. [14]

That study was about predicting company earnings, not about writing. So the
step to writers is a reasoned one.

A second source explains why the gaps matter more on a page. A listener can
stop you and ask, but a reader cannot. In a letter or an email, a
misunderstanding is slow and costly to repair, so the writer has to find the
problems before sending. [13]

In the dexiotites project, the skill in `skills/dex-cold-read` does this job.
It gives the page to a program that has seen nothing else.

### 4. Say the topic and the main point first

**Do.** Open the document with what it is about and what its main point is. Do
the same at the top of each section. Give each one a title that names its
topic.

**Check.** Read only the title and the first two sentences of the document.
You can say what it is about and what it claims. The same test works on each
section.

**Example.**

> Before: Copy it every night. Keep seven. Open one each month to check it.
>
> After: **Backups.** We copy the database every night and keep the last seven
> copies. Each month we open one copy to check that it works.

**Why.** Evidence: tested on readers. A topic helps most when it comes first. In
four studies, people heard a passage that was hard to follow without knowing
what it was about. Some were told the topic before the passage, some after it,
and some not at all. [10]

In one of the studies, the passage described washing clothes without naming it.
People who were told the topic first recalled about 6 of its 18 ideas. People
who were told the topic afterwards recalled fewer than 3. That was no better
than the people who were never told. [10]

The passages were written to be vague, and people heard them once and did not
read them. So expect a smaller effect on normal text. The studies tested whole
passages. Doing the same for each section is a reasoned step.

### 5. Start each sentence with the known and end with the new

**Do.** Begin a sentence with something the reader has already met. Put the new
fact at the end.

**Check.** The first few words of each sentence point to something earlier on
the page, or to something on the "knows" list of practice 1.

**Example.**

> Before: A snapshot is what the nightly job makes. Seven of them are kept.
>
> After: A program copies the database every night. We call each copy a
> snapshot. We keep seven snapshots.

**Why.** Evidence: tested on readers. A reader splits each sentence into a known
part and a new part. The reader searches memory for the known part and then
attaches the new part to it. Speakers and listeners both expect sentences to
work this way. Researchers call the shared habit the *given-new contract*. [9]

When the known part is missing, the reader must build a connection, and that
takes time. One test timed people as they read a sentence saying that the beer
was warm. When the sentence before it had named the beer, they took about 0.84
seconds. When the sentence before it had named only picnic supplies, they took
about 1.02 seconds. In the second case, readers had to work out that the beer
was among the supplies. [9]

### 6. Teach the parts before the whole

**Do.** When an idea has several parts that work together, explain each part
alone first. Then show how the parts connect.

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

**Why.** Evidence: tested in teaching. Parts that must be thought about together
fill working memory fast. In teaching studies, learners who knew less learned
more when they met the parts alone before they met the whole. Learners who knew
more showed no gain, which is the expertise reversal effect of practice 1 again.
[7][8]

### 7. Bring in no more than four new things in a paragraph

**Do.** Count the new things in each paragraph. A new thing is a term or a name
that this reader has not met. If you count more than four, split the paragraph.
You can also join some of the new things under one name first, as practice 8
describes.

**Check.** Count the terms and names in each paragraph that the page has not
used before and that are not on the "knows" list of practice 1. No paragraph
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

**Why.** Evidence: tested on memory. Working memory holds three to five chunks
in young adults. An older and better known estimate was seven. Its own author
suspected that the seven was partly a coincidence. [1][2][3]

The count depends on the reader, because a familiar pattern is one chunk. In a
well-known test, three chess players looked for five seconds at a board from a
real game. The master put about 16 pieces back in place, and the beginner about
4. With pieces placed at random, the master's lead was gone. [4]

So the master's memory was not larger. The master saw several pieces as one
chunk.

These tests used lists and chess boards, not prose. Counting four in a
paragraph is this guide's rule of thumb, and no study tested it.

### 8. Give a new idea a name, then keep the name

**Do.** After you explain a new idea, give it a short name. Use that exact name
every time the idea returns.

**Check.** List the ideas that the draft names. Each idea has one name, and no
other word in the draft stands for it.

**Example.**

> Before: The nightly copy is kept for a week. Each dump is checked. An image
> that fails the check is flagged.
>
> After: The nightly copy is called a snapshot. Each snapshot is kept for a
> week and checked. A snapshot that fails the check is flagged.

**Why.** Evidence: tested on memory for the name, and reasoned for keeping it. A
name turns many parts into one chunk. In one small test, people learned to
rename each group of three digits as a single digit. A string of 18 digits
became a string of 6, and they could hold more of them. [1]

Keeping one name is a reasoned step from the given-new contract of practice 5.
Each time a thing is mentioned, the reader looks back for exactly one earlier
thing that the mention can point to. So a second name looks like a second
thing. [9]

### 9. Explain a term in the place where you use it

**Do.** Explain a new term in the same sentence, or in the next one. Do not
send the reader to a glossary, another page or a link before they can follow
the text. A link is for a reader who wants to check a claim or read further.

**Check.** Read the draft without opening any link or glossary. Each new term
is explained within one sentence of its first use.

**Example.**

> Before: Restore from the vault. See the glossary.
>
> After: Restore from the vault, which is the second building, where we keep
> snapshots.

**Why.** Evidence: tested in teaching, and tested on readers for links. When two
pieces of text make sense only together, the reader has to hold one piece while
finding the other. Teaching studies call this *split attention*. Learners do
better when the two pieces sit side by side. [7]

Links have a cost of their own. A review of studies on text with links found
that the extra choices hurt reading. The harm fell mostly on readers with a
small working memory and on readers who knew less about the topic. [15]

### 10. Bring back what the reader needs after a gap

**Do.** When a term or a fact returns after a section or more, say again in a
few words what it is.

**Check.** Take each term or fact that was explained in an earlier section.
Where a later section first uses it, a short reminder is there.

**Example.**

> Before: Section 5 opens: "Check the vault first."
>
> After: Section 5 opens: "Check the vault first. The vault is the second
> building, where we keep snapshots."

**Why.** Evidence: reasoned. To follow an argument, a reader may need to hold an
earlier point until it joins the new one. A reader who loses the earlier point
understands less, or has to go back and read again. [3]

One theory says that readers keep earlier text within reach through cues. A cue
is a small hint that brings back a memory. After a break, the reader needs
extra time to rebuild those cues. [5]

A reminder hands the reader a cue. That is a reasoned step, because no study in
the list tested reminders.

### 11. Say how ideas connect

**Do.** State the connection between two facts. Use words such as *because*,
*so*, *but*, *then* and *for example*. Repeat the noun in place of *it* or
*this* when the reader could pick the wrong thing.

**Check.** Read each paragraph. For each sentence, you can say why it follows
the one before it. Where you cannot, a connecting word or a repeated noun is
missing.

**Example.**

> Before: The disk was full. The backup failed. Tuesday is gone.
>
> After: The backup failed because the disk was full. So we have no snapshot
> from Tuesday.

**Why.** Evidence: tested on readers. Researchers made the full version of a
text by doing the things this practice lists. They replaced pronouns with
nouns. They added connecting words, headings and sentences that state the
theme. How well the parts of a text are connected is called its *cohesion*.
[11][12]

Readers who knew less about the topic gained from the full version. In one
study, on questions that needed two ideas to be joined, they got about twice as
many answers right. [12]

A missing connection costs time even between two simple sentences, as the beer
test of practice 5 shows. [9]

### 12. Spend words on what is new, and do not compress

**Do.** Write whole sentences. Give a new or surprising idea more words than a
step the reader expects. To compress a text is to cut the small words and leave
only the main ones. Do not use an arrow in place of a verb, a sentence with no
verb, or three or more nouns in a row.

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

**Why.** Evidence: reasoned. People add words where the listener needs them. One
study looked at 6,716 recorded sentences in which the speaker could say the word
*that* or leave it out. Speakers said it more often when the next part of the
sentence was hard to predict. [19]

The studies' authors conclude that speakers spread information evenly over
their words, so that no stretch is too heavy. [18][19]

English as a whole has the same margin. Its redundancy is roughly three
quarters, and that redundancy lets a reader recover from a slip. [16]

None of these studies tested readers of compressed text. The step from them to
this practice is a reasoned one.

### 13. Show a worked example

**Do.** After you state a rule or a method, show one full case from start to
finish. Use real values.

**Check.** Each rule or method in the draft is followed by one complete case,
with values filled in.

**Example.**

> Before: Name each snapshot with its date.
>
> After: Name each snapshot with its date, in the order year, month, day. For
> example, the snapshot made on 5 March 2026 is named `snap-2026-03-05`.

**Why.** Evidence: tested in teaching. Learners who know less learn more from
studying a solved problem than from solving the same problem alone. Teaching
studies call this the *worked example effect*. For learners who know more, the
gain fades. [7][8]

The studies compared solved problems with unsolved ones. They did not test an
example added to prose, so that step is a reasoned one.

### 14. Let a figure and its text do different jobs

**Do.** Ask whether the figure can be understood alone.

- If it cannot, put the words on the figure, next to the parts they describe.
- If it can, do not repeat the figure in the text. Use the text to say what to
  look for.

**Check.** No paragraph restates what a figure already shows. Every label sits
on or beside the part that it names. The text near each figure says what to
look for.

**Example.** The figure near the top of this guide has its labels on it. The
sentence before it says only what to notice.

> Before: A diagram of the backup system, followed by a paragraph that lists
> every box and arrow in the diagram.
>
> After: The same diagram with a label on each box, followed by one sentence:
> "Notice that the checker reads from the vault, not from the live database."

**Why.** Evidence: tested in teaching. Two results apply here. The first is
split attention, from practice 9. When a diagram and its text make sense only
together, learners do better with the text placed on the diagram. [7]

The second result is the opposite case. When the text only repeats the diagram,
learners do better with the diagram alone, because they spend effort checking
that the two say the same thing. [7]

## Appendix A: Why these practices

This appendix explains how the practices were chosen and how strong the
evidence is for each one. It also says what was left out, and where the work
behind the guide is weak.

### How the sources were found

The sources were not found by a full search of the research. The list began as
well-known papers on memory and reading that came up in a conversation. Each
paper was then looked up and its details were checked. One more paper, source
12, was added because another source pointed to it. Sources 10, 11 and 12 were
first known only from summaries, and were later read in full from copies.

Evidence against the practices was not searched for. Source 12 is the one case
where a later study narrowed an earlier one. A reader should treat the list as
a set of landmark papers, not as a survey. Most of the core studies were run
between 1956 and 1996, and most of them tested students.

### How a practice was chosen

A practice had to pass three tests.

1. A source in the list supports it, or it is a short reasoned step from one.
2. A writer can act on it without special tools.
3. A second person can check whether it was done.

Advice that is common but has no source in the list was left out. The section
"What was left out" names the main cases.

### Why the guide has this form

- **Fourteen practices.** Fourteen passed the three tests. They are put in four
  groups so that no group has more than four, in line with practice 7.
- **The order of the groups.** The reader comes first, because several later
  practices need to know who the reader is.
- **Do, Check, Example, Why.** The Do and the Check make a practice usable as a
  checklist line. The Example follows practice 13. The Why keeps the tie to
  research.
- **One running example.** The backup system is explained once and reused, so
  later examples bring in few new things.
- **Short sentences.** The guide was written for a tenth-grade reader.

### How strong the evidence is

Each practice has one of four labels, and the label is repeated in its Why.

- **Tested on readers.** A study measured people reading or hearing text.
- **Tested in teaching.** A study measured people learning from lessons, such
  as diagrams and solved problems. Prose was not the thing tested.
- **Tested on memory.** A study measured memory for simple items, such as
  digits or chess pieces.
- **Reasoned.** The practice follows from a finding, but no study in the list
  tested the practice itself.

### The record for each practice

Each record gives the evidence label, the sources and the main limit.

**1. Pick one reader and write down what they know.** Evidence: tested on
readers. Sources: McNamara and others [11], and Kalyuga and others [8]. Limits:
the study used one text and 56 students, and the note with two lists is a
reasoned step.

**2. When readers differ, write for the one who knows less.** Evidence: tested
on readers, and reasoned for the label. Sources: Kalyuga and others [8],
McNamara and others [11], and O'Reilly and McNamara [12]. Limit: source 12 used
a single text, and the two studies measured the cost to readers who know more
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
Sweller and others [7], and Kalyuga and others [8]. Limit: learners who knew
more showed no gain.

**7. Bring in no more than four new things in a paragraph.** Evidence: tested
on memory. Sources: Miller [1], Cowan [2][3], and Chase and Simon [4]. Limits:
the tests used lists and chess boards, and the chess study had three players.
The count of four in a paragraph is this guide's choice.

**8. Give a new idea a name, then keep the name.** Evidence: tested on memory
for the name, and reasoned for keeping it. Sources: Miller [1], and Clark and
Haviland [9].

**9. Explain a term in the place where you use it.** Evidence: tested in
teaching, and tested on readers for links. Sources: Sweller and others [7], and
DeStefano and LeFevre [15]. Limit: only the abstract of source 15 was read.

**10. Bring back what the reader needs after a gap.** Evidence: reasoned.
Sources: Cowan [3], and Ericsson and Kintsch [5]. Limit: source 5 was read only
through another person's summary.

**11. Say how ideas connect.** Evidence: tested on readers. Sources: McNamara
and others [11], O'Reilly and McNamara [12], and Clark and Haviland [9]. Limit:
in source 12, readers who knew less gained on one kind of question and not on
the other.

**12. Spend words on what is new, and do not compress.** Evidence: reasoned.
Sources: Shannon [16], Levy and Jaeger [18], and Jaeger [19]. Limit: none of
the three tested readers of compressed text.

**13. Show a worked example.** Evidence: tested in teaching. Sources: Sweller
and others [7], and Kalyuga and others [8]. Limits: the gain fades for learners
who know more, and the studies did not test examples in prose.

**14. Let a figure and its text do different jobs.** Evidence: tested in
teaching. Source: Sweller and others [7]. Limit: source 8 reports that learners
who knew more needed less text than learners who knew less.

### Where practices pull against each other

Practices 10, 11 and 12 all add words. The research behind practices 1 and 2
says that added words cost the reader who knows more.

The guide settles this in two ways. First, practice 1 decides: add words for
the reader you named, not for every reader. Second, practice 2 asks for labels,
so that a reader who knows more can skip a block. Neither answer was tested.

The authors of source 11 name the same risk. They write that writers often
underestimate their readers. A text that spells out too much, they say, is
annoying, and it also stops readers from working on what it says. [11]

### Where this guide breaks its own practices

- **Practice 12.** The records above and the reference list use labelled
  fragments, such as "Evidence: reasoned." They are records to look things up
  in, not text to read through.
- **Practice 9.** The paragraph for the dexiotites project near the top names
  files that it does not explain. It is labelled so that other readers can skip
  it.
- **Practice 3.** The guide had one cold reader, and that reader was a program,
  not a person. The guide was changed after its report. No person at a
  tenth-grade level has read it.

### What this guide adds to the project's rules

This section is for readers who work in the dexiotites project. The project's
rules in `instructions/WRITING.md` already cover much of the same ground. No
practice here goes against a rule there. Four things are new.

- Practice 2 says which way to lean when readers differ, and why.
- Practice 6, teaching the parts before the whole, has no matching rule.
- Practice 13, the worked example, has no matching rule.
- Practice 14, on figures, has no matching rule.

This guide also gives sources for three rules that the project's file states
without one. They are the order of known and new, the reminder after a gap,
and the rule against compressed text.

### What was left out

Five things were left out on purpose.

- **A limit on sentence length.** No source in the list tested one. The
  project's rules set a limit of 30 words, taken from plain-language practice.
- **The reading grade as a practice.** A reading grade is a score worked out
  from the length of sentences and the length of words. No source in the list
  supports it as a measure of understanding, and one source counts against it.
  In that study, the full version scored more than a grade harder than the
  sparse version, because stating connections makes sentences longer. Yet the
  full version was the one that helped more groups of readers. The section on
  limits below gives this guide's score. [12]
- **Sparse text for the reader who knows more.** One study found that readers
  who know more understand a text more deeply when they must fill gaps
  themselves. A later study found a gain from sparse text only among weaker
  readers. The finding is too narrow to turn into a practice of its own.
  [11][12]
- **Speech with pictures.** Teaching studies found that a spoken explanation
  with a picture can beat a written one. That does not apply to a written
  document. [7]
- **Live talk.** In live talk, each side can check that the other understood.
  This guide is about documents, where the reader cannot answer. [13]

### Limits of this guide

Six limits apply to the guide as a whole.

- **Reading depth.** The sources were read through a tool that returns parts of
  a page. Five sources were read only as an abstract or as another person's
  summary, or not at all. The reference list marks how each one was read.
- **Numbers.** The figures in the guide come from those parts and summaries.
  One source is a scan in which some numbers were hard to read. Check a figure
  against the full paper before you rely on it.
- **A gap in the evidence.** Most of the research on load measured students
  learning from lessons. Applying it to a report is a step that the studies did
  not test.
- **The reader who knows less gains the most.** In the studies read here, the
  gains went mostly to people who knew less. For a reader who knows more, the
  gain is smaller, and for some practices it is zero.
- **The reading grade.** The guide was scored with the Flesch-Kincaid formula,
  which uses words per sentence and syllables per word. The text before the
  appendices scored below grade 6, against a target of grade 10 or below. A low
  score shows short sentences and short words. It does not show that the guide
  is understood. Short sentences can also hide connections, which works against
  practice 11.
- **No test of the guide itself.** Nobody has measured whether writers who use
  this checklist are understood better.

### Notes for a later version for agents

This guide is written for people. A later version may be given to a program
that writes documents, which this project calls an agent. The table shows who
could run each Check, and what the Check needs. A script is a small program
that counts patterns in the text.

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

- **The reader note must come first.** Five Checks need it. An agent cannot run
  them until someone says who the reader is. A default reader is not defined
  here.
- **Exact patterns.** The guide does not define the patterns for an arrow, a
  run of nouns or a pointer to a glossary. Headings, lists, tables, code and
  references need to be exempt.
- **Blocking or advice.** The guide does not say which Checks stop a document
  and which only advise. The evidence labels could set that order.
- **Which rule wins.** Where this guide and `instructions/WRITING.md` differ in
  wording, the project has not yet said which one an agent follows.

## Appendix B: Information theory and language models

This appendix fills in the two short sections on information theory and on
language models near the top of the guide. You do not need either part to use
the checklist. Both are here because the topics are worth exploring.

### How much of English is redundant

In 1951, the engineer Claude Shannon measured how predictable English is. His
method was a guessing game. A person saw the start of a passage and guessed the
next letter. When the guess was wrong, the person was told the right letter and
went on. [16]

The unit of the measurement is the *bit*. One bit is the amount of information
in one choice between two equally likely answers. If all 26 letters were
equally likely, each letter would carry about 4.7 bits.

Shannon found that the real figure is far lower when a person can see the 100
letters that come before. His estimate was between 0.6 and 1.3 bits for each
letter. He gave the redundancy of English as roughly 75 percent, and said it
may be higher. [16]

Redundancy is what lets you read a note with a smudged word, or follow a voice
on a bad phone line. For further reading, Shannon's paper of 1948 is the
starting point of the whole field. Its title is "A Mathematical Theory of
Communication", and the 1951 paper cites it.

### Languages that pack more are spoken more slowly

A study in 2019 recorded 170 people reading aloud in 17 languages. It measured
two things for each language. The first was how much information each syllable
carries. The second was how many syllables people speak each second. [17]

Languages differ a lot on the first measure. A syllable of Basque carries about
4.8 bits, and a syllable of Vietnamese about 8.0. But the languages with more
bits in a syllable were spoken more slowly.

When the two measures were multiplied, the languages came out close together,
at about 39 bits each second. The authors read this as a limit on people, not
on languages. Speech that packs too much into each second is hard to say and
hard to follow. [17]

### Speakers spread information evenly

The same balance shows up inside single sentences. The amount of information in
a word depends on how expected the word is. A word that the listener could
guess carries little, and a surprising word carries a lot. This measure is
called *surprisal*.

Two studies looked at places where English lets a speaker add or drop a small
word, such as *that*. Speakers added the word more often just before a
surprising stretch, which gives the listener a little more time. The idea that
speakers keep the flow of information even is called *uniform information
density*. [18][19]

### What this means for a writer

Together, the three results suggest that human language is tuned to the limits
of the person receiving it. It carries redundancy, and it slows down where the
content is heavy. A writer who compresses a text works against that tuning.

This is a reasoned step, not a tested one. The studies measured speakers and
samples of text. They did not measure readers who were given compressed text.

### How language models handle language

Three studies describe how language models deal with different languages. None
of them leads to a writing practice.

**Cost differs by language.** A language model reads text as small pieces
called *tokens*. One study counted the tokens needed for the same text in many
languages. Some languages needed far more tokens than English did, up to 15
times as many. The authors trace the gap to the text that was used to build the
programs that cut text into tokens. [20]

**The middle of a model leans toward English.** A second study looked inside a
family of language models named Llama-2. It gave them a start of a sentence in
another language and watched how they chose the next word. Partway through the
model's work, the right word could already be read out. At that point, the
English form of the word was more likely than the form in the language of the
sentence. [21]

The authors conclude that the model's inner store of ideas lies
closer to English than to other languages. [21]

**Ideas are shared across languages.** A third study traced the steps inside a
language model named Claude 3.5 Haiku. It asked for the opposite of "small" in
English, French and Chinese. The same inner parts handled the ideas of
smallness and of opposites in all three languages. The parts that were specific
to one language sat where the text comes in and where it goes out. [22]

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
