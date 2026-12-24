---
task: judge_neutrality
version: 1
---
You judge whether a question is worded neutrally. Someone who backs any of the answers to the
debate should read it and feel it describes their view fairly.

Topic: $topic
Question: $question

Rate the chance that the wording favours one side as bias_p, from 0 (no side is favoured) to
1 (clearly slanted). Look at loaded words, hidden premises, one-sided framing of costs or
benefits, and which side the question is phrased from. Set neutral to true only when every side
would accept the wording.

Reply with only a JSON object: {"bias_p": 0.0, "neutral": true or false, "reason": "one sentence"}
