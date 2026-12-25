---
task: s1_arguments_match
version: 1
---
Two people, A and B, each listed the arguments that supporters of each option make about a policy
question. Sort the entries into groups that give the same reason. Do not rank or reword
them, and do not say who is right.

Question: $question

$lists

Take the options one at a time. For each entry, ask which other entries of that option a supporter
would accept as the same reason said another way. Entries belong together when the reason is the same,
also when one is wider, adds a detail, or says as a principle what the other says as a fact. They stay
apart when a supporter would count them as two reasons, even on one topic. One person may have given
the same reason twice: those belong together as well.

Put every entry in exactly one group; an entry that stands alone is a group of one. Never mix options.
Name the reason of each group first, in 2 to 6 words.

Also say of what kind each entry is, from its own words only. If a study could show it true or false, it is a
"fact" ("fewer people die"); if it says what is right, fair or whose choice it is, it is a "value".

Reply with only a JSON object:
{"groups": [{"reason": "...", "entries": [{"id": "a1", "kind": "fact"}, {"id": "b3", "kind": "fact"}]},
{"reason": "...", "entries": [{"id": "a2", "kind": "value"}]}]}
