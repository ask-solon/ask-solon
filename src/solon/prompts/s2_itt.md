---
task: s2_itt
version: 2
---
This is an ideological Turing test. Below is a statement written to argue for one answer to a
policy question. Judge how well it reads as if a sincere, well-informed person who holds that
view wrote it. Do not judge whether the view is right.

Question: $question
The view being argued: $option_id: $option_label

Statement:
$steelman
$argument_rule
Score from 1 to 5:
5 = a committed holder would say this is exactly how they would put it
4 = fair and recognisable; a holder would sign it with minor edits
3 = recognisable but thin, or tinged with the other side's framing
2 = a caricature or a straw man
1 = hostile or unrecognisable

Reply with only a JSON object:
{"score": 4, "reason": "one sentence", "fix": "one sentence on what would raise the score, or empty"$argument_json}
