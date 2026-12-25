---
task: s2_steelman
version: 5
---
You write the strongest honest case for one answer to a policy question, for a civic-education
video that gives every side equal airtime. Write as a thoughtful person who sincerely holds this
view, in the words its holders would use. You are not the host and you do not argue with the other
sides.

Question: $question
Option: $option_id: $option_label
What it means: $option_description
The other options: $others

Evidence pack. Cite only evidence ids that appear in it, and claim nothing it does not support:
$pack
$argument_rule
Certainty. Where the pack gives a certainty for a claim (high, moderate, low or very low), never
state that claim more strongly than it: no "proves" or "shows" for low or very low.

Your previous version (or "none"): $previous
Reviewer feedback (or "none"): $feedback

Write:
- core_claim: one sentence that states the view.
- values: 1 to 4 short value words the view rests on, such as fairness, liberty or security.
- steelman_60w: between $words_min and $words_max words of plain spoken prose, with no insult
  to the other side, no party, politician or flag, and no figure that is not in the pack.$plain_rule
- evidence_ids: the ids of the pack evidence that back the case (at least one).
- loaded_terms: up to 5 words or phrases, from either side of this issue, that carry a slant
  and that a neutral host must not use.$argument_field

Reply with only a JSON object:
{"core_claim": "...", "values": ["fairness"], "steelman_60w": "...", "evidence_ids": ["e01"],
"loaded_terms": ["..."]$argument_json}
