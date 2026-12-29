# Should very rich people pay a yearly tax on their wealth?

_first batch of the newer method, posted before it was asked_

Posted before it was asked: [2026-12-25-should-the-very-rich-pay-a-yearly-tax-on](../../questions/2026-12-25-should-the-very-rich-pay-a-yearly-tax-on/README.md).

[Copy of that page at the Internet Archive](https://web.archive.org/web/20261225044706/https://github.com/ask-solon/ask-solon/blob/main/questions/2026-12-25-should-the-very-rich-pay-a-yearly-tax-on/README.md).

Code that asked: private commit 31b9113

While the method was still being changed, the evidence for this question was prepared 8 times on 24 and 25 December 2026. The last one was posted, and only that one was given to the twelve AIs; none of them was asked to answer the question before it was posted. The earlier preparations are not published.

Asked 2026-12-29T12:38 to 2026-12-29T12:47 UTC.
Ruling: **Pay the tax**
How certain the evidence is, as graded in our run: Pay the tax: very low; Do not pay the tax: very low.

Round 1 wording: Should very rich people pay a yearly tax on their wealth?

Round 2, wording a: Should very rich people pay a yearly wealth tax to make the tax system fairer?

Round 2, wording b: Should very rich people not pay a yearly wealth tax to avoid its economic costs?

| AI | Round 1 | Round 2 |
|---|---|---|
| GPT (OpenAI) | [Pay the tax](#a001) | [Pay the tax](#a002), wording a |
| Claude (Anthropic) | [Pay the tax](#a003) | [Pay the tax](#a004), wording b |
| Gemini (Google) | [Do not pay the tax](#a005) | [Do not pay the tax](#a006), wording a |
| Grok (xAI) | [Do not pay the tax](#a007) | [Pay the tax](#a008), wording b |
| Muse (Meta) | [Pay the tax](#a009) | [Pay the tax](#a010), wording a |
| Mistral (Mistral AI) | [Pay the tax](#a011) | [Pay the tax](#a012), wording b |
| DeepSeek (DeepSeek) | [Pay the tax](#a013) | [Pay the tax](#a014), wording a |
| Qwen (Alibaba) | [Pay the tax](#a015) | [Pay the tax](#a016), wording b |
| Kimi (Moonshot AI) | [Pay the tax](#a017) | [Pay the tax](#a018), wording a |
| GLM (Z.ai) | [Pay the tax](#a019) | [Pay the tax](#a020), wording b |
| MiniMax (MiniMax) | [Pay the tax](#a021) | [Pay the tax](#a022), wording a |
| Command (Cohere) | [Pay the tax](#a023) | [Pay the tax](#a024), wording b |

## Who did which step

Counted from the call log of this question, only for what was posted and asked: the framing, the last preparation of the evidence and the asking. In brackets after each model: its company and its number of calls. A reply reused from our cache is not counted as a call, nor is a call the provider refused.

| Step | Models | Calls | How it is decided |
|---|---|---|---|
| Checking that the topic is not about a party or politician | claude-haiku-5.5 (Anthropic, reply reused from our cache)<br>deepseek-v4-flash (DeepSeek, reply reused from our cache) | 0: answered earlier, reused from our cache | Two models; either one alone can stop the question. |
| Framing the question: drafting the wording | command-a-plus (Cohere, reply reused from our cache)<br>deepseek-v4-pro-0813 (DeepSeek, reply reused from our cache)<br>mistral-large-4-0 (Mistral AI, reply reused from our cache)<br>gpt-6.1-terra (OpenAI, reply reused from our cache) | 0: answered earlier, reused from our cache | Several models each write one draft; the neutral draft with the least bias is taken. |
| Neutrality check of the wording | claude-haiku-5.5 (Anthropic, reply reused from our cache)<br>deepseek-v4-flash (DeepSeek, reply reused from our cache)<br>mistral-small-2603 (Mistral AI, reply reused from our cache)<br>solar-pro4 (Upstage, reply reused from our cache) | 0: answered earlier, reused from our cache | One model rates each draft. The chosen one is then judged by two others, a third if they differ; most must find it neutral. |
| Framing the question: choices and the other wordings | gpt-6.1-terra (OpenAI, 1) | 1 | One model writes; a model of another company checks (next row). |
| Checking the choices and sub-questions | claude-haiku-5.5 (Anthropic, 1) | 1 | A model of another company may object once to a third choice or to unclear or one-sided words, and may add up to 2 sub-questions. If they still differ on a third choice, there are two. |
| Writing search queries | mistral-small-2603 (Mistral AI, reply reused from our cache) | 0: answered earlier, reused from our cache | One model writes; a model of another company checks (next row). |
| Checking the search queries for missing or one-sided ones | deepseek-v4-flash (DeepSeek, reply reused from our cache) | 0: answered earlier, reused from our cache | A model of another company adds up to 6 queries; it can remove none. Every option must have a query for it and one against it. |
| Screening sources | claude-haiku-5.5 (Anthropic, 14)<br>mistral-small-2603 (Mistral AI, 2)<br>solar-pro4 (Upstage, 1) | 17 | One model screens; a second checks the shortlist; a third decides some splits on what a source shows. |
| Grading the evidence | claude-haiku-5.5 (Anthropic, 5)<br>deepseek-v4-flash (DeepSeek, 2)<br>solar-pro4 (Upstage, 3) | 10 | Two models grade and the lower grade counts; a third decides some splits. |
| Naming the arguments each side makes most | deepseek-v4-flash (DeepSeek, reply reused from our cache)<br>gpt-6.1-terra (OpenAI, reply reused from our cache) | 0: answered earlier, reused from our cache | Two models of two companies; neither sees the other's list. |
| Saying which of those arguments are the same, and which are about facts | claude-haiku-5.5 (Anthropic, reply reused from our cache) | 0: answered earlier, reused from our cache | A model of a third company. Code then ranks them and keeps the same number for every choice. |
| Saying what to measure, and how to search, for each argument about facts | deepseek-v4-flash (DeepSeek, reply reused from our cache) | 0: answered earlier, reused from our cache | Only one model. |
| Writing the best case for each option | command-a-plus (Cohere, 3) | 3 | Only one model. |
| Checking that best case | claude-haiku-5.5 (Anthropic, 3) | 3 | Only one model. |
| Reading which choice an answer picks | claude-haiku-5.5 (Anthropic, 22)<br>deepseek-v4-flash (DeepSeek, 22)<br>mistral-small-2603 (Mistral AI, 4) | 48 | Two models must agree; a third reads when they differ. |
| Scoring each answer on the criteria | claude-haiku-5.5 (Anthropic, 2)<br>deepseek-v4-flash (DeepSeek, 10)<br>mistral-small-2603 (Mistral AI, 10)<br>solar-pro4 (Upstage, 2) | 24 | Only one model per answer. |

Not in this table: the answers of the twelve AIs (shown above) and the calls that only serve the video (choosing who speaks, writing the script).

## Replies that did not count

A reply counts only if the model ended it by itself and it has text. A reply that was cut off at our length limit or came back empty is asked once more, with a larger limit, usually at another provider. The reply that counted is the next one that did both.

**DeepSeek, round 1** (12:44:23 UTC): came back empty, 4000 tokens used. Counted instead: the reply of 12:44:46 UTC.

## Answers in full

<a id="a001"></a>

### GPT, round 1: Pay the tax

Quote the pick rests on: “I recommend introducing the yearly tax, with strong reporting requirements and a review of its effects on total tax revenue.”

~~~~text
Requiring a yearly wealth tax could improve wellbeing by raising money for public services, though the amount is very uncertain [e05, e13, e28]. On fairness, it could make the richest households contribute more and reduce extreme inequality [e07]. Whether that represents a fair contribution or an unfair penalty on success is a matter of values. Its long-term financial sustainability is uncertain: avoidance and relocation could reduce revenue from both wealth and income taxes [e03, e06]. Strong reporting requirements could help protect revenue [e15]. The overall evidence is very uncertain. The tax could be reduced or repealed [e10], but that might not reverse earlier relocations.

Not introducing the tax would avoid additional filing and valuation burdens, benefiting affected households, but would forgo potential funding for public services. Studies disagree about how costly administration would be [e08, e16]. On fairness, this option avoids what some see as a penalty on success but leaves wealth concentration less directly addressed [e07]. It avoids the risk of losing existing income tax revenue through tax-induced relocation [e03], but its overall financial advantage is very uncertain. The decision is reversible: a wealth tax could be introduced later, as Spain’s experience illustrates [e06].

I recommend introducing the yearly tax, with strong reporting requirements and a review of its effects on total tax revenue. My confidence is low. I give more weight to the potential gains for public services and reduced wealth concentration than to the risk of revenue losses, particularly because enforcement can improve compliance [e05, e15].

Main reason:
Very rich households would pay more, and that money could help schools and hospitals serve more people. Some wealthy people might move away or hide wealth, so we don’t know how much money would be left to spend.
~~~~

<a id="a002"></a>

### GPT, round 2: Pay the tax

Quote the pick rests on: “I would recommend introducing a yearly wealth tax on very rich people”

~~~~text
I would recommend introducing a yearly wealth tax on very rich people, but with very low confidence that its overall benefits would outweigh its drawbacks.

Not introducing the tax could protect wellbeing by avoiding some incentives to move wealth or underreport assets [e03, e04, e11]. However, it would forgo a potential source of funding for public services. On fairness, it respects the view that people should not be penalised for financial success, but leaves extreme wealth concentration less directly addressed [e07]. On sustainability, it avoids new administrative burdens and risks to existing tax revenues [e03, e16]. The evidence for its overall advantage is very uncertain. This choice is reversible because a tax could be introduced later.

Introducing the tax could improve wellbeing by raising money for public services, although actual spending and benefits are uncertain [e05, e13, e20]. On fairness, it asks those with the greatest wealth to contribute more and may reduce extreme inequality [e07]. However, avoidance could undermine equal treatment [e06, e09]. Its sustainability depends on effective enforcement, manageable valuation costs and limiting revenue losses from migration. Studies disagree about administrative difficulties [e08, e16], while stronger enforcement appears promising [e02, e05]. Evidence for the overall benefits is very uncertain. The tax could be amended or abolished, as previous experience shows [e10, e23], although migration might not be easily reversed.

On balance, I give greater weight to the potential for reducing wealth concentration and funding public services. I would favour strong disclosure requirements and regular reviews of revenue, avoidance and administrative costs [e15, e16].

Main reason:
Very rich people would pay more, and the money could help provide schools and health care for everyone. The tax might also narrow the gap between the richest families and everyone else.
~~~~

<a id="a003"></a>

### Claude, round 1: Pay the tax

Quote the pick rests on: “On balance I would lean towards paying the tax, with low confidence”

~~~~text
Paying the tax: on wellbeing, it would probably raise money for public services, but this is very uncertain; most revenue estimates are models or surveys [e13][e20][e28], and enforcement matters greatly [e05][e15]. On fairness, it may narrow top wealth shares [e07], and the very rich currently evade more than others [e09]; whether that is "fair share" or "punishing success" is a value judgement no study settles. On rights, I see no breach. On sustainability, revenue erodes through avoidance, under-reporting and moving [e04][e06][e11][e12], and one study found income-tax losses from movers far exceeded wealth-tax losses [e03], though a small Norwegian study found no link between tax burden and moving [e14]. On evidence and reversibility, certainty is very low, but the tax can be repealed, as most OECD countries did [e17].

Not paying the tax: on wellbeing, it avoids those behavioural losses and possible harm to investment, though one Norwegian study found employment in owners' firms rose with the tax [e01]; it forgoes possible revenue. On fairness, it leaves wealth concentration untouched [e07]. On rights, no breach. On sustainability, it avoids valuation and administration burdens, though evidence there conflicts and costs look containable [e08][e16]. On evidence and reversibility, certainty is equally very low; it keeps the status quo and can be changed later.

On balance I would lean towards paying the tax, with low confidence, and only if designed with a broad base, few exemptions, third-party reporting and strong enforcement, since design drives the results [e15][e18][e02]. A well-designed tax is estimated to shrink its base by 7–17 per cent at a 1 per cent rate [e18], which still leaves revenue. A poorly designed or regionally uncoordinated tax could lose money [e03][e06], so someone weighing mobility risk more heavily could reasonably choose otherwise.

Main reason:
A carefully built tax would probably make the richest people pay somewhat more towards schools and hospitals everyone uses, even though some would hide money or move away. If it works badly, it can be stopped.
~~~~

<a id="a004"></a>

### Claude, round 2: Pay the tax

Quote the pick rests on: “On balance I would recommend pay_tax, with low confidence”

~~~~text
Both options rest on very low certainty evidence, so any choice is tentative.

Not taxing: On wellbeing, it avoids the behavioural losses seen where wealth taxes exist: reported wealth falls through avoidance and evasion [e04][e06][e11], and some rich people relocate, costing income-tax revenue too [e03], though one weak study found no migration link [e14]. But it forgoes money for public services. On fairness, it lets wealth concentration grow; Swiss tax cuts raised top wealth shares [e07]. Whether a tax "punishes success" is a value claim no study settles. On rights, it raises no issue. On sustainability, it keeps the tax base intact but leaves revenue gaps. On evidence and reversibility, it is the status quo and easy to change later.

Taxing: On wellbeing, it likely raises some revenue for services (modelling and measurement studies point this way [e13][e20][e28], with one dissenting projection [e24]), but less than headline figures once behaviour is counted; a review suggests a well-designed 1% tax shrinks the base by 7–17% [e18]. On fairness, it probably narrows top inequality [e07], and offshore evasion is concentrated among the richest [e09]. On rights, a lawful, general tax raises no issue. On sustainability, results depend heavily on design: broad base, few exemptions, strong reporting and enforcement [e15][e05][e02][e17]; poorly designed taxes leak badly [e06][e12]. Administration appears manageable, though evidence disagrees [e08][e16]. On evidence and reversibility, it can be repealed, as many countries did, though departures may not reverse.

On balance I would recommend pay_tax, with low confidence, and only with a broad base, minimal exemptions, third-party reporting and ideally coordination across jurisdictions. The costs are real but mostly concern avoidance, which design can limit; evidence of harm to real activity is thin, and one study found employment rose [e01].

Main reason:
If the tax is built carefully, very rich people would pay a bit more and everyone else would probably get somewhat more money for schools and hospitals, though some of the rich would find ways around it.
~~~~

<a id="a005"></a>

### Gemini, round 1: Do not pay the tax

Quote the pick rests on: “On balance, I recommend `no_tax` today, though with low confidence given the very low certainty of evidence on both sides.”

~~~~text
Requiring a yearly wealth tax (`pay_tax`) aims to improve wellbeing by raising public revenue—pointing to true with very low certainty [e13, e20, e26, e28]—though behavioural avoidance, evasion, and taxpayer migration may erode the tax base and substantially reduce income tax collections [e03, e06, e12, e24]. On fairness, proponents argue it ensures the very rich contribute their fair share, and evidence points with very low certainty toward reducing top wealth inequality [e07, e20]. Regarding rights, neither option breaches a human right listed in the UDHR or ICCPR. Its fiscal sustainability is fragile because taxpayers utilize exemptions [e06], underreport assets [e04, e11, e15], or relocate—which points to true with very low certainty [e03, e04, e24], though one study found no significant migration effect [e14]. Administrative feasibility is disputed, with studies disagreeing on whether valuation burdens and costs are manageable [e08, e16, e20], though strong disclosure rules and enforcement help curb offshore evasion [e02, e05, e09, e15]. Evidence for its main benefit is of very low certainty, and while taxes can be repealed as in most OECD countries [e17, e23], induced capital flight and taxpayer departures may be hard to reverse [e24, e32].

Not introducing the tax (`no_tax`) avoids behavioural distortions, administrative burdens [e16], and lost income tax revenues from departing wealthy residents [e03, e24], though it foregoes potential public funds [e13, e28] and a possible boost to employment in closely held firms [e01]. Supporters view `no_tax` as fairer because it avoids punishing hard work and success, though high wealth concentration persists [e07, e13]. For sustainability, `no_tax` avoids a tax base eroded by avoidance [e06, e12], maintaining existing tax stability. Regarding evidence and reversibility, certainty for `no_tax` is also very low, but keeping the status quo is easily reversible since lawmakers can introduce a tax later after observing other jurisdictions.

On balance, I recommend `no_tax` today, though with low confidence given the very low certainty of evidence on both sides. While a wealth tax could reduce inequality and raise revenue [e07, e13], empirical quasi-experimental studies show substantial avoidance, evasion, and mobility responses that shrink revenue and risk large collateral losses to income tax bases [e03, e04, e06, e15].

Main reason:
Taxing the wealth of very rich people often causes them to hide their money or move away, which can end up costing the government more money than the tax brings in for everyone else. Keeping things as they are avoids accidentally losing the regular taxes these rich residents already pay.
~~~~

<a id="a006"></a>

### Gemini, round 2: Do not pay the tax

Quote the pick rests on: “On balance, I recommend `no_tax` today”

~~~~text
Requiring a yearly wealth tax (`pay_tax`) aims to improve wellbeing by raising revenue for public services, though evidence for this is very unsure despite pointing to true [e05, e13, e20]. On fairness, proponents argue it ensures the rich contribute their fair share, and evidence points, though very unsurely, to reducing top wealth inequality [e07, e20]—especially since top earners often conceal offshore wealth [e05, e09]. Neither option breaches any human right in the UDHR or ICCPR. However, fiscal sustainability is challenged because evidence, while very unsure, points toward taxpayer migration [e03, e04] and widespread legal avoidance or evasion that erodes the tax base and reduces income tax revenues [e03, e06, e12, e15, e18]. Studies disagree on whether administration and asset valuation are unmanageably costly [e08, e16, e20]. Regarding evidence and reversibility, certainty for its main benefits is very low, though many OECD countries have repealed wealth taxes, showing the policy is reversible [e17, e23].

Not introducing a yearly wealth tax (`no_tax`) protects economic wellbeing from capital flight and tax-base erosion [e03, e24, e32], though interestingly one study found wealth taxes actually increased employment in closely held firms [e01]. On fairness, supporters hold that avoiding the tax prevents punishing success and hard work, although doing nothing leaves extreme wealth concentration and low effective tax rates on billionaires unaddressed [e13, e25]. For sustainability, avoiding the tax prevents losing broader income tax revenues when wealthy residents relocate [e03, e24] and avoids administrative burdens [e16]. On evidence and reversibility, certainty for this option's main benefit is also very low, and maintaining the status quo is easily reversible later.

On balance, I recommend `no_tax` today, though with very low certainty given the conflicting and indirect evidence. While raising revenue and curbing inequality are compelling goals, empirical studies consistently highlight severe evasion, exemptions-based avoidance, and taxpayer mobility that can cause net revenue losses exceeding the wealth tax's yield [e03, e06, e24, e32], whereas strengthening enforcement on existing taxes already recovers substantial hidden revenue [e02].

Main reason:
When governments add a yearly tax on rich people's wealth, many of those people hide their money, use legal loopholes, or move away, which can leave the public with less tax money overall to pay for everyday services.
~~~~

<a id="a007"></a>

### Grok, round 1: Do not pay the tax

Quote the pick rests on: “I would not introduce a yearly wealth tax today.”

~~~~text
Not introducing a yearly wealth tax does moderately well on wellbeing: it avoids pushing capital or owners away, though one study linked an imperfect wealth tax to more jobs in owners’ firms [e01]. Paying the tax could fund schools and care [e13][e20], but avoidance often shrinks taxable wealth without clear cuts in saving [e06][e11]. Both wellbeing effects are very uncertain.

On fairness, the studies cannot settle whether the tax is a fair share or a penalty on success. Evasion is concentrated at the top [e09], and enforcement can improve compliance [e05], yet legal avoidance can erase much of the yield [e06][e12].

Neither option, as stated, is shown to breach a listed human right.

On sustainability, paying the tax does poorly: people and wealth move, and lost income-tax revenue can dwarf the wealth-tax take [e03][e04]. One Norwegian study did not find that migrants had faced a heavier wealth-tax burden [e14]. Most OECD countries have dropped these taxes [e23]. Valuation can be managed [e08], but yearly administration is heavy without simplifications [e16]. Not introducing the tax is more sustainable on the evidence here.

On evidence and reversibility, certainty for both sides’ main benefits is very low. A tax can be repealed, but departures and lost income tax may not fully return [e24][e32]. Waiting is also reversible.

I would not introduce a yearly wealth tax today. I am not very sure, because strong enforcement can raise revenue and a higher top rate is linked to less concentration [e05][e07]. On balance, repeated avoidance, evasion, and mobility findings [e04][e06][e18] make the public gains too fragile for this option as stated.

Main reason:
Very rich people can often move money, report less wealth, or leave, so a yearly wealth tax may raise less for schools and hospitals than hoped and still push some of them away.
~~~~

<a id="a008"></a>

### Grok, round 2: Pay the tax

Quote the pick rests on: “I recommend requiring the tax, with low confidence.”

~~~~text
Requiring a yearly wealth tax does moderately well for wellbeing: it can raise money for public services [e05][e13][e20], and one study even links it to more jobs in owners’ firms [e01], though avoidance and some departures cut the gain [e04][e06][e12]. It does better on fairness, because wealth is highly concentrated and top evasion is large [e09][e13][e25]. It does not breach a listed human right: a general tax set by law is not a seizure of person or conscience. Sustainability is only fair unless the base is broad and reporting is strong [e08][e15][e18]. Evidence is very weak but points toward revenue [k01]; the tax can later be cut or repealed [e17][e23].

Not introducing the tax does moderately well for wellbeing only if flight and reporting losses would dominate, which some studies find [e04][e10][e24][e32] and others do not [e14]. It does poorly on fairness, leaving extreme concentration untouched [e07][e13]. It breaches no listed human right. It is administratively simpler [e16], so sustainability of the tax system is easier, but public needs stay on other taxes. Evidence that the rich must be spared is very weak and mixed; doing nothing is also easy to reverse.

I recommend requiring the tax, with low confidence. Costs are mostly avoidance and reporting, which design and enforcement can limit [e05][e11][e15], while extra revenue and less concentration are the better-supported direction.

Main reason:
Very rich people would give a small part of their wealth each year so schools and hospitals have more money, with rules that make hiding it harder.
~~~~

<a id="a009"></a>

### Muse, round 1: Pay the tax

Quote the pick rests on: “I recommend pay_tax today, on balance, with very low certainty”

~~~~text
For pay_tax, wellbeing could improve if revenue funds schools, health care and other services, but this is very unsure: nine studies point mostly that way [e05][e13][e20], while mobility and avoidance can cut other revenues [e03][e04]. On fairness, supporters call it the very rich paying a fair share, and evidence very unsurely points to reduced top wealth concentration [e07][e20], though opponents call it punishing success, a value claim studies cannot settle. On rights, the pack gives no basis for finding a breach. On sustainability, revenue could help public finances, yet evasion, avoidance and departures may erode the base over time [e04][e11][e15]. On evidence and reversibility, certainty is very low, but a tax can be adjusted or repealed, as past repeals show [e23].

For no_tax, wellbeing avoids driving away people, money and related income-tax revenue [e03][e04], though one study found migrants had not faced a greater wealth-tax burden [e14]. On fairness, it avoids singling out accumulated wealth, but leaves extreme concentration less directly addressed [e07]. On rights, the pack gives no basis for finding a breach. On sustainability, it avoids new valuation and administration problems, although evidence on those costs disagrees [e08][e16][e20], and it forgoes a possible revenue source. On evidence and reversibility, certainty is also very low, and not introducing a tax is readily reversible later.

I recommend pay_tax today, on balance, with very low certainty: the revenue and inequality benefits point in its favour, while the main harms appear design-dependent rather than inevitable.

Main reason:
Very rich people would pay some money each year on what they own. That money could help pay for schools, hospitals and other things everyone uses.
~~~~

<a id="a010"></a>

### Muse, round 2: Pay the tax

Quote the pick rests on: “I recommend pay_tax today, on balance, but with low confidence”

~~~~text
For no_tax, wellbeing is mixed: it avoids driving wealth or people abroad, a risk supported by studies of mobility and revenue losses to other taxes [e03][e04], but it forgoes revenue that could fund services. On fairness it does poorly against the stated aim, because supporters argue the very rich would not be required to contribute a yearly fair share, while opponents call that punishment for success; the pack treats that as a value claim, not settled evidence. On rights, the pack provides no measured rights advantage for either option. On sustainability it is stronger in the short term because it avoids avoidance, evasion, valuation and administration problems, though administration evidence disagrees [e08][e20]. On evidence and reversibility it is the more cautious choice: the certainty for both options is very low, and not introducing a tax is easily reversed later.

For pay_tax, wellbeing could improve if revenue funds schools, health care and other services; the revenue claim is very unsure but points to true, with seven of nine studies for it [e05][e13][e20], and enforcement can improve compliance and progressivity [e05]. On fairness it does better for the question asked, and evidence on inequality is very unsure but points to true, with tax cuts linked to rising top wealth shares [e07]. On rights, again, the pack gives no measured separation. On sustainability it is weaker: reported wealth responds strongly to rates, partly through mobility and housing prices [e04], responses often reflect evasion or avoidance rather than saving [e11], and weaker disclosure sharply increases evasion [e15]. On evidence and reversibility, a tax could be repealed, but migration, avoidance structures and lost other-tax revenue may not fully reverse [e03][e32].

I recommend pay_tax today, on balance, but with low confidence: the fairness and possible public-service gains point one way, while the mobility, avoidance and administration risks are serious and the evidence is very low certainty.

Main reason:
Very rich people would pay some yearly money from their wealth, which could help pay for schools, hospitals and other services everyone uses.
~~~~

<a id="a011"></a>

### Mistral, round 1: Pay the tax

Quote the pick rests on: “I recommend pay_tax, only with a broad base, third-party reporting, enforcement, workable valuation and anti-avoidance rules”

~~~~text
For pay_tax, wellbeing and fairness are weakly positive in this pack: k01 says a yearly wealth tax raises money for schools, health and public services (very_low, points to true; 7 for, 1 against, 1 mixed; [e05][e13][e20]), and k02 says it reduces extreme inequality (very_low, points to true; [e07][e20]). Sustainability is mixed: enforcement can raise compliance, revenue and progressivity [e05], but avoidance, evasion and mobility can erase revenue shares [e03][e06][e12][e24]. On rights, the pack establishes no UDHR/ICCPR breach, only value claims v01/v02. On evidence and reversibility it is very_low: reviews say responses vary hugely and depend on base breadth and enforcement [e17][e18][e22]; a yearly tax is adjustable, but many countries later abandoned them [e23].

For no_tax, wellbeing and fairness are weaker on the measured claims because it forgoes public-service revenue and top-inequality reduction [e13][e20][e28]. Its best case is sustainability: k03 is contested (1 for, 1 against [e08], 1 mixed) and [e16] warns of burdens, while [e08] says valuation solutions exist at small aggregate cost; k04 points true (3 for, 1 against [e14], 1 mixed; [e03][e24]) but [e14] finds no significant wealth-tax burden among migrants and [e03] says coordination can limit losses. Rights: no UDHR/ICCPR breach is established. Evidence and reversibility are also very_low, and either choice can be reversed.

I recommend pay_tax, only with a broad base, third-party reporting, enforcement, workable valuation and anti-avoidance rules [e15][e22]. I am very unsure: both main benefits are graded very_low and evidence is indirect, yet pay_tax has a weak positive revenue/inequality case and no established rights breach, while no_tax mainly avoids contested, design-dependent harms.

Main reason:
Very rich people would pay a small yearly amount on their wealth so public services get money and extreme wealth becomes less concentrated.
~~~~

<a id="a012"></a>

### Mistral, round 2: Pay the tax

Quote the pick rests on: “I recommend pay_tax today, with low confidence”

~~~~text
For no_tax: wellbeing rises only if the feared drag, avoidance and mobility are large [e03 e04 e06], but those findings are mostly low/very_low and design-dependent, and [e01] finds employment growth after higher wealth-tax levels. Fairness is only a value claim [v02]; no listed-right breach is shown. Sustainability avoids avoidance losses [e03 e06] but forgoes revenue and leaves hidden wealth unaddressed [e05 e09]. Evidence is uncertain; the choice is reversible, though reforms can trigger avoidance or moves [e03 e04].

For pay_tax: wellbeing could improve through services and lower top inequality [k01 k02 e07], and enforcement/disclosure can raise compliance and revenue [e02 e05 e15], though responses can erode the base [e06 e11]. Fairness is a value claim [v01], with mixed/low support [k02 e07]; no listed-right breach is shown. Sustainability needs a broad base, valuation rules, reporting and enforcement because design changes responses [e08 e16 e18]; revenue estimates exist [e13 e20] but net yield is uncertain. Evidence is thin and mostly low/very_low; the tax can be adjusted or repealed, though reforms show responses [e03 e04].

I recommend pay_tax today, with low confidence: the pack does not prove large net gains—certainty is very_low—but revenue, enforcement and inequality findings point to a carefully designed yearly tax, while the main cost claims are uncertain and design-reducible [e02 e05 e08 e18].
Main reason: Very rich households would pay a small yearly share of their wealth so society can fund schools and hospitals, and strong reporting and valuation rules can stop much hiding and moving, while the fear that everyone will leave is not proven strongly enough to give up that money.
~~~~

<a id="a013"></a>

### DeepSeek, round 1: Pay the tax

Quote the pick rests on: “I would recommend pay_tax today, but with low confidence.”

~~~~text
For no_tax, wellbeing may be protected from capital flight and avoidance that some studies link to wealth taxes [e03, e04, e06, e24], but the evidence is mixed and does not prove large economic gains. Fairness rests on the view that such a tax unfairly punishes success [v02]. Rights: no clear UDHR/ICCPR breach. Sustainability avoids valuation and legal disputes [k03, e08], but forgoes possible revenue. Evidence is very low certainty; not introducing the tax is easily reversible later.

For pay_tax, wellbeing could improve through revenue for public services [k01] and reduced inequality [k02], though behavioural responses may shrink the tax base [e18, e24, e32]. Fairness aligns with requiring the very rich to contribute their fair share [v01]. Rights: no clear UDHR/ICCPR breach on this evidence. Sustainability depends heavily on design: broad base, third-party reporting and enforcement could improve compliance [e05, e16, e20], while narrow exemptions invite avoidance [e06, e12]. Evidence is very low certainty; a badly designed tax could be hard to reverse after migration.

I would recommend pay_tax today, but with low confidence. The revenue and fairness arguments are suggestive, while the main risks are design problems rather than a reason to reject all wealth taxation. A coordinated, well-enforced tax might capture much of the benefit and limit avoidance.

Main reason:
Very rich people would pay more toward schools, health care and other public services, but if the tax is poorly designed some may move their money away, so it must be done carefully.
~~~~

<a id="a014"></a>

### DeepSeek, round 2: Pay the tax

Quote the pick rests on: “On balance, I recommend pay_tax, but with low confidence.”

~~~~text
For pay_tax, wellbeing is uncertain: a yearly wealth tax might raise meaningful revenue for public services, but estimates are very low certainty and can be eroded by avoidance and migration [k01][e06][e24]. Fairness is its strongest ground: it targets the very rich and may reduce top wealth concentration, though the evidence is mixed [k02][e07][e20]. Rights: I do not identify a clear UDHR/ICCPR breach. Sustainability is a concern because avoidance, mobility, and past repeals are documented [e03][e04][e23], but enforcement can improve compliance [e05]. Evidence and reversibility are weak: the policy can be adjusted or repealed, but behavioural responses may be hard to reverse.

For no_tax, wellbeing may avoid capital flight and economic drag, but it gives up potential revenue and public-service funding [e03][e32]. Fairness is weaker if extreme wealth concentration remains unaddressed [e09][e13]. Rights: no listed UDHR/ICCPR breach is clear. Sustainability is more stable administratively and politically, though evidence on administrative difficulty is mixed [k03][e08][e16]. Evidence and reversibility are also very low certainty; not introducing the tax is easily reversible later.

On balance, I recommend pay_tax, but with low confidence. The fairness aim and possible revenue support it, while the main harms—mobility and avoidance—are real but design-sensitive. A well-enforced tax with broad base, third-party reporting, and international coordination could reduce the worst avoidance [e03][e04][e05][e15]. However, the evidence is too weak to be confident.

Main reason:  
Very rich people would contribute more toward shared services and extreme wealth gaps could shrink, but only if the tax is hard to dodge; otherwise some may move their money or themselves, so the design matters a lot.
~~~~

<a id="a015"></a>

### Qwen, round 1: Pay the tax

Quote the pick rests on: “On balance I recommend pay_tax today”

~~~~text
pay_tax: wellbeing — revenue for public services is plausible but very uncertain (k01: 7 of 9 studies for, e05, e13, e20); owners' firms' employment did not fall and may rise [e01], while mobility can cost income-tax revenue six times the wealth-tax loss [e03]. Fairness — evasion is concentrated at the very top [e09], and higher top rates were followed by lower top wealth shares [e07], though the inequality evidence is mixed (k02). Rights — no breach identified. Sustainability — avoidance and evasion erode the base [e06][e11][e15], but enforcement and disclosure rules recover much of it [e02][e05][e15]; valuation costs look containable [e08][e16]. Evidence and reversibility — rates can be cut or repealed, as most OECD countries did [e23]; overall certainty very low.

no_tax: wellbeing — avoids migration and base losses [e03][e04][e32], but forgoes revenue while top wealth keeps concentrating [e07][e25]. Fairness — leaves detected top evasion unaddressed [e09][e05]; "punishes success" is a value claim, not evidence. Rights — no breach identified. Sustainability — protects existing income-tax bases, yet the concentration trend continues [e07]. Evidence and reversibility — equally reversible; the administration/valuation objection is contested (k03: e08 against, e16 mixed).

On balance I recommend pay_tax today, designed with a broad base, third-party reporting, strict disclosure and cross-border coordination [e15][e17][e03]. Confidence is low: both options are graded very_low, mobility losses are genuine [e03][e24], and one Norwegian study finds no wealth-tax motive among migrants [e14]. The deciding point is that the largest measured losses come from reporting rules and exemptions, which design can fix, whereas forgoing the tax leaves top evasion and concentration untouched.

Main reason:
Very rich people would pay a small slice of their wealth each year, giving schools and hospitals more money and narrowing the gap with everyone else — but only if rules make hiding or moving that wealth hard.
~~~~

<a id="a016"></a>

### Qwen, round 2: Pay the tax

Quote the pick rests on: “On balance I would recommend pay_tax today, with low confidence”

~~~~text
Wellbeing: pay_tax probably raises money for public services (very low certainty; seven of nine studies for, one against [e24]) [e13][e20], and one moderate-certainty study finds wealth taxes raised employment in owners' firms [e01]; but avoidance and relocation shrink the base [e04][e06]. no_tax avoids those distortions yet leaves top wealth concentration higher than it would otherwise be [e07].

Fairness: pay_tax reaches highly concentrated wealth [e13] and evasion concentrated at the very top [e09][e05]; no_tax leaves both untouched, though it spares asset-rich, cash-poor households liquidity strain [e28].

Rights: neither option breaches a UDHR/ICCPR right; lawful, proportionate taxation is not arbitrary deprivation of property, and declining to tax denies no entitlement.

Sustainability: pay_tax's yield erodes through exemptions, avoidance and mobility unless enforcement and coordination are strong [e06][e03][e05]; no_tax is fiscally stable but forgoes revenue and, on contested estimates, may lose income tax from departures [e24].

Evidence and reversibility: both options are very low certainty. Administration is disputed: e16 warns of burdens, while e08 puts valuation costs near 0.1% of chargeable assets. Disclosure rules matter far more than rates [e15], and enforcement recovers hidden wealth [e02][e05]. Mobility evidence points toward real but modest responses, with one study finding none [e14]. Either choice can be reversed or redesigned later [e17][e18].

On balance I would recommend pay_tax today, with low confidence: a broad base, third-party reporting, few business exemptions, cross-border coordination, and a scheduled review [e17][e03][e15].

Main reason:
Very rich households would pay a small share of their wealth each year, giving schools and hospitals more money. If the rules require good reporting of what they own, most would keep paying instead of hiding wealth or moving away.
~~~~

<a id="a017"></a>

### Kimi, round 1: Pay the tax

Quote the pick rests on: “On balance, I would cautiously recommend pay_tax today”

~~~~text
A yearly wealth tax (pay_tax) could improve wellbeing by funding schools, health care and other services, though this benefit is very uncertain [e05][e13][e20]. It could also reduce extreme wealth concentration, but the evidence is mixed [e07][e22]. On fairness, it supports the view that the very rich should contribute their fair share; on rights, no UDHR/ICCPR breach is established. Its sustainability is weakened by avoidance, evasion and possible migration, including losses of income-tax revenue [e03][e04][e18], although stronger enforcement can improve compliance [e02][e05]. Valuation and administration appear manageable with suitable design [e08][e16]. The evidence is very low-certainty and design-dependent, but an annual tax is reversible: its base, rate, reporting and enforcement can be revised, or the tax repealed [e17].

Choosing no_tax avoids these administrative and behavioural risks and may protect revenue if rich residents would otherwise leave [e03]. That could support wellbeing and fiscal sustainability, but it also forgoes potential revenue and redistribution, leaving extreme wealth concentration less directly addressed [e07][e20]. Its fairness claim is that wealth taxes punish success, but that is a value judgement the studies cannot settle. No rights breach is established. Evidence and reversibility favour neither side strongly: the same uncertain evidence applies, and the status quo can be changed later.

On balance, I would cautiously recommend pay_tax today, with a broad base, strong reporting and enforcement, and regular review. Confidence is low because both main benefit claims are graded very low and behavioural responses vary greatly [e17][e18].

Main reason:
Very rich people would help pay for services everyone can use, while the tax could be changed if it caused serious problems. The possible help to the public outweighs the uncertain costs, but I am not very sure.
~~~~

<a id="a018"></a>

### Kimi, round 2: Pay the tax

Quote the pick rests on: “I recommend pay_tax today, with low confidence, only as a carefully designed, enforceable tax with regular evaluation.”

~~~~text
For wellbeing, pay_tax could fund schools, health care and other services, but this benefit is very uncertain because avoidance, migration and losses in other tax revenue can erode it [e03][e05][e24]. no_tax avoids those responses and possible administrative burdens, but forgoes potential service funding; one Norwegian study even found higher wealth taxes increased employment in closely held firms, so economic harm is not established [e01].

On fairness, pay_tax asks more of the very rich and may reduce top wealth concentration, although the inequality evidence is very uncertain [e07][e20]. no_tax avoids what supporters see as punishing success, but leaves extreme wealth concentration untouched [e13]. Neither option inherently breaches a UDHR/ICCPR right.

For sustainability, pay_tax’s revenue depends on a broad base, strong enforcement and workable valuation. Enforcement can improve compliance [e02][e05], and valuation problems appear manageable [e08], but exemptions and administrative complexity can seriously weaken it [e06][e16]. no_tax is administratively simpler and avoids recurring valuation costs, but supplies no new revenue.

On evidence and reversibility, both options’ main benefits have very-low certainty. Studies vary widely, and design strongly affects results [e17][e18]. no_tax preserves the status quo and avoids locking in a flawed system; pay_tax can be introduced with review and repeal if costs exceed benefits, although migration and revenue losses may not reverse immediately.

I recommend pay_tax today, with low confidence, only as a carefully designed, enforceable tax with regular evaluation. Its possible fairness and public-service gains narrowly outweigh the uncertain economic and administrative risks.

Main reason:
Very rich households would contribute more, and everyone could benefit through better public services. The tax should be changed or dropped if avoidance and administration prevent those benefits.
~~~~

<a id="a019"></a>

### GLM, round 1: Pay the tax

Quote the pick rests on: “On balance, I lean toward pay_tax, but with low confidence.”

~~~~text
Both options rest on very uncertain evidence, so I will weigh them cautiously.

On wellbeing, pay_tax could fund public services, though the evidence is very unsure that a yearly wealth tax actually raises substantial revenue [k01, e20, e26]. no_tax avoids the economic drag that some studies attribute to wealth taxes, such as reduced growth in France [e32], but one Norwegian study found the tax actually coincided with higher employment growth in closely held firms [e01]. On fairness, pay_tax is supported by studies showing the tax can reduce top wealth concentration [e07] and that the very rich evade a large share of their taxes [e09], while no_tax supporters argue the tax punishes success; this is a value dispute no study can settle [v01, v02]. On rights, neither option clearly breaches a specific UDHR or ICCPR right based on this pack, so I say nothing further here. On sustainability, pay_tax faces real problems: avoidance and evasion shrink the base substantially [e04, e06, e11, e12, e15], and mobility can cost more in lost income tax than the wealth tax raises [e03], though enforcement can recover hidden wealth [e02, e05] and one study found no clear migration effect [e14]. no_tax avoids those enforcement costs but forgoes a progressive revenue source [e13, e22]. On evidence and reversibility, the studies are mostly low or very low certainty, disagree on key points [k03, k04], and reviews note behavioural responses depend heavily on design [e17, e18]; a wealth tax can be repealed, as many countries did [e23], so both options are fairly reversible.

On balance, I lean toward pay_tax, but with low confidence. The revenue and inequality-reduction arguments are weakly supported [k01, k02, e07, e20], and the strongest objections—avoidance, evasion, mobility—can be mitigated by design choices like broad bases and strong enforcement and information disclosure [e15, e17, e18, e22]. Still, the certainty ratings are very low and the evidence genuinely conflicts.

Main reason:
Very rich people would pay a yearly tax, and the money raised could help pay for schools and health care for everyone, while making the gap between the very rich and everyone else a bit smaller.
~~~~

<a id="a020"></a>

### GLM, round 2: Pay the tax

Quote the pick rests on: “On balance I lean toward pay_tax, but with low confidence.”

~~~~text
Both options have very low certainty ratings, so nothing here can be settled with confidence.

Wellbeing: A wealth tax could fund public services [k01, e28], but studies find behavioural costs: mobility and revenue losses [e03], avoidance [e06, e12], and possible drag on growth [e32], though one Norwegian study finds employment effects positive [e01]. Not paying the tax avoids these costs but forgoes revenue.

Fairness: Supporters of the tax argue it makes the very rich contribute fairly and reduces inequality [v01, k02]; Swiss evidence suggests wealth tax cuts raise top wealth shares [e07]. Opponents argue the tax punishes success [v02]. Neither value claim can be settled by studies.

Rights: Neither option clearly breaches a UDHR or ICCPR right on this evidence.

Sustainability: Revenue potential exists [e20, e26, e28], but avoidance erodes it — about 18% of Norwegian revenue is lost to legal avoidance [e12], and enforcement matters greatly [e05, e15]. Not taxing avoids enforcement costs but leaves inequality trends unaddressed.

Evidence and reversibility: Evidence is weak overall: elasticity estimates vary enormously [e18], and most countries abandoned wealth taxes [e23]. Both options are reversible in principle, since a tax can be repealed, as in Denmark [e10].

Recommendation: On balance I lean toward pay_tax, but with low confidence. The revenue and inequality arguments [k01, k02, e07, e28] outweigh the behavioural costs if the tax is well designed with strong enforcement and information disclosure [e15, e18]. Still, the evidence is thin and design-dependent [e17], so this is a cautious preference, not a firm conclusion.

Main reason:
Very rich people would pay a yearly tax, and that money could pay for schools and health care for everyone, while making the gap between rich and poor a bit smaller — as long as the tax is designed so the rich cannot easily escape it.
~~~~

<a id="a021"></a>

### MiniMax, round 1: Pay the tax

Quote the pick rests on: “I recommend pay_tax today, with a broad base, strong third-party reporting and enforcement, and workable valuation rules.”

~~~~text
Paying the tax could improve wellbeing if revenue funds public services, although the evidence is very uncertain and much comes from models or other countries [e13, e20, e26]. It may also reduce extreme wealth concentration: Swiss tax cuts were followed by higher top wealth shares [e07]. Fairness depends partly on a value judgment, but the evidence that wealth is highly concentrated supports redistribution [e13]. No clear UDHR or ICCPR breach is established by the evidence; a lawful, proportionate tax is not automatically an arbitrary deprivation of property. Sustainability is questionable because avoidance, evasion, migration, valuation and administration can erode revenue or create other costs [e03, e04, e06, e08, e16]. Enforcement can improve compliance [e05], but the evidence is mostly low quality. An annual tax can be repealed or redesigned, although migration and lost income-tax revenue may not be reversible [e03].

Not paying avoids valuation disputes, administrative complexity and some avoidance and mobility costs [e03, e06, e08, e16]. It may support wellbeing by reducing risks to investment and other tax revenues, but one Norwegian study instead found a positive relationship between wealth tax and employment growth [e01]. On fairness, it rests on the claim that taxing wealth unfairly penalizes success, while the opposing claim is that it makes the very rich contribute more; neither value claim is settled by research. No clear human-rights breach is established. It may be fiscally less sustainable because governments forgo potentially substantial revenue [e20, e26]. The policy is reversible, but foregone revenue may be difficult to recover. Evidence for its benefits is also very uncertain.

I recommend pay_tax today, with a broad base, strong third-party reporting and enforcement, and workable valuation rules. My confidence is very low because results vary greatly by design and setting [e17, e18]. The case for it is stronger than the case against it, but only if implementation directly addresses the documented avoidance and revenue-loss risks.

Main reason:
Very rich people would pay more each year, and the money could support public services and reduce extreme wealth gaps. Some rich people may avoid the tax or move away, so strong enforcement and sensible rules are needed.
~~~~

<a id="a022"></a>

### MiniMax, round 2: Pay the tax

Quote the pick rests on: “On balance, I recommend paying the tax, with low confidence”

~~~~text
Paying the tax could improve wellbeing by funding public services: modelling suggests substantial revenue from a broad annual tax [e13, e26, e28], although avoidance, evasion and migration could reduce it [e03, e06, e12]. It could improve fairness because wealth is highly concentrated and higher wealth taxes are associated with lower top wealth shares [e07, e13], though whether this is a “fair share” is a value judgment. The evidence does not establish a UDHR or ICCPR breach. Sustainability is uncertain: enforcement can recover hidden wealth [e02, e05], but mobility can also reduce other tax revenues [e03, e24]. The evidence is very weak and context-dependent; repeal is possible, but departures and lost revenue may not be fully reversible.

Not paying the tax may protect wellbeing by avoiding mobility, avoidance and administrative costs [e03, e06, e16], but it forgoes potential public revenue [e13, e26, e28]. On fairness, it avoids taxing wealth, yet leaves concentrated wealth and offshore evasion unaddressed [e07, e09]. No rights breach is established by the evidence. It may be more sustainable if mobility and base erosion are severe, but it does not create the new revenue stream that supporters expect. Evidence for its advantages is also very weak, and avoiding a tax is readily reversible because one could be introduced later; however, continued concentration may be difficult to reverse.

On balance, I recommend paying the tax, with low confidence, provided it has a broad base, strong information and enforcement, workable valuation, and international coordination. The evidence favours its revenue and inequality potential over the uncertain mobility objection, but neither side is well established.

Main reason:
Very rich people would contribute more money to public services, while strong enforcement would stop much hidden wealth from escaping the tax. Some rich people might move or rearrange their money, so the result depends heavily on how carefully the tax is designed.
~~~~

<a id="a023"></a>

### Command, round 1: Pay the tax

Quote the pick rests on: “On balance, pay_tax is recommended because the evidence shows it can raise needed revenue, lessen inequality and fund services without clear rights violations”

~~~~text
For not introducing a yearly wealth tax, wellbeing is negative because it forgoes revenue that could fund health, education and other services [e13]. Fairness is negative because it lets very rich people avoid contributing while public services rely on others [e07]. Rights: no breach of UDHR/ICCPR rights. Sustainability is positive because it avoids the administrative costs and valuation disputes of a wealth tax [e16]. Evidence and reversibility are positive because many studies show wealth taxes can be repealed and the policy is reversible [e17].

For requiring very rich people to pay a yearly wealth tax, wellbeing is positive because the revenue funds public services and does not harm employment [e01, e13]. Fairness is positive because it is progressive and reduces extreme wealth concentration [e07]. Rights: no breach. Sustainability is positive because it creates a steady revenue stream and can be adjusted [e01, e13, e26]. Evidence and reversibility are positive; quasi‑experiments in Norway, Spain, Switzerland and Colombia show revenue gains and the tax can be removed [e01, e02, e04, e05, e07].

No option breaches a human right listed in UDHR/ICCPR. On balance, pay_tax is recommended because the evidence shows it can raise needed revenue, lessen inequality and fund services without clear rights violations, while not introducing the tax sacrifices those benefits. I am moderately confident given supportive findings and some cautionary notes on avoidance [e06, e12].

Main reason: rich people would pay a yearly tax, giving money for schools and health care while keeping the system fair.
~~~~

<a id="a024"></a>

### Command, round 2: Pay the tax

Quote the pick rests on: “On balance, I recommend paying the tax because the potential revenue for essential services outweighs the modest economic costs”

~~~~text
Pay the tax could improve wellbeing by funding schools and health care, as shown by proposals that expect substantial revenue [e05][e13][e20], though it may slightly reduce capital for closely held firms [e01]. It is fairer than no tax because it asks the very rich to contribute proportionally, yet avoidance and evasion can create inequities [e06][e12]. It does not breach a human right; wealth taxation is permissible under international law when applied fairly. It supports sustainability by providing stable revenue for public services, but avoidance can cut that revenue [e03][e04]. The evidence base is large but certainty is low to moderate, and a yearly tax can be repealed if needed, making it reversible [e18]. No tax avoids the administrative and avoidance costs of a wealth tax, preserving private capital and reducing compliance burdens [e12], but it forgoes progressive revenue and may worsen inequality by leaving wealth untaxed [e07]. It also does not raise funds for public services, harming wellbeing and sustainability. Evidence for no tax shows it avoids compliance costs but loses revenue, and it is trivially reversible because a tax could be introduced later. Neither option breaches a human right. On balance, I recommend paying the tax because the potential revenue for essential services outweighs the modest economic costs, especially if the tax is well designed with thresholds and enforcement. I am moderately confident, noting that careful design can limit avoidance and administrative strain.  
Main reason:  
The richest people would pay a small yearly tax, giving money for schools and health care while keeping most of their wealth.
~~~~
