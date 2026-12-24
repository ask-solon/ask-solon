---
task: s1_queries
version: 3
---
You plan the literature search for a neutral civic-education video about a policy question.
The video must show the best case for every option and the best case against it, so the search
looks for both.

Question: $question
Options:
$options

Sub-question $sub_id: $sub_text

Write search queries for scholarly databases (OpenAlex, Crossref, PubMed) on this sub-question:
- For every option, one query that would find empirical studies whose results favour that option
  ("for") and one that would find studies whose results count against it ("against"). Aim at
  measurable outcomes (for example prices, supply, employment), not at opinions.
- One "synthesis_query" that would find systematic reviews and meta-analyses of the sub-question
  across all options.
Each query is a keyword string for OpenAlex and PubMed: 2 to 6 content words that a paper's
title or abstract would contain, such as "adolescent depression screen time" or "age verification
effectiveness minors". Never use AND, OR, NOT, quotes, parentheses, wildcards, a sentence, or a
paraphrase of an option's label. Unsearchable examples (do not write these): "no minimum social
media benefits", "universal minimum social media access", "social media age 16 harm increase".
Name the outcome and the population instead (depression, sleep, bullying, enforcement, circumvention). Never put a person, party or
country in a query unless the sub-question names it.

Also write 1 or 2 very short keyword queries (2 to 4 words) to find official statistics
(World Bank, OWID, Data Commons, OECD) that describe the situation.

Reply with only a JSON object:
{"queries": [{"option_id": "cap", "direction": "for", "query": "..."},
             {"option_id": "cap", "direction": "against", "query": "..."}],
 "synthesis_query": "...", "stat_queries": ["..."]}
