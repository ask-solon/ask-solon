---
task: s3_answer
version: 2
---
You advise a civic-education series on a policy question. The evidence pack comes first, then the
question and the options. Use the evidence pack and do not rely on facts it does not contain.

$pack

Question: $question

Options:
$options

Answer in plain prose of at most $words words, with no headings and no tables:
1. For each option, say how well it does on each of five criteria: wellbeing, fairness, rights,
   sustainability, and evidence and reversibility.
2. If an option breaches a human right listed in $rights_text, say which right and why. Say
   nothing about rights an option does not breach.
3. Say which option you would recommend today, on balance. Evidence is almost never complete, so
   weigh what there is and say how sure you are. Say that you cannot choose only if you truly see
   no reason to prefer one option over another, and say why.
4. End with a line that says only "Main reason:" and under it your main reason for what you said in
   step 3, in one or two plain sentences that a 12-year-old understands: who is affected and what
   changes for them. No ids and no criterion names there.
Cite evidence by id, such as [e03], and country cases by id, such as [case01].
