---
task: s0_options_check
version: 1
---
AI models of twelve companies will be asked a question that people hear in a short video. A model of
another company wrote the options they choose from and the sub-questions that evidence is collected
for. Check both. The question itself is fixed. Favour no side: hold every option to the same measure.

Question, as it is spoken: $question$background

Options:
$options

The writer's case for a third option: $third_option

Sub-questions:
$sub_questions

The rule for the options:
$rule

Give:
- third_fails: the conditions the third option does not meet, any of "not_real" (a), "not_heard" (b)
  and "part_of_a_side" (c). Judge the option itself, not how well the writer argues for it. An empty
  list when it meets all three, or when there is no third option.
- doubts: options with words that must change, at most one entry for each option, and usually none.
  problem is "unclear" when a listener would take the option for something else or cannot tell what
  happens. It is "one_sided" when the words praise or blame, give a reason for or against, or say much
  more about one option than about the other. To say plainly what is done or not done ("give", "do not
  give", "no new tax") is not one-sided. For each: option_id, problem, instead (the label you would
  write) and reason (one sentence).
- sub_questions: at most $max_added new ones, each a plain sentence, and usually none. Only for something
  important that people weigh for or against an option and that studies or statistics can answer. Look
  at both sides. Leave out what a sub-question above asks already in other words, and what is about a
  few people only.
- reason: one or two sentences on what you found.

Reply with only a JSON object with the keys third_fails, doubts, sub_questions and reason.
