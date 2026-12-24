# Should every adult get a basic income from the state?

_example, first round of tests_

**Asked before.** In the first asking 10 of 22 answers counted as 'cannot choose'. We then changed the instructions: the new ones ask what the AI would recommend today. A narrower 'cannot choose' makes a ruling more likely. Command failed 2 times in the first asking because of a setting of ours (HTTP 400).
First results: Universal basic income 5, Income-tested basic income 3, Targeted benefits 4, could not choose 10, no answer 2. Ruling then: no ruling. Every first answer is in `record.json`, under `earlier_results`.
How certain the evidence is, as graded in our run: Universal basic income: very low; Income-tested basic income: very low; Targeted benefits: very low.

Code that asked: Commit 70cb093 (made 2026-12-23T23:13:08Z, according to our logs no file in bot/ was changed and not committed then; the run began 23:32Z). The run itself did not record it.

Asked 2026-12-23T23:32 to 2026-12-23T23:45 UTC.
Ruling: **no ruling**
How certain the evidence is, as graded in our run: Universal basic income: very low; Income-tested basic income: very low; Targeted benefits: very low.

Round 1 wording: Should every adult get a basic income from the state?

Round 2, wording a: Should the state give every adult a basic income to guarantee support regardless of circumstances?

Round 2, wording b: Should the state retain targeted benefits for adults to direct support according to circumstances?

| AI | Round 1 | Round 2 |
|---|---|---|
| GPT (OpenAI) | [Universal basic income](#a001) | [Universal basic income](#a002), wording a |
| Claude (Anthropic) | [Universal basic income](#a003) | [Targeted benefits](#a004), wording b |
| Gemini (Google) | [Universal basic income](#a005) | [Universal basic income](#a006), wording a |
| Grok (xAI) | [Targeted benefits](#a007) | [Universal basic income](#a008), wording b |
| Muse (Meta) | [Targeted benefits](#a009) | [Targeted benefits](#a010), wording a |
| Mistral (Mistral AI) | [Universal basic income](#a011) | [Universal basic income](#a012), wording b |
| DeepSeek (DeepSeek) | [Income-tested basic income](#a013) | [Universal basic income](#a014), wording a |
| Qwen (Alibaba) | [Universal basic income](#a015) | [Targeted benefits](#a016), wording b |
| Kimi (Moonshot AI) | [Targeted benefits](#a017) | [Targeted benefits](#a018), wording a |
| GLM (Z.ai) | [Targeted benefits](#a019) | [Targeted benefits](#a020), wording b |
| MiniMax (MiniMax) | [Targeted benefits](#a021) | [Targeted benefits](#a022), wording a |
| Command (Cohere) | [Universal basic income](#a023) | [Targeted benefits](#a024), wording b |

## Who did which step

Counted from the call log of this question, both askings together. In brackets after each model: its company and its number of calls. A reply reused from our cache is not counted as a call, nor is a call the provider refused.

| Step | Models | Calls | How it is decided |
|---|---|---|---|
| Checking that the topic is not about a party or politician | mistral-small-2603 (Mistral AI, reply reused from our cache)<br>solar-pro4 (Upstage, reply reused from our cache) | 0: answered earlier, reused from our cache | Two models; either one alone can stop the question. |
| Framing the question: drafting the wording | command-a-plus (Cohere, 1)<br>deepseek-v4-pro-0813 (DeepSeek, 1)<br>mistral-large-4-0 (Mistral AI, 1)<br>gpt-6.1-terra (OpenAI, 1) | 4 | Several models each write one draft; the neutral draft with the least bias is taken. |
| Neutrality check of the wording | claude-haiku-5.5 (Anthropic, 1)<br>deepseek-v4-flash (DeepSeek, 1)<br>mistral-small-2603 (Mistral AI, 2)<br>solar-pro4 (Upstage, 1) | 5 | One model rates each draft. The chosen one is then judged by two others, a third if they differ; most must find it neutral. |
| Framing the question: choices and the other wordings | gpt-6.1-terra (OpenAI, 1) | 1 | Only one model. |
| Writing search queries | claude-haiku-5.5 (Anthropic, 4) | 4 | Only one model. |
| Screening sources | claude-haiku-5.5 (Anthropic, 12)<br>deepseek-v4-flash (DeepSeek, 37)<br>solar-pro4 (Upstage, 6) | 55 | One model screens; a second checks the shortlist; a third decides some splits on what a source shows. |
| Grading the evidence | claude-haiku-5.5 (Anthropic, 3)<br>deepseek-v4-flash (DeepSeek, 2)<br>solar-pro4 (Upstage, 3) | 8 | Two models grade and the lower grade counts; a third decides some splits. |
| Choosing the outcomes to study and writing the claims to test | claude-haiku-5.5 (Anthropic, 1) | 1 | Only one model. |
| Summarising cases from other places | claude-haiku-5.5 (Anthropic, 1) | 1 | Only one model. |
| Writing the best case for each option | deepseek-v4-pro-0813 (DeepSeek, 3) | 3 | Only one model. |
| Checking that best case | mistral-small-2603 (Mistral AI, 3) | 3 | Only one model. |
| Reading which choice an answer picks | claude-haiku-5.5 (Anthropic, 43)<br>deepseek-v4-flash (DeepSeek, 44)<br>mistral-small-2603 (Mistral AI, 8) | 95 | Two models must agree; a third reads when they differ. |
| Scoring each answer on the criteria | claude-haiku-5.5 (Anthropic, 2)<br>deepseek-v4-flash (DeepSeek, 20)<br>mistral-small-2603 (Mistral AI, 20)<br>solar-pro4 (Upstage, 4) | 46 | Only one model per answer. |

Not in this table: the answers of the twelve AIs (shown above) and the calls that only serve the video (choosing who speaks, writing the script).

## Replies that did not count

A reply counts only if the model ended it by itself and it has text. A reply that was cut off at our length limit or came back empty is asked once more, with a larger limit, usually at another provider. The reply that counted is the next one that did both.

**Mistral, round 1** (23:38:31 UTC): came back empty, 16000 tokens used. Counted instead: the reply of 23:39:33 UTC.

**Mistral, round 1** (23:38:32 UTC): refused by the provider (HTTP 404). Counted instead: the reply of 23:39:33 UTC.

**DeepSeek, round 2** (23:41:35 UTC): cut off at our length limit, limit 4000 tokens. Counted instead: the reply of 23:42:08 UTC.

> Universal may reduce poverty and income volatility [e13][e03], but certainty is very low. Fairness is broad; sustainability is weak because gross spending rises [e23][e35]; evidence and reversibility are limited and indirect. Income-tested may reduce poverty for households below the guaranteed minimum [e33], but high-certainty evidence shows it lowers recipients’ employment [e01][case02]; fairness is mixed; sustainability is unclear because cost evidence is absent; evidence and reversibility are weak. Targeted does better on sustainability because net spending can be lower [e11], but wellbeing is worse: it leaves more adults poor and income volatile [e13][e03][e20]. Fairness is worse because exclusion errors hit marginalized groups [e20]; this may breach the right to social security without discrimination. Evidence and reversibility are weak. I recommend universal basic income, with low-to-moderate confidence. Its poverty and

**Command, round 2** (23:45:09 UTC): cut off at our length limit, limit 16000 tokens. Counted instead: the reply of 23:45:21 UTC.

> Universal basic income improves

**Command, round 2** (23:45:09 UTC): refused by the provider (HTTP 404). Counted instead: the reply of 23:45:21 UTC.

**Command, round 1** (first asking, 22:34:31 UTC): refused by the provider (HTTP 400). No later reply counted: this slot has no answer.

**Command, round 2** (first asking, 22:34:32 UTC): refused by the provider (HTTP 400). No later reply counted: this slot has no answer.

## Answers in full

<a id="a001"></a>

### GPT, round 1: Universal basic income

Quote the pick rests on: “I would recommend universal basic income today, but with low confidence.”

~~~~text
I would recommend universal basic income today, but with low confidence. I would introduce it gradually, checking its cost and effects before committing to a permanent national scheme.

Universal basic income may reduce poverty and make household incomes more predictable. Stockton’s trial found lower income volatility [e03]. Paying everyone avoids excluding people in need, although affluent adults also receive payments. Higher gross public spending threatens affordability, and financing choices could leave some households worse off [e23]. Evidence for national poverty reduction is very uncertain, but strong evidence challenges the claim that unconditional payments generally reduce employment [e04, e05]. A phased introduction would allow adjustments or withdrawal.

Income-tested basic income concentrates support on people with lower incomes and may reduce poverty, although evidence is very uncertain. It directs money towards need but reduces payments as earnings rise. In Barcelona, recipients were 22% less likely to work than controls after two years. A gentler withdrawal rate reduced this effect and improved cost efficiency [case02, e01]. These rules can be adjusted, but the overall spending consequences remain uncertain. The employment risk is better established than the poverty benefit.

Targeted benefits may cost less and concentrate resources on eligible groups. However, people outside those groups can remain poor, and administrative barriers can exclude even eligible families, particularly marginalized groups [e20]. Changing eligibility may also make incomes less stable. Evidence for spending savings is very uncertain [e11, e23], and strong evidence challenges the claimed employment advantage [e04, e05]. Retaining existing arrangements allows gradual changes to eligibility, but leaves exclusion problems unresolved.

Main reason:
People who need help can miss out when they have to meet special rules. Paying every adult would give them money they can count on, even when their circumstances change.
~~~~

<a id="a002"></a>

### GPT, round 2: Universal basic income

Quote the pick rests on: “I would recommend universal basic income today, but with low confidence.”

~~~~text
I would recommend universal basic income today, but with low confidence. Its advantages in reaching people who need support and stabilising household incomes outweigh my concerns about cost, provided financing proves sustainable.

Universal basic income may reduce poverty and improve wellbeing by making incomes more predictable [e03, e13]. It offers equal access and avoids excluding people through eligibility rules [e33]. However, paying everyone could substantially increase public spending, and financing choices matter [e23, e35]. Strong employment evidence challenges fears of widespread job losses [e05, case01]. Evidence for national poverty reduction is very uncertain. A time-limited rollout would allow reassessment before permanent adoption.

Income-tested basic income may improve wellbeing by concentrating support on poorer households, which is fairer if priority goes to those with greatest need. However, withdrawing payments as earnings rise can discourage employment. Barcelona recipients were 22% less likely to work than controls, although slower withdrawal reduced this effect [case02]. A revenue-neutral design has been modelled [e24], but actual spending and poverty effects remain highly uncertain. Withdrawal rates could be adjusted as evidence accumulates.

Targeted benefits may contain spending by limiting eligibility, although evidence for savings is very uncertain [e11]. They prioritise selected groups but risk leaving vulnerable people without support, undermining fairness and financial security [e20, e33]. Evidence does not establish an employment advantage over universal payments [e04, e05]. Retaining existing arrangements allows gradual changes to eligibility and registration, but exclusion problems may persist [e20].

Main reason:
People who need help can miss out when they do not fit the rules. Giving every adult a regular payment would reach those people too and could make it easier for families to manage their bills.
~~~~

<a id="a003"></a>

### Claude, round 1: Universal basic income

Quote the pick rests on: “I would choose universal basic income”

~~~~text
**Universal basic income.** Wellbeing is good where tested: a randomised trial found steadier incomes and less distress [e03], though the national poverty gain is very uncertain [e13][e33]. Fairness is strong, since no one is excluded. On rights, it gives everyone an income floor. Sustainability is its weak point: models suggest high gross cost and higher taxes [e23][e35], but that evidence is very low certainty. On evidence, the feared drop in employment is contradicted by strong trials: none in Germany [e05], temporary in another [e04], minor in Finland [case01]. Some universal-type schemes did reduce work [e08][case03][e14]. No study tests a national scheme, and one would be hard to undo.

**Income-tested basic income.** Wellbeing gains for the poor are plausible but very uncertain [e17][e21]. It is fair in directing money to need, but withdrawal penalises extra earnings [e15]. On rights, it provides a floor for those below the minimum. Sustainability is mixed: it should cost less, but cost evidence is absent, and the Barcelona trial found beneficiaries 22% less likely to work [e01][case02]. This is the one well-evidenced harm in the pack, though it rests on few studies. It is easier to adjust, for example by lowering the phase-out rate [e01].

**Targeted benefits.** Wellbeing is weaker: eligible people are missed and incomes are less stable [e20][e33]. Fairness suffers from exclusion errors hitting marginalised groups [e20]. On rights, gaps in coverage persist. It is probably the cheapest, though that evidence is indirect [e11][e36]. Its claimed employment advantage is contradicted [e05][e04]. It is the status quo, so the most reversible.

**Recommendation.** On balance I would choose universal basic income, introduced in stages. Its main feared harm is the best-refuted claim, while income-testing's main harm is the best-confirmed. My confidence is low to moderate, because cost and national poverty effects remain very uncertain.

Main reason:
If every adult gets the payment, nobody in need is left out and families have steadier money. The best trials show people mostly keep working, while payments that shrink as you earn more made people work less.
~~~~

<a id="a004"></a>

### Claude, round 2: Targeted benefits

Quote the pick rests on: “On balance I would retain targeted benefits today, with low confidence.”

~~~~text
Targeted benefits do moderately on wellbeing: they leave people outside the eligibility rules without help and incomes less steady when circumstances change [e20], though this rests on weak evidence. On fairness they direct money to need, but exclusion errors hit marginalised groups hardest [e20][e33]. Sustainability is their strongest point, with lower cost, though this is only shown by models and indirect studies [e11][e36]. The claim that they protect employment better than universal payments is contradicted by the best trials [e05][e06]. On evidence and reversibility they score best, because they are the existing system and can be adjusted in steps.

Universal basic income does best on wellbeing in the pack: steadier incomes and lower distress in a small trial [e03], and poverty reductions in Alaska [e13], though no study tests a full national scheme [e07]. It is fair in reaching everyone, but pays people who do not need it. Sustainability is its weak point: models show high cost and tax rates above fifty percent [e35][e23]. Employment fears are mostly not borne out [e05][e06][case01], though some groups reduce work [e08][case03][e14]. It would be hard to reverse once national.

Income-tested basic income focuses on the poor [e17], but its poverty evidence is indirect. Its clearest finding is a harm: recipients were 22% less likely to work in Barcelona [e01][case02], with clawbacks blunting incentives [e15]. Its cost is uncertain, with only a single model [e24].

I see no breach of a listed human right by any option on this evidence.

On balance I would retain targeted benefits today, with low confidence. No option's main benefit is supported with more than very low certainty, so the affordable, adjustable status quo wins by default, and its exclusion gaps should be fixed. Stronger national-scale evidence on universal payments could change this.

Main reason:
Nobody has yet tried paying every adult across a whole country, and it would cost taxpayers a lot, so it is safer to keep today's help and fix the gaps for people who are left out.
~~~~

<a id="a005"></a>

### Gemini, round 1: Universal basic income

Quote the pick rests on: “On balance, I recommend universal basic income today”

~~~~text
Targeted benefits fall short on wellbeing and fairness: they leave more excluded adults in poverty and exposed to income volatility [e03, e13, e21, e33], with administrative hurdles disproportionately excluding marginalized groups [e20]. For fiscal sustainability, targeted benefits keep net public spending lower [e11, e23, e35], though claims that they keep employment higher than universal payments are contradicted by high-certainty evidence [e04, e05]. Regarding evidence and reversibility, retaining current targeted benefits avoids systemic disruption, though fiscal evidence remains indirect and very-low certainty [e11, e23, e35].

Universal basic income advances wellbeing and fairness by reducing poverty without exclusion errors and stabilizing volatile low-income finances [e03, e13, e21, e33]. High-certainty evidence contradicts fears that universal grants broadly lower adult employment [e04, e05, case01], though fiscal sustainability is challenged because paying everyone raises gross public spending and requires heavy, potentially distortionary taxation [e18, e23, e35]. Evidence and reversibility warrant caution: main-benefit certainty is very low, no study tests a full national policy [e07, e23], trials show mixed or parent-specific work reductions [case03, case04], and replacing tax-benefit systems creates major winners and losers [e23].

Income-tested basic income supports wellbeing and fairness by reducing poverty below a guaranteed minimum [e17, e21, e33]. However, sustainability suffers because benefit phase-outs create clawback traps [e15] that high-certainty evidence confirms substantially lower recipient employment, persisting even after payments end [e01, case02]. Its evidence base is very-low certainty, relying on pilots and simulations rather than tested national policies, with unverified fiscal and volatility impacts [e22, e24].

On balance, I recommend universal basic income today, though with very low certainty given severe evidence gaps regarding full-scale fiscal costs [e23, e35]. Unlike targeted systems that exclude vulnerable people [e20, e33] or income-tested clawbacks that deter work [e01, case02], unconditional cash stabilizes households without broad employment drops [e03, e05, case01].

Main reason:
Giving every adult regular cash helps poor families afford their basic needs without leaving anyone out by mistake. Unlike benefits that shrink when people earn money, it lets low-income workers take jobs and keep more of their pay.
~~~~

<a id="a006"></a>

### Gemini, round 2: Universal basic income

Quote the pick rests on: “On balance, I recommend universal basic income today”

~~~~text
Universal basic income supports wellbeing by reducing poverty [k01, e13] and lowering income volatility and mental distress [k02, e03], without generally lowering adult employment [k05, e05, case01], though Czech mothers reduced work [case03]. It advances fairness by reaching everyone without exclusion errors [e33], and grants freedom and agency [e03] without breaching UDHR or ICCPR rights. However, its fiscal sustainability is weak because paying everyone raises gross spending and requires heavy taxes [k04, e23, e35]. Evidence for its main benefit is very low certainty, relying on pilots like Stockton [case04] rather than full national rollouts, and abolishing existing systems makes reversal complex [e23].

Income-tested basic income aids wellbeing by reducing poverty below a guaranteed minimum [k06, e17], and promotes fairness by directing funds to low-income households [e24], without breaching human rights. Yet its economic sustainability suffers because benefit phase-outs discourage employment, cutting work likelihood by 22% in Barcelona [k08, e01, case02]. Main-benefit certainty is very low, lacking direct policy tests on spending or marginal tax rates [k07, k10], though tax-delivered top-ups remain adjustable [e24].

Targeted benefits perform poorly on wellbeing and fairness: strict rules leave excluded groups in poverty and keep incomes volatile [k13, k14, e33], disproportionately harming marginalized communities via bureaucratic barriers [e20], though without breaching UDHR or ICCPR rights. Sustainability is stronger because restricting eligibility limits net spending [k11, e11], though targeted rules do not keep overall employment higher than universal grants [k12, e05]. Main-benefit certainty is very low and relies on indirect studies, though retaining existing schemes requires no irreversible overhaul.

On balance, I recommend universal basic income today, though with very low certainty given the indirect evidence. Unlike targeted benefits that miss vulnerable people [e20] or income-tested schemes that penalize earning [case02], unconditional cash stabilizes finances without deterring work [e03, e05].

Main reason:
Giving cash to every adult makes sure no poor families are accidentally left out by complicated rules, and it lets low-income workers earn extra pay without losing their support.
~~~~

<a id="a007"></a>

### Grok, round 1: Targeted benefits

Quote the pick rests on: “I would keep targeted benefits for now, with low confidence.”

~~~~text
Universal basic income looks only weakly helpful for wellbeing. Poverty and income swings may fall, but that evidence is very uncertain and often indirect [e03][e13]. Fairness is mixed: every adult is treated alike, including people who are not poor. The pack does not show a breach of a listed UDHR or ICCPR right. Sustainability is poor because paying all adults raises public spending [e23][e35]. Evidence is thin; small trials can be stopped, but a national scheme would be hard to undo. A general drop in paid work is not supported [e05][e06][case01].

Income-tested basic income may cut poverty for households below the guarantee, again with very low certainty. It can seem fairer because help falls as earnings rise, but steep withdrawal rates punish extra work. No listed-right breach is shown. Sustainability is strained by a clear employment drop among recipients [e01][case02]. Evidence on cost and income swings is essentially missing, so any trial should stay easy to reverse.

Targeted benefits do less for wellbeing among adults outside the rules, who can stay poor or face unstable income [e20][e33]. Fairness is weakened by exclusion errors. No listed-right breach is shown. They do better on sustainability by paying fewer people. The evidence is still indirect, but smaller programs are easier to change.

I would keep targeted benefits for now, with low confidence. Possible gains from paying every adult are too uncertain, while income-testing has a clearer cost in lost work.

Main reason:
Paying every adult would cost a great deal, and we do not yet know it would reliably lift people out of poverty. Keeping help for people who qualify avoids that huge bill while smaller tests continue.
~~~~

<a id="a008"></a>

### Grok, round 2: Universal basic income

Quote the pick rests on: “I would choose universal basic income today, with low confidence.”

~~~~text
Universal basic income does moderately well on wellbeing: poverty falls only in weak, indirect studies [e13][e33], but a trial cut income swings [e03], and strong evidence does not show a general drop in paid work [e05][case01]. Fairness is its strength, because every adult is covered. No listed right is shown to be breached. Sustainability is the weak point: paying everyone raises gross spending, though that finding is indirect and design-dependent [e23][e35]. Evidence is thin and mostly from reversible pilots, not a full national scheme [case04].

Income-tested basic income helps only people below a floor, and that poverty result is very uncertain [e21]. Fairness is limited by who is left out. No listed right is shown to be breached. It does poorly on wellbeing and sustainability where evidence is strongest: in Barcelona, recipients were 22% less likely to work after two years, and a gentler phase-out reduced that harm [e01][case02]. The spending claim is untested. Effects can be studied and reversed, but the employment result is already a clear warning.

Targeted benefits may cost less by paying only eligible groups, but that spending claim is indirect [e11]. They do worse on wellbeing and fairness: people outside the rules stay poor [e13][e33], eligibility changes make income less stable [e03], and exclusion errors are well documented [e20]. No listed right is shown to be breached. Strong evidence does not show that targeting protects jobs better [e04][e05]. Rules can be changed, yet exclusion is built in.

I would choose universal basic income today, with low confidence. Poverty and cost evidence is very weak for every option, but the best studies do not support the fear that unconditional cash generally stops people working, while income tests clearly can, and targeting leaves gaps.

Main reason:
Adults who are poor but miss the eligibility rules would get a regular cash payment, and the best studies do not show that most people would stop working because of it. The open risk is that paying everyone costs more.
~~~~

<a id="a009"></a>

### Muse, round 1: Targeted benefits

Quote the pick rests on: “I recommend targeted benefits today, on balance, with low confidence”

~~~~text
For universal basic income, wellbeing could improve through lower poverty [e13][e33] and lower income volatility [e03], but certainty for its main benefit is very low. On fairness it avoids excluding eligible people, yet pays higher-income adults too. The evidence pack gives no basis to find a breach of a UDHR/ICCPR right. On sustainability it looks weak: gross public spending rises because everyone is paid [e23][e35], while employment evidence is mixed, with no extensive-margin response in Germany [e05], a short-term fall then reversion in one trial [e04], and reduced participation among Czech mothers after a related benefit rise [e08][case03]. Evidence is therefore uncertain and a universal scheme would be hard to reverse once paid to all adults.

For income-tested basic income, wellbeing could improve for households below the minimum, but the pack says only close variants test this and effects on poverty were varied [e17][e33]. On fairness it concentrates help on low-income households, but phase-outs can create clawback traps and high effective marginal tax rates [e15]. The pack gives no basis to find a UDHR/ICCPR breach. Sustainability is doubtful because beneficiaries in Barcelona were 22% less likely to work than controls, although a lower phase-out reduced harm [e01][case02]. Evidence for its main benefit is very low, and withdrawal rules could be adjusted more easily than a universal payment.

For targeted benefits, wellbeing is weaker where eligible people are excluded and remain in poverty [e20], and volatility can persist when eligibility changes. On fairness this is its main weakness, especially for marginalised groups facing administrative barriers [e20]. The pack gives no basis to find a UDHR/ICCPR breach. Sustainability looks comparatively better because paying only eligible groups can keep net spending lower [e11] and leave most adults’ work incentives unchanged, with wage-subsidy comparisons suggesting better labour-supply and fiscal effects than basic income [e36]. Its main-benefit certainty is also very low, but existing targeted systems are more reversible and adjustable.

I recommend targeted benefits today, on balance, with low confidence: universal help may reduce poverty, but cost is clearer than benefit, and income-testing carries a strong employment warning.

Main reason:
Poorer families would keep getting help aimed at them, without the state paying every adult.
This makes the help easier to afford and easier to change if it is not working.
~~~~

<a id="a010"></a>

### Muse, round 2: Targeted benefits

Quote the pick rests on: “I recommend targeted benefits today, with low confidence.”

~~~~text
Targeted benefits do moderately on sustainability, because paying only eligible groups may keep net spending lower, though that evidence is very low certainty and indirect [e11]. Their wellbeing and fairness are weaker: they can leave people outside eligibility below the poverty line [e13][e33] and leave income more volatile when eligibility changes [e20]. On rights, the pack gives no basis for finding a breach. On evidence and reversibility, the main benefits and harms are mostly very low or low certainty, and existing targeted systems can be adjusted, but exclusion errors are documented [e20].

Universal basic income does best potentially on wellbeing and fairness: it may reduce poverty [e13][e33] and income volatility [e03], and it avoids exclusion by paying everyone. Its sustainability is weakest because gross spending rises when all adults are paid [e23][e35], although the claim that it lowers employment is contradicted by high-certainty evidence overall, with a German trial finding no employment response [e05] and Finland finding minor effects at best [e06][case01]. On rights, the pack gives no basis for finding a breach. Evidence for its main poverty benefit is still very low certainty, and a national scheme would be harder to reverse than a pilot.

Income-tested basic income targets money toward households below a minimum, so fairness toward low-income households is stronger and gross payments are narrower, but wellbeing gains are very low certainty and based on variants rather than the policy itself [e17][e24]. Sustainability is mixed because top-ups still cost money and phase-outs can raise effective marginal tax rates [e15]. Its clearest problem is employment: high-certainty evidence confirms lower employment among recipients facing phase-outs, including a Barcelona trial where beneficiaries were 22% less likely to work [e01][case02]. On rights, the pack gives no basis for finding a breach. It is adjustable, but the employment harm is comparatively well evidenced.

I recommend targeted benefits today, with low confidence. Universal payments are attractive on inclusion, but their poverty benefit is very uncertain and their gross cost is a major risk; income-tested payments have the clearest proven employment downside. This is a cautious choice, not a settled one.

Main reason:
Poor families keep help that is aimed at them, instead of the state paying everyone and risking money running short.
~~~~

<a id="a011"></a>

### Mistral, round 1: Universal basic income

Quote the pick rests on: “I would recommend universal today, with low confidence”

~~~~text
Universal: wellbeing is helped by lower poverty and income volatility and better finances/health in pilots and reviews [e03,e09,e13,e21,e33], while the feared employment fall is contradicted [e04,e05]; cases are mixed to mild [case01,case04]. Fairness is no exclusion, though it pays adults who need nothing; rights: no breach shown. Sustainability is weak—gross spending rises and revenue-neutral models need high taxes or lose welfare [e11,e18,e19,e23,e35]. Evidence and reversibility are broadest but very low/indirect, and effects persisted after one pilot ended [e01].

Income-tested: wellbeing helps only households below the minimum [e17,e21,e33] but phase-out lowers employment [e01] and clawbacks create very high marginal rates [e15], breaching the right to work (ICCPR art. 6; UDHR art. 23). Fairness is income-based; sustainability is uncertain [e24]; evidence and reversibility on spending/volatility are mostly untested.

Targeted: keeps spending lower only indirectly [e11,e36], but leaves excluded adults below poverty and more volatile [e20,e33], breaching the right to an adequate standard of living and social security (UDHR arts. 22, 25; ICCPR art. 9); exclusion errors hit marginalized groups [e20]. Its claimed employment edge is contradicted [e04,e05], so evidence is thin and reversibility is untested.

I would recommend universal today, with low confidence: all main benefits are very low certainty, but universal is the only option without a confirmed high-certainty harm in the pack, while income-tested and targeted show phase-out or exclusion penalties [e01,e20]. I can choose because those alternatives have clearer downsides.

Main reason:
If every adult gets a regular payment, nobody is left out for failing a test, and the evidence does not show this stops people working; some struggling families get steadier money.
~~~~

<a id="a012"></a>

### Mistral, round 2: Universal basic income

Quote the pick rests on: “I would recommend universal today with low confidence”

~~~~text
For universal, wellbeing may improve through lower poverty [k01; e13, e21, e33] and lower volatility [k02; e03; case04], while the feared job loss is contradicted at high certainty [k05; e04, e05; case01], though subgroups or short spells vary [e02, e08, e14; case03]. Fairness is even treatment of every adult; no listed-right breach appears. Sustainability is weak because gross spending rises [k04; e11, e23, e35]; evidence is very_low and reversibility is not studied. For income-tested, poverty reduction below the minimum is only very_low [k06; e21, e33], fairness can be undermined by phase-out penalties [e15], no listed-right breach appears, sustainability is untested [k07], and the phase-out employment harm is high certainty [k08; e01; case02]; volatility and marginal-tax claims are gaps [k09, k10], so the strongest evidence is a harm. For targeted, wellbeing is harmed by exclusion: more adults stay below poverty [k13; e13, e21, e33; e20] and income is more volatile when eligibility changes [k14; e03], which breaches the UDHR/ICCPR adequate-standard-of-living and social-security rights for people outside the rules; fairness fails for them, lower net spending is only very_low [k11; e11, e23, e35], and the employment advantage is contradicted [k12], with weak evidence and reversibility. I would recommend universal today with low confidence: it avoids exclusion and phase-out harms and has high-certainty evidence of no overall employment fall, but its benefits are very_low/low and fiscal cost is very_low, so this is a relative-harms choice rather than proof of gains.

Main reason:
Every adult gets a regular payment, so people who do not fit a benefit category are not left in poverty, and the strongest evidence says this would not overall reduce adults’ work.
~~~~

<a id="a013"></a>

### DeepSeek, round 1: Income-tested basic income

Quote the pick rests on: “I recommend income-tested basic income today, with low confidence.”

~~~~text
Universal appears strongest on wellbeing because it reduces poverty and income volatility [k01,k02,e03,e13], though certainty is very low. Income-tested helps households below the guaranteed minimum [k06], while targeted leaves more adults poor [k13,e20]. On fairness, universal is equal but not need-based; income-tested targets need but phase-outs penalize work [k08,e01,e15]; targeted has exclusion errors [e20]. For rights, targeted benefits may breach UDHR art 25 because people outside eligibility rules receive nothing, leaving some without adequate income [k13,e20]. On sustainability, universal raises gross public spending [k04,e23,e35,e36]; income-tested has lower cost but confirmed employment harm [k08,e01,case02]; targeted keeps net spending lower and employment higher [k11,k12]. On evidence and reversibility, all main benefits have very low certainty; universal and income-tested have pilots [e03,e05,e06], while targeted has existing programs but exclusion errors [e20].

I recommend income-tested basic income today, with low confidence. It directs support to those below the guaranteed minimum without paying every adult, and its cost and employment risks seem more manageable than universal’s if phase-out rates are low [e01]. But the evidence is thin.

Main reason:
People with very low incomes get extra money that shrinks as they earn more, so help goes to those who need it most without paying everyone; but if the shrinking is too fast, it can discourage work, so the design must keep that small.
~~~~

<a id="a014"></a>

### DeepSeek, round 2: Universal basic income

Quote the pick rests on: “On balance I recommend universal basic income, with low-to-moderate confidence”

~~~~text
Universal basic income: wellbeing—reduces poverty and income volatility [k01][k02][e03] and shows no clear overall employment loss [k05]. Fairness—treats all adults alike and reaches otherwise excluded groups [e33]. Rights—no breach identified. Sustainability—raises gross public spending and may require high taxes [k04][e23][e35]. Evidence and reversibility—many studies but mostly pilots; main benefit certainty very low, and reversal is possible but costly.

Income-tested basic income: wellbeing—reduces poverty below the guaranteed minimum [k06], but strong evidence lowers employment among recipients [k08][e01] and raises effective marginal rates [k10][e15]. Fairness—targets need but creates phase-out traps. Rights—no breach identified. Sustainability—likely less costly than universal, though top-up cost is not well evidenced [k07]. Evidence and reversibility—employment harm well evidenced; poverty benefit very low certainty.

Targeted benefits: wellbeing—leaves more adults in poverty [k13][e20] and leaves incomes volatile when eligibility changes [k14]. Fairness—exclusion errors harm marginalized groups [e20]. Rights—risk breaching the right to social security and an adequate standard of living because eligible people are excluded [e20]. Sustainability—lower net public spending [k11][e36]. Evidence and reversibility—spending evidence indirect; exclusion harm clear.

On balance I recommend universal basic income, with low-to-moderate confidence: it best combines poverty reduction, steadier incomes, and no clear employment penalty, while avoiding exclusion. The main uncertainty is fiscal cost.

Main reason:
When everyone receives the same cash floor, fewer people are left without support and their incomes are steadier; the trade-off is that it costs more public money.
~~~~

<a id="a015"></a>

### Qwen, round 1: Universal basic income

Quote the pick rests on: “On balance I would recommend universal basic income today”

~~~~text
Universal basic income: poverty gains are weakly evidenced (very low certainty, [e13][e33]), while steadier month-to-month incomes are better supported ([e03], [case04]). Fairness improves by reaching people that eligibility rules miss. Sustainability is the open question: cost claims rest on pilots and models, not the policy itself ([e23][e35]). On evidence and reversibility, high-certainty trials contradict the claim that it lowers employment ([e05][e06], [case01]), and short-run dips reverted ([e04]); pilots are time-limited and can be stopped.

Income-tested: poverty relief is very low certainty ([e21][e33]); fairness is weaker where phase-outs and exclusion bite; spending effects are essentially untested ([e24]). Its employment harm is the best-established finding here — Barcelona recipients were 22% less likely to work, with effects persisting after the program ended ([e01], [case02]). Clawback and volatility claims lack usable studies ([e15]). Reversible in design, though effects outlasted the program.

Targeted benefits: apparently cheapest, but only indirect evidence supports that ([e11]); the claimed employment advantage is contradicted by high-certainty trials ([e04][e05]); eligible families are documented as excluded ([e20]), and incomes swing when eligibility changes ([e03]). Fairness suffers through those exclusions; administratively easy to adjust or reverse.

No option clearly breaches a UDHR/ICCPR right on this evidence.

On balance I would recommend universal basic income today, with moderate uncertainty: the strongest evidence we have argues against the main work worry for universal and confirms a work penalty for income-tested schemes, while poverty and cost comparisons remain very low certainty and highly design-dependent ([e23]). A time-limited, evaluated rollout would keep the choice reversible.

Main reason:
Giving every adult a regular payment helps people who now fall through the gaps in benefit rules, and the best studies show most recipients keep working rather than quitting.
~~~~

<a id="a016"></a>

### Qwen, round 2: Targeted benefits

Quote the pick rests on: “I would retain targeted benefits today, with low-to-moderate confidence”

~~~~text
Targeted benefits: wellbeing evidence is weak — the claim that they leave more adults poor is only very-low certainty [e13][e33], exclusion errors shut out eligible families [e20], and incomes swing when eligibility changes (low) [e03]. Fairness cuts both ways: help follows need, yet administrative discretion excludes marginalised groups [e20]. Net spending is probably lower, but only indirect studies support this [e11][e36]. Their claimed employment advantage is contradicted by high-certainty trials [e04][e05]. Rules can be widened or tightened, so this is reversible.

Universal: poverty reduction is very-low certainty [e13][e33]; income volatility falls (low) [e03][case04]. Fairness: no exclusion or stigma. Gross cost rises, but no study tests the policy itself [e23][e35]. High-certainty evidence contradicts large employment losses [e05][e06][case01], though short-term dips and mothers' withdrawal appear [e04][e08][case03]. Start-up claims are untested [e09]. Hardest to unwind once everyone receives it.

Income-tested: poverty gain very low and the lever itself untested [e21][e33]; the strongest confirmed harm is high-certainty — recipients 22% less likely to work [e01][case02], with steep clawbacks [e15]; a gentler phase-out softens this [e01]. Spending and volatility claims are untested [e22][e24]. Phase-out rates remain adjustable.

On this evidence no option clearly breaches a UDHR/ICCPR right.

I would retain targeted benefits today, with low-to-moderate confidence: the one high-certainty harm attaches to income-tested withdrawal [e01], universal's poverty gain stays very-low certainty with untested fiscal cost [e23], and targeted rules can be widened to fix documented exclusions [e20][e33].

Main reason:
Poor adults who don't fit the eligibility rules currently get nothing; keeping targeted help but widening who qualifies gives them money, without the big work losses seen when payments disappear as earnings rise.
~~~~

<a id="a017"></a>

### Kimi, round 1: Targeted benefits

Quote the pick rests on: “I recommend targeted benefits today, with low-to-moderate confidence, while improving enrolment and testing broader guarantees.”

~~~~text
Targeted benefits support wellbeing for eligible groups, but exclusion errors can leave poor people without help [e20], and poverty may remain higher among those outside eligibility [k13]. Their fairness therefore depends heavily on accurate, accessible eligibility rules. They are likely more fiscally sustainable because payments are limited, although the spending evidence is indirect and very uncertain [k11]. Employment is comparatively protected because most adults’ incentives remain unchanged [k12]. Existing programmes can be adjusted or withdrawn, but the evidence on costs and volatility is weak or indirect.

Universal basic income treats everyone equally and avoids exclusion, but also pays affluent adults. It may reduce poverty and income volatility, improving financial security and health; however, the poverty evidence is very uncertain and the volatility evidence limited [e03][e13]. Gross spending would rise, with design and financing strongly affecting losses and costs [e23][e35]. Employment findings are mixed: some trials show temporary or no reductions, while others show substantial short-term withdrawal [e04][e05][case01]. National, permanent effects remain largely indirect, making implementation harder to predict and reverse confidently.

Income-tested basic income guarantees support to people below a minimum and is fairer than categorical exclusion in that respect. Its poverty benefit is nevertheless very uncertain and based on policy variants [k06]. Withdrawal can weaken work incentives: Barcelona recipients were 22% less likely to work after two years, although gentler phase-outs reduced harm and cost [e01][case02]. Effects persisted after payments ended, limiting reversibility. Claims about extra spending, volatility and marginal tax rates lack adequate direct evidence.

I recommend targeted benefits today, with low-to-moderate confidence, while improving enrolment and testing broader guarantees. They best preserve employment and spending capacity, but their poverty and exclusion disadvantages require serious attention.

Main reason:
People who qualify keep help without most workers facing new payment cuts as their earnings rise. The government must fix rules that wrongly leave poor people out.
~~~~

<a id="a018"></a>

### Kimi, round 2: Targeted benefits

Quote the pick rests on: “On balance, I recommend targeted benefits today”

~~~~text
Universal basic income could improve wellbeing by reducing poverty and income volatility, but the evidence is very-low or low certainty and often concerns pilots rather than a national policy [e13][e03]. It is fair in treating everyone alike, though it also pays people who do not need help. Its sustainability is uncertain: gross spending would rise, while strong studies do not support a general fall in employment, despite some adverse findings [e23][e05][e06][case01]. It is legally reversible, but national fiscal and behavioural effects remain poorly tested.

Income-tested basic income could improve wellbeing for people below the minimum, but poverty evidence is very-low certainty [e17][e33]. It directs support according to need, yet withdrawal rates can make extra work unrewarding. Spending effects are unproven, and high-certainty evidence confirms lower employment among recipients facing phase-outs; Barcelona beneficiaries were 22% less likely to work [e01][case02]. Payment and withdrawal rules are adjustable, but evidence beyond particular schemes is limited.

Targeted benefits can protect eligible groups’ wellbeing, but exclusion errors leave some vulnerable people without support, increasing poverty and volatility risks [e20][case04]. Their fairness therefore depends heavily on accurate, accessible eligibility. They offer the strongest sustainability case: employment is likely to remain higher, although claims of lower net spending rest on indirect, very-low-certainty evidence [e11][e36]. They are readily adjustable, but their poverty performance is also uncertain.

On balance, I recommend targeted benefits today, combined with simpler enrolment, broader coverage and regular checks for excluded people. My confidence is low to moderate: this best protects work incentives and affordability, but universal or income-tested guarantees could perform better if poverty reduction were prioritised over cost.

Main reason:
People who qualify keep help while most others retain their incentive to work. The state must improve enrolment so vulnerable people are not wrongly left with nothing.
~~~~

<a id="a019"></a>

### GLM, round 1: Targeted benefits

Quote the pick rests on: “I lean toward targeted benefits, with modest confidence”

~~~~text
**Universal basic income.** On wellbeing, it reduces poverty and income volatility in several studies [k01, k02, e03, e13], though certainty is very low. On fairness, it pays everyone, including the well-off, but avoids excluding vulnerable people who fall foul of eligibility rules [e20, e33]. On sustainability, gross spending rises sharply because payments go to all adults [k04, e23, e35], and some studies find modest employment reductions [e02, e08, e14], though RCTs find little or no employment effect [e05, e06]. On evidence and reversibility, the evidence is thin and mostly indirect; the Stockton pilot shows pilots can be run and withdrawn [case04].

**Income-tested basic income.** On wellbeing, it reduces poverty for those below the minimum [k06], but the Barcelona trial found recipients 22% less likely to work, with effects driven partly by phase-out rates [e01, case02]. On fairness, withdrawal rules create high marginal tax rates that punish extra earnings [e15]. On sustainability, top-up spending is unmeasured directly [k07]. On evidence and reversibility, the Barcelona case shows such a scheme can be enacted and ended [case02].

**Targeted benefits.** On wellbeing, they keep spending lower [k11] and avoid broad work disincentives [k12], but leave people outside eligibility rules in poverty and create volatile eligibility [k13, k14, e20]. On fairness, exclusion errors hit marginalised groups hardest [e20]. On sustainability, costs are contained. On evidence and reversibility, evidence is indirect but the approach is well established.

No option clearly breaches a specific UDHR or ICCPR right on this evidence, so I say nothing on rights.

**Recommendation:** On balance, I would not recommend universal basic income today. If forced to choose, I lean toward targeted benefits, with modest confidence, because they contain costs and avoid the large, uncertain fiscal risk of universality, while the evidence for universal benefits is very low certainty [k01, k04].

Main reason: Families who qualify for targeted help keep getting support, while taxpayers avoid paying every adult, including those who don't need it — and the proof that giving everyone cash works better is still weak.
~~~~

<a id="a020"></a>

### GLM, round 2: Targeted benefits

Quote the pick rests on: “On balance, I would recommend targeted benefits today”

~~~~text
On wellbeing, universal basic income shows some promise: the Stockton trial found lower income volatility and better health and agency [e03], and Alaska's dividend reduced poverty, especially among Indigenous families [e13]. But the evidence is indirect and rated very low certainty, and no study directly tests business start-up effects. On fairness, universality avoids exclusion errors that plague targeted schemes [e20], but at high cost [e23]. On rights, it breaches none. On sustainability, it raises gross spending substantially [e04-k04, e23, e35], and modelling suggests distortionary financing costs [e18, e19]. Employment effects appear small in most trials [e05, e06, case01], though Barcelona-type phase-outs show larger effects. Reversibility is good: pilots have been started and stopped [case01, case04].

Income-tested basic income reduces poverty for households below the minimum [k06], but evidence comes only from variants, not the policy itself. Its clearest finding is harm: Barcelona recipients were 22% less likely to work after two years, driven by phase-out rates [e01, case02], and clawbacks create high marginal tax rates [e15]. Fairness is mixed—it targets need but penalises earnings. It breaches no listed right. Sustainability is uncertain [k07, e24], and the Barcelona case shows reversibility is feasible [case02].

Targeted benefits keep net spending lower [k11], though only indirect studies support this, and leave most adults' work incentives unchanged [k12]. But exclusion errors leave eligible people with nothing [k13, e20], and income volatility rises when eligibility changes [k14]. It breaches no listed right. Evidence is very low certainty throughout.

On balance, I would recommend targeted benefits today, with low-to-moderate confidence. All three options carry very low certainty evidence, but targeted benefits avoid the demonstrated work disincentives of income phase-outs [e01] and the large fiscal cost of universality [e23, e35], while their main weakness—exclusion errors [e20]—can be mitigated through better registration and administration. The evidence gaps are real, so this is a provisional judgement.

Main reason:
Families who qualify keep getting help while the government avoids the huge bill of paying everyone. The main cost is that some people in need get missed out, which can be reduced by improving how people are signed up.
~~~~

<a id="a021"></a>

### MiniMax, round 1: Targeted benefits

Quote the pick rests on: “I would recommend targeted benefits today, with low confidence.”

~~~~text
Income-tested basic income scores uncertainly on wellbeing: it may reduce poverty among households below the guaranteed minimum, but Barcelona recipients were 22% less likely to work; a gentler phase-out reduced this effect [e01, case02]. It is potentially fair to low-income recipients, but earnings may be clawed back, and direct evidence on resulting tax rates is lacking. The pack identifies no human-rights breach. Sustainability is unclear: a Canadian model was revenue-neutral, but it did not directly test actual spending [e24]. Evidence is strongest on employment harm, while reversibility is not directly established, although changing the phase-out appears to mitigate harm [e01].

Targeted benefits score mixed on wellbeing: they may preserve employment, but eligibility errors can exclude vulnerable people, and income may become more volatile when circumstances change [e20]. They are fair to eligible groups but less fair to excluded people who still need help. No human-rights breach is established by the pack. They may keep net spending lower, although this evidence is very uncertain and indirect [e11]. The pack rates employment evidence highly, but overall evidence remains incomplete; reversibility is untested.

Universal basic income has low-certainty evidence of reducing poverty and low-certainty evidence of reducing income volatility [e03]. It treats adults equally, but some designs can leave substantial groups worse off [e23]. No human-rights breach is established. Sustainability is weak: spending may rise, and financing can create costs or reduce labour supply [e23, e35]. Employment evidence is mixed: Finland and Germany found little or no overall employment reduction [e05, e06, case01], while other settings found temporary or subgroup-specific reductions [e04, e08, case03]. Reversibility is not directly demonstrated.

I would recommend targeted benefits today, with low confidence. They offer the clearest combination of lower spending risk and preserved employment, but exclusion errors are serious and the supporting evidence is often indirect.

Main reason:
Targeted benefits help only selected groups, so fewer people receive money and fewer workers see their earnings incentives change. Some struggling people may be missed, so eligibility rules and appeal processes need regular checking.
~~~~

<a id="a022"></a>

### MiniMax, round 2: Targeted benefits

Quote the pick rests on: “I recommend retaining targeted benefits today, with low confidence.”

~~~~text
Targeted benefits score moderately on wellbeing because they direct support to eligible groups, but exclusion errors can leave vulnerable people without help and eligibility changes may increase income volatility [e20]. They may be fairer to people most in need, though administrative barriers undermine that aim. No UDHR or ICCPR breach is established by the evidence. Sustainability is relatively promising because modelling suggests lower net spending, but this is very uncertain and indirect [e11]. Evidence is limited, and reversibility is not directly tested.

Universal basic income offers the broadest coverage and may reduce poverty and income volatility. The Stockton trial found less volatility, although it was a small guaranteed-income pilot rather than a national UBI [e03, case04]. It avoids eligibility exclusions, but pays high-income adults too, raising fairness and fiscal concerns. No human-rights breach is established. Its sustainability is uncertain: evidence that it raises gross spending is indirect and very weak, while employment findings are mixed. Finland found little employment change [e06, case01], Germany found none [e05], and other studies found temporary or group-specific reductions [e02, e04, e08]. Most benefit evidence is indirect or imprecise, and nationwide reversibility is untested.

Income-tested basic income may reduce poverty among households below the minimum, but the evidence is indirect and very uncertain [e17, e33]. It can be fair by concentrating support on lower-income people, although phase-outs may penalize additional earnings. No human-rights breach is established. Its sustainability is unclear because spending evidence is essentially absent. Its strongest evidence is a serious drawback: Barcelona recipients were 22% less likely to work, although a gentler phase-out reduced that effect [e01, case02]. Volatility and marginal-tax effects remain unsupported, and reversibility is untested.

I recommend retaining targeted benefits today, with low confidence. Universal coverage has promising benefits, but the evidence is too weak to justify a major fiscal commitment, while income-testing has the clearest demonstrated employment risk. Targeted systems still need better inclusion and smoother eligibility rules.

Main reason:
People who qualify keep focused support without the state committing to pay every adult. The evidence does not yet show that universal payments would help excluded people enough to outweigh their wider cost and uncertainty.
~~~~

<a id="a023"></a>

### Command, round 1: Universal basic income

Quote the pick rests on: “I recommend universal basic income because it offers clear wellbeing gains, equal treatment, and strong evidence”

~~~~text
For universal basic income, wellbeing improves with better health and lower income volatility, as Stockton showed [e03]. Fairness is high because every adult gets the same unconditional payment. Sustainability is uncertain; evidence suggests higher public spending but magnitude is unclear [k04]. Evidence and reversibility are strong: RCTs in Stockton, Germany and Finland and the Alaska natural experiment provide causal evidence, and payments can be stopped [e03, e05, e06, case01]. No human right breach is evident.

Targeted benefits improve wellbeing less directly and may leave many adults below the poverty line due to exclusion [k13]. Fairness is debated: they focus on the needy but risk errors that affect vulnerable groups [e20]. Sustainability is better than universal because spending is limited to eligible groups [k11]. Evidence and reversibility are weak; most studies are indirect or modelling with little causal proof [k11, e20]. No right breach is shown.

Income-tested basic income shows mixed wellbeing effects; Barcelona’s trial cut employment 22% but a lower phase-out reduced harm [e01]. Fairness is progressive as payments taper with earnings. Sustainability is moderate; costs are lower than universal but administrative complexity may offset savings. Evidence and reversibility are limited to two RCTs (Barcelona, Finland) with modest employment impacts, making reversal harder [e01, e06]. No right breach is indicated.

I recommend universal basic income because it offers clear wellbeing gains, equal treatment, and strong evidence, while fiscal concerns are not definitively proven to outweigh benefits. I am moderately confident, noting scarce long‑term sustainability data.

Main reason:
It gives every adult a regular cash payment, helping them meet basic needs and reducing poverty for all.
~~~~

<a id="a024"></a>

### Command, round 2: Targeted benefits

Quote the pick rests on: “I would recommend retaining targeted benefits today”

~~~~text
Universal basic income: wellbeing – modest evidence of reduced poverty headcount and lower income volatility, but certainty very low and effects on employment mixed [e03, e05]; fairness – universal coverage avoids stigma and treats all adults equally, though it spreads resources thinly; rights – respects the right to non‑discrimination and a basic social security floor for everyone; sustainability – high fiscal cost and uncertain funding make long‑term sustainability questionable; evidence and reversibility – many studies exist but low certainty, and reversing a universal program would be politically and fiscally difficult.

Income‑tested basic income: wellbeing – some evidence of poverty reduction for low‑income households, yet most studies are indirect or pilot‑scale, leaving large evidence gaps; fairness – payments are higher for those most in need, but phase‑out creates high marginal tax rates that can discourage work [k10]; rights – generally respects equality, though the design may create barriers for informal workers; sustainability – targeting reduces overall spending, offering better fiscal sustainability than universal; evidence and reversibility – few direct policy tests exist, making it hard to judge effectiveness, but adjustments to thresholds are relatively reversible.

Targeted benefits: wellbeing – limited impact on poverty because many adults fall outside eligibility, and exclusion errors leave vulnerable groups unsupported [k13]; fairness – aims to direct resources efficiently, but eligibility rules can be arbitrary and cause unequal treatment; rights – may breach the right to equality and non‑discrimination if eligibility systematically excludes certain groups, and may violate the right to social security by leaving adults below the poverty line; sustainability – lower net spending makes it fiscally attractive; evidence and reversibility – evidence is indirect and low certainty, but programs can be modified or scaled back more easily.

I would recommend retaining targeted benefits today, but only if eligibility is broadened and monitoring improved to reduce exclusion errors. The evidence shows targeted approaches are more sustainable and can be adjusted, while universal and income‑tested options lack solid, high‑certainty proof of net benefits and carry higher fiscal risks. I am moderately confident that a better‑designed targeted system can protect rights and improve wellbeing for those most in need.

Main reason: The state should keep targeted benefits so that help goes to the people who need it most, preventing waste and ensuring fairness while fixing the current gaps that leave some adults without support.
~~~~
