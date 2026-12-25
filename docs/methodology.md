# Methodology: how an answer is made

Solon does not know the answer. It counts what twelve AIs from rival companies pick, checks the
count in two more ways, and says so when they do not line up. The code is `src/solon/panel/`; the
numbers are in `config/gates.toml`, `config/weights_v1.toml` and `config/panel.toml`.

## 1. What is asked

**Who.** One company has one seat, filled by the model that is, in our judgement on 2026-12-22, the strongest it sells. The exact model
ids are in each record and in `config/panel.toml` (profile `twelve`).

**The choices.** From 2026-12-24, fixed before any question was asked with this rule, the choices
are the answers a listener expects: yes and no, or the two the question names. A third needs a real
example, must be clear from the question, and may not be a part of one side. The model that words
the question writes them, and a small model of another company, picked by the question id, checks
them by the same rule. If it objects to a third choice or to unclear or one-sided words, the writer
writes them again and the checker looks once more. If it still objects to a third choice, there are
two; if it still objects to the words, the writer's words stay. The checker may add up to 2
sub-questions. Mistral does not check choices: shown four third choices that were part of one side,
it accepted all four, where the three others refused each of them. The checkers are strict, not
proven good. We also gave them two questions where the third choice should have stayed:
independence, beside becoming a US state or staying a territory (Puerto Rico), and going on changing
the clocks, beside summer or winter time all year. Of the three checkers, two refused both third
choices and one refused one of them. So in practice there are nearly always two choices. Why the
rule changed: a third choice can split the people who say yes, so that the way we cut the choices
costs a side its majority. The three questions of 2026-12-23 were made the old way, which aimed for
three choices written by one model. Two of them have three choices and no ruling. In one, under-16s,
nobody picked the ban: 13 answers picked allowing accounts and 11 parental consent.

**Evidence.** Every call holds the same evidence pack and the same options; only their order differs
(see Order). An option beyond the two core ones that has fewer than 2 pieces of evidence is dropped
before the AIs are asked, and the record says why.

**Who prepares the evidence.** Small models of several companies search, screen, grade and summarise
it before any of the twelve AIs is asked.

For the three first records (asked before 2026-12-24) one small Claude model (Claude Haiku) alone
chose the outcomes to study and wrote every claim the evidence was tested against, and in two of the
three it also wrote the search queries and summarised the cases. Claude is one of the twelve. Those
records keep the evidence they were asked with.

From 2026-12-24 no company alone chooses which arguments are studied. A second
company can add searches but cannot remove any. What a study of an argument would measure, and the
words it is searched with, are still written by one model and checked by no second one.

**The arguments for each side come first.** Two AIs of two companies each name the arguments that the supporters
of every option make most, strongest first, without seeing each other's list. A third company's AI
says which are the same, and for each whether a study could show it true or false or whether it says what is
right. When it and the first AI disagree on that, the argument is searched. Code ranks them (first what one of the two calls the strongest, then what both
named) and keeps the same number for every option, three or two. An argument about what happens becomes a claim to look for in studies, in its own words. An
argument about what is right, such as freedom, privacy or equal treatment, is not searched, because no
study can settle it. The twelve AIs see it next to the others, marked as such. The record of a question
has both lists, which entries the third AI called the same and of which kind (`groups`: a1 is the
first entry of the first list, b1 of the second), and what was kept and why (`arguments`). Code does not notice a wrong match. An option without one argument that both
AIs named stops the question for a person. We made this change before any question was asked under it: the
earlier plan took only what can be measured, and so it missed the strongest argument of one side in three
of seven questions, each time one about freedom or rights. None of those seven had been asked. Earlier on
24 December we tried a rule that only counts arguments, at least two for and two against every option. It
brought filler, and nothing was asked under it. What the new way does not do: two AIs can forget the same argument, and equally many is not equally strong.
What they name is what they have read that people say, not a count of it. The order of the ranking rules is
our choice, made after we had looked at the lists for two questions, before any answer was asked; another
order can keep another third argument.

For the search queries one company writes and another checks, and code settles the rest:

| Step | What the checker does | The fixed rule |
|---|---|---|
| Search queries | Names what is missing or one-sided, for every option alike. | It can add, never remove. At most 6, first a direction an option lacks, then the options in turn, on top of the normal limit. |

**Both sides, always.** After the check every option must have a query in both directions. If not, the checker is asked again, then
a third company. The question stops before any of the twelve AIs is asked if a side is still missing, if
there are no two usable lists of arguments, or if no checker gives a usable reply on the queries.

**No country cases since 2026-12-25.** Until then the evidence also had a list of countries that had tried an option.
Those cases were short summaries by small models of studies already in the evidence, and we found mistakes
in them. The first three records keep theirs.

**Which studies stand under an argument.** Two AIs of two companies read every study and say for each argument
it is about whether it measured what the argument says. A third settles a split. Only those studies count:

- a study of something close (another size, age or place, or without a policy) counts one step lower;
- a study of another policy does not count, and a source that only argues or warns has measured nothing;
- a study that the evidence holds under several titles counts once (since 2026-12-25): a data deposit, a policy brief,
  a working paper. Code takes two papers as one study when the first author is the same and every content word of the
  shorter title, at least 3, is in the longer one. It keeps the best design, then the newest. One study of child benefit
  had counted three times. The rule compares words, so it can miss a version or, more rarely, join two real studies;
- each AI first writes what the argument says will happen, in the argument's own words, then what the study counted.
  Then it answers two questions. Is that the same thing, or one part of it? And was it under the conditions that the
  argument and the question name? Code makes the label from the answers: same, close or no. Another unit or index for
  the same thing is the same thing. A cause of it, a later result of it, or a result that only goes along with it (road
  deaths, for "catches drunk drivers") is another thing, so no;
- when one AI says that a result speaks for the argument and the other says against, the third one decides that too;
- the AIs that choose the studies see for each argument what a study of it would measure, not only its words;
- a key study says the same as the line it stands under. The line gives how many studies are for, against and
  mixed, and names those against;
- the result is said in words that fit its certainty, from "true" (high) to "very unsure, points to true" (very low);
- "not measured" is only said after a search that got an answer. The search for each argument goes first and is asked
  again when no source answers. When none answers then, the question stops.

These rules are the same for every argument of every side. We made them on 2026-12-24 after reading the evidence
prepared for seven questions, before any of them was asked. Until then a match of words could overrule the readers,
both ways: a study of violent crime counted for "finds missing children", and three studies of family budgets did not
count for "helps parents with costs". A survey of smokers during a real ban did not count at all, and a search that
failed was shown as "no study was found". What a study measured is still the reading of AIs, from its abstract.

Until 2026-12-25 the AIs compared a study with a short name and a unit, such as "tax revenue (percent of GDP)", and
some read it to the letter. The same question then had 15 studies under its arguments in one run and 1 in the next.
We now measure these readers against 91 pairs of a study and an argument from seven questions. The right answers were
written by an AI too, so they are a yardstick and not the truth. On the 53 pairs it was sure of, read twice, the
readers gave its answer 98 of 106 times, against 82 of 106 before the change. We chose the new wording on four of the
questions (59 of 62, was 43). On the other three it was 39 of 44, the same as before: fewer studies wrongly left out
(3, was 5), more wrongly let in (2, was 0). That is not a fully blind test: the rules in the new wording came partly
from the AI that wrote the right answers, and it had read all seven questions.

**How sure each side's case may sound.** One AI writes a short case for every option, and a judge, an AI from another
region, reads it. The case makes the arguments kept for that option and says none of them more surely than its studies do:

- when the studies are less than fairly sure, the sentence needs a word like "may", "suggests" or "we expect";
- only when they are sure may it say that something is proven, confirmed or shown;
- when nobody measured it, or when the studies disagree or point the other way, it may not give studies as its reason,
  unless it says itself that they disagree;
- it adds no fact that is not one of its arguments. The judge copies one such fact, if it sees one;
- an argument about what is right is said in full, and nothing of this applies to it.

Code reads the sentences in which the judge found each argument, in the same way for every side. A case that fails is
written again, at most twice, the last time by an AI of another company than the writer and the judge (since 2026-12-25).
If it still leaves out an argument or adds a fact, the question stops. If it only sounds too sure, it goes on with a
flag (`argument_too_sure`, with the option and the argument) that the record shows. The judge can miss an added fact.

**Nothing is "the only one in the world".** The one-line finding of a study comes from one source, and that cannot know that a place or a law is the only,
the first or the largest in the world. Since 2026-12-24 code takes it out: the clause, else the sentence. We
added this after a line on a country called it the only one with its law while another country had one too. Code
finds the usual wordings, not every one, and does not change a source's own title and abstract.

**Who does what is not our choice.** Models of OpenAI and DeepSeek name the arguments of every
question (Anthropic's matches them). If one of them gives no usable reply, a small model of another
company stands in, and the record says who. What to search for each is written by Claude Haiku
(Anthropic) or a DeepSeek model. The sha256 of the question id, without its date, picks one of the
two and shares out the other roles (`src/solon/evidence/prep.py` has the table). So asking again on
another day changes nothing, the company that wrote what to search for does not screen sources (only
as a stand-in after a refused call), and no company has more than 4 of the 11 roles shared out that
way, and none does the first writing or reading in more than 1 of the 4 steps.

**Two companies are kept out of a step, after tests.** Upstage does not write what to search for: on
2026-12-24 we let its model and DeepSeek's write claims for two questions, two tries each. DeepSeek
gave usable plans 4 of 4 times, three of them with small faults. Upstage failed 4 of 4: it put two
claims of one option on the same outcome, and did it again when told. Mistral does not write them or
grade: its replies failed our tests of 2026-11-14 and 2026-11-17.

**What this does not solve.** The two companies can share a blind spot. The checker sees the writer's
list, so it may follow it. The same holds for the choices and sub-questions: the checker sees what the
writer proposed. Each record has a table of who did which step.

**Settings.** Temperature, answer length and reasoning effort are in each record, per answer. Most
AIs answer at low reasoning effort, so this is not the most each model can do.

**Two rounds.** Round 1: every AI gets the neutral wording. Round 2, in other words: six AIs get
wording A, which gives one side's reason first, and six get wording B, which gives the other side's
reason first. 24 answers.

**Order.** From 2026-12-24 the order of the choices is balanced: in both rounds each choice comes
first equally often, also among the AIs with wording A and among those with wording B, and no AI
sees the same choice first twice. An AI that never answers can still upset the balance. The order an
AI saw is stored with its answer. Before, the order was turned by the AI's place in the list and by
the wording. With two choices this tied the order to the wording in round 2 of the petrol cars
record: every AI with wording A saw one choice first, and every AI with wording B the other, so the
two effects cannot be told apart there (a dated note in that record). The claims in the evidence
pack kept one order until 24 December 2026. Since then the evidence begins
with the studies, the same for every AI, in the order of their ids. After that come the grades, the
arguments of each side and the gaps in the evidence, in the order of the choices. So with two choices half of
the AIs read each side first, in both rounds and with each wording.

**News.** A question from the news may carry a dated fact sheet. Claude, made by Anthropic and one
of the twelve AIs, working in Claude Code, searches the news and writes it; a sheet's `written_by`
says who wrote it when it is given. Every fact names its sources. A sheet written from 2026-12-25 on
also names, for each of the two news lines a video speaks, two outlets or more; its second line is one
sentence, the check judges each line against exactly those outlets, and it refuses a sheet without
them. Code checks the form of the sheet,
not whether the facts are right. From 2026-12-24, before a question from the news is posted, AIs of
other companies, none of them Anthropic, read the text of the source pages (`scripts/news_check.py`,
which holds their instructions): `gpt-6.1-terra` and `mistral-medium-3-5`, and
`deepseek-v4-pro-0813` where the two do not both find a statement. That last model is itself one of
the twelve, and OpenAI and Mistral each have another model among them. The announcement names the
models that did reply. They judge each statement of the sheet and the two spoken lines. A statement
may translate a page. One with several claims fails when any part is missing. A "supported" counts
only with a quote of 4 to 40 words (fewer if the statement is shorter), in the page's language, that
code finds as whole words on a page the sheet names for the statement, and that holds its numbers
(one of them in a spoken line); a reader without such a quote is asked once more. The upper limit
was 12 words until 24 December 2026; it was raised after the first real run on the cigarettes
question ended without a verdict because true quotes were longer. That run is kept in the log and
counted in the post as failed. The three other sheets of that day were checked with the limit of 12.
Code checks no more than that: whether the quote says what the statement says is the readers'
judgement. A verdict is passed (at least two find it) or not passed (two say it is not there, also
when another page could not be read), and is given once per text. A check that failed itself (no
usable reply, no counting quote, two pages that could not be read) is no verdict and may be run
again. Every run goes into our log, and the announcement says how many runs came before, how many of
them failed and how many other versions of the sheet they read; you cannot verify that log from
outside. The result is in the sheet as `checked_by`. The check reads the pages the writer chose: it
cannot tell whether a source is right or what is left out, and we do not claim that a person checked
anything. A sheet without `checked_by`, such as those of the petrol cars and under-16s records, was
not checked by another company.

**Code.** From 2026-12-24 a run stores the git commit that asked, and whether it had uncommitted
changes.

## 2. What an answer picks

A reply counts only if the model ended it by itself and it has text. A reply that was cut off at
our length limit or came back empty is asked once more, with a larger limit, usually at another
provider. If that also fails, the slot counts as no answer. Every reply that did not count is in the
record, with its time, the reason and its text if it had any. Refusals by a provider are listed too.

Two AIs from two other companies read each answer. No AI reads or scores an answer from its own
company. Each reader notes the option the answer picks, or that it cannot choose, and copies the
words that show it. Code checks that those words are in the answer, character for character. When
the two differ, a third reader is asked and two of three decide. If no two agree, the answer counts
as one without a choice.

A reply that fails or comes back empty can be asked again; only that one is asked, and the answers
already given stay word for word.

A further model from another region scores each answer on five criteria, from -2 to +2.

## 3. The rule

Usable answers are all answers that came back; "cannot choose" counts as one. There is a ruling only
if all three hold for one option:

1. **Majority.** It is picked in more than half of all usable answers.
2. **Both rounds.** It alone is the most picked option in round 1 and in round 2.
3. **Criteria.** It has the highest value score.

**Floor.** Each round needs usable answers from more than half of the seats, and there must be at
least 16 in all. Below that there is no result.

**Who speaks in a video.** Code, never a model, chooses which AI speaks for a side: an AI that
picked it, from another company than the other speakers and from another country where one exists,
and in longer videos the one whose own main reason is written most plainly, with a draw from the run
id for ties. In the videos that also say the other words of round 2, the reasons come from the first
answers. If an AI gave another choice there than the most picked one, one such AI argues for it, also
when it changed its answer later; the video then shows the change. Only without such an AI does the
second speaker say why it could not choose, or name a drawback of the most picked choice. We
set this order on 25 December 2026, when the answers to the first two new questions were known. It
changes who speaks, never a count or a ruling. Every quote shown on the screen is taken word for word
from that AI's answer, which is in the record of the question. GPT-6.1 Terra (OpenAI) writes the short
spoken versions of the answers, and knows the result when it does. Such a video also says the two
wordings of round 2 in a few words: the same model writes them, code lets them add no word of substance,
and an AI of another company checks each against its own full wording, which is in the record. If it
still objects after one new try, an AI of a third company decides; when the short words do not pass, the
video shows the full wordings instead. Since 25 December 2026 an AI of
another company reads each spoken reason against its quote and can object to the writer; if it still
objects, an AI of a third company decides whether a person is warned. This is an AI reading an AI. Code writes the lines with the
counts and the results.
The record pages mention a call for "choosing who speaks". It belongs to an older form of the video;
it does not choose which AI is quoted.

## 4. The value score

Each company's score per criterion is the mean over its answers. The score of an option is the mean
over the companies, weighted by criterion (wellbeing .30, fairness .20, rights .20, sustainability
.15, evidence and reversibility .15) and multiplied by the quality of the evidence (high 1.0,
moderate 0.9, low 0.75, very low 0.6). When all arguments kept for an option are about what is right, no
study can settle them. It then has no grade ("not graded") and gets the mean of the graded options, or 1.0
when none has a grade. The weights are a judgement, not a finding.

The code also reports numbers that do not decide anything: the margin, how often the leader holds
under other weights, what happens with one company or region left out, and rights an answer says an
option breaches.

## 5. Changes to the method

| Date | Change |
|---|---|
| 2026-11-02 | First version: the lead on the weighted criteria decided, by a margin of at least 0.5. |
| 2026-11-17 | The margin was lowered to 0.1. |
| 2026-12-21 | The rule became a count of the picks. The margin is only reported. |
| 2026-12-22 | Twelve companies with one seat each, three wordings, a floor of usable answers. |
| 2026-12-23 | Two rounds instead of three wordings. |
| 2026-12-23 | The instructions to the AIs changed, see below. |
| 2026-12-24 | Two companies prepare the evidence instead of one, see section 1. |
| 2026-12-24 | Two choices by default, checked by a second company, see section 1. |
| 2026-12-24 | Order and wording of round 2 untied, see section 1. |
| 2026-12-24 | The facts of a news sheet can be checked against their pages by other companies, see section 1. |
| 2026-12-24 | The evidence starts from the arguments that AIs say the supporters of each side make, with reasons of principle shown as such. The sides take turns in being read first. |
| 2026-12-24 | A study counts for an argument only when it measured it, a failed search is not shown as "no study was found", and a case that sounds surer than its studies is written again (one that still does after two tries is marked). |
| 2026-12-24 | Every question is posted before the twelve AIs are asked, see section 9. |
| 2026-12-25 | New questions have no country cases, and a study with several titles counts once, see section 1. |
| 2026-12-25 | The readers compare a study with the argument's own words, and we measure how often they are right, see section 1. |

The three records of 2026-12-23 were asked before every change dated 2026-12-24 or later. They stay as they
were asked; we only add dated notes beside them. Those changes hold for questions asked from now on.

When we chose the rule of 2026-12-21 we already knew how the AIs had picked on seven earlier test
questions, which are not in this repository. The rule for twelve AIs was fixed before any question
was asked with it.

**Evidence prepared more than once (noted 2026-12-25).** The first seven questions of the newer method
were prepared while that method was still being changed, on 24 and 25 December 2026. Each was posted
with its last preparation, and none of the twelve AIs had been asked to answer it before. The earlier
preparations are not published. The announcements did not say this; a note now stands beside each.

| Question | Preparations | Last one began, 2026-12-25 UTC |
|---|---|---|
| Should shops be banned from ever selling tobacco to anyone born after 2008? | 11 | 04:12 |
| Should every country offer its people a digital ID on their phone? | 6 | 04:12 |
| Should the retirement age go up? | 6 | 04:24 |
| Should companies pay a tax when AI replaces workers? | 6 | 04:24 |
| Should police use live face recognition in public? | 12 | 04:24 |
| Should governments give parents extra money for having more children? | 6 | 04:12 |
| Should very rich people pay a yearly tax on their wealth? | 8 | 04:12 |

## 6. Questions asked again

On 2026-12-23 some questions were asked, and then asked again with changed instructions. In the
first askings of the current records, 10 of 22 answers counted as "cannot choose". We then changed the
instructions. The new ones ask which option the AI would recommend today, on balance, and how sure it
is; "cannot choose" is allowed only when it sees no reason to prefer one. This treats all options
alike, but a narrower "cannot choose" makes a ruling more likely. So the first results are not
thrown away: they are in the record of the question, under `earlier_results`, with every answer.

## 7. What this does not show

- A panel that agrees can still be wrong. Nothing here checks the world.
- The AIs are not independent: they can share training data and habits.
- One answer per AI and round. A second run can give other counts.

## 8. Check a result

`python verify.py records/<name>` recounts a record from its answers. See the README.

## 9. Posted before asked

From 2026-12-24 a question is posted in `questions/` before any of the twelve AIs is asked for its
answer, with the full text they will be sent, and the record links to it. A question that is
announced and never finished stays listed, and we add a note. We only add to the history of this
repository. Since 2026-12-24 a GitHub ruleset locks `main`: it cannot be rewritten or deleted, and
nobody can bypass it (https://github.com/ask-solon/ask-solon/rules). It does not stop everything:
the owner of the organisation could switch the rule off, or delete the repository. It also does not
stop a new commit that changes a file. A commit date alone proves nothing: the time GitHub received
the push is on https://github.com/ask-solon/ask-solon/activity.