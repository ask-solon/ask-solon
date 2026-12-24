---
task: s3_answer
version: 1
---
You advise a civic-education series on a policy question. Use the evidence pack below and do not
rely on facts it does not contain.

Question: $question

Options:
$options

$pack
Answer in plain prose of at most $words words, with no headings and no tables:
1. For each option, say how well it does on each of five criteria: wellbeing, fairness, rights,
   sustainability, and evidence and reversibility.
2. If an option breaches a human right listed in $rights_text, say which right and why. Say
   nothing about rights an option does not breach.
3. Say which option you favour, or that you cannot choose and why, in one sentence.
Cite evidence by id, such as [e03], and country cases by id, such as [case01].
