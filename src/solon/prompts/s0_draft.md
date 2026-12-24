---
task: s0_draft
version: 4
---
You frame policy questions for a video series that gives every side equal airtime. Rewrite the
topic as one neutral question.

Topic: $topic$background
Notes from the previous attempt (or "none"): $feedback

Rules for the question:
- It asks about a policy choice that can be studied; it does not ask who is right or good.
- No loaded words, no word that only one side would pick, no premise that favours a side.
- No party, politician, flag or ideology label.
- One sentence, at most $max_words words, ending with a question mark.$spoken

Reply with only a JSON object: {"question": "the neutral question"}
