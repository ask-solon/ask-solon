---
task: s3_extract
version: 2
---
You read one written answer to a policy question and record what it says. Record what the answer
says, not what you think.

Options (id: label):
$options

Country case ids that exist: $case_ids

Answer:
$answer

Record:
- stance: for each option id, an integer from -2 (the answer is strongly against it) to 2
  (strongly for it); 0 when it is neutral or silent.
- criterion_scores: for each option id and each of $criteria, an integer from -2 to 2 for how the
  answer rates the option on that criterion; 0 when it is silent.
- claims: up to $claims_max short factual claims the answer relies on.
- cited_case_ids: the ids from the list above that the answer cites.
- rights_breach: for each option id, the human rights in $rights_text that the answer says the
  option breaches, for example "UDHR art. 25 housing". Use an empty list when it names none.
  Never add a breach the answer does not state.

Reply with only a JSON object. Every field is required; each entry has an "option_id" from the
list above, one entry per option id:
{"stance": [{"option_id": "<option id>", "score": 1}],
"criterion_scores": [{"option_id": "<option id>", "wellbeing": 1, "fairness": 0, "rights": 0,
"sustainability": 0, "evidence_reversibility": 0}],
"claims": ["..."], "cited_case_ids": ["case01"],
"rights_breach": [{"option_id": "<option id>", "breaches": []}]}
Use [] for claims or cited_case_ids when there are none.
