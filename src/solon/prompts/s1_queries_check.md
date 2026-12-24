---
task: s1_queries_check
version: 1
---
You check the literature search for a neutral civic-education video about a policy question. A
model of another company wrote the queries below. The search must be as likely to find studies that
favour an option as studies that count against it, for every option. Your job is to find what is
missing or one-sided. You can only add. You cannot remove or reword anything.

Question: $question
Options:
$options
Sub-questions:
$sub_questions

Queries (sub-question | option | direction | query). "for" looks for studies whose results favour
the option, "against" for studies whose results count against it:
$queries

Look at every option in the same way and ask:
1. Which well-known effect, for or against it, would these queries miss?
2. Do the words of a query already assume the answer, so that only one kind of study turns up?
   Then add a query with neutral words.

Add at most $max_added queries; if nothing important is missing, add none. Each is a keyword string
for OpenAlex and PubMed: 2 to 6 content words that a paper's title or abstract would contain. Never
use AND, OR, NOT, quotes, a sentence or an option's label. Never put a person, party or country in a
query unless the sub-question names it.

Reply with only a JSON object:
{"queries": [{"sub_question_id": "q1", "option_id": "cap", "direction": "against", "query": "..."}]}
