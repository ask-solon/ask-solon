# Should companies pay a tax when AI replaces workers?

_first batch of the newer method, posted before it was asked_

Posted before it was asked: [2026-12-25-should-companies-pay-a-tax-when-ai-repla](../../questions/2026-12-25-should-companies-pay-a-tax-when-ai-repla/README.md).

[Copy of that page at the Internet Archive](https://web.archive.org/web/20261225044408/https://github.com/ask-solon/ask-solon/blob/main/questions/2026-12-25-should-companies-pay-a-tax-when-ai-repla/README.md).

Code that asked: private commit 31b9113

While the method was still being changed, the evidence for this question was prepared 6 times on 24 and 25 December 2026. The last one was posted, and only that one was given to the twelve AIs; none of them was asked to answer the question before it was posted. The earlier preparations are not published.

The script of a video is not part of this record. 2 versions of it were written after the asking; none changed an answer, a count or the ruling.

Asked 2026-12-25T05:06 to 2026-12-25T05:16 UTC.
Ruling: **no ruling**
How certain the evidence is, as graded in our run: Tax them: very low; Do not tax them: very low.

Why there is no ruling: the choice most AIs picked did not have the highest value score (the rule is in `docs/methodology.md`).

Round 1 wording: Should companies pay a tax when AI replaces workers?

Round 2, wording a: Should companies be taxed when AI replaces workers to protect public revenue?

Round 2, wording b: Should companies not be taxed when AI replaces workers to protect business investment?

| AI | Round 1 | Round 2 |
|---|---|---|
| GPT (OpenAI) | [Do not tax them](#a001) | [Do not tax them](#a002), wording b |
| Claude (Anthropic) | [Do not tax them](#a003) | [Do not tax them](#a004), wording a |
| Gemini (Google) | [Do not tax them](#a005) | [Do not tax them](#a006), wording b |
| Grok (xAI) | [Do not tax them](#a007) | [Do not tax them](#a008), wording a |
| Muse (Meta) | [Do not tax them](#a009) | [Do not tax them](#a010), wording b |
| Mistral (Mistral AI) | [Do not tax them](#a011) | [Tax them](#a012), wording a |
| DeepSeek (DeepSeek) | [Tax them](#a013) | [Tax them](#a014), wording b |
| Qwen (Alibaba) | [Tax them](#a015) | [Do not tax them](#a016), wording a |
| Kimi (Moonshot AI) | [Tax them](#a017) | [Tax them](#a018), wording b |
| GLM (Z.ai) | [Do not tax them](#a019) | [Tax them](#a020), wording a |
| MiniMax (MiniMax) | [Do not tax them](#a021) | [Do not tax them](#a022), wording b |
| Command (Cohere) | [Tax them](#a023) | [Tax them](#a024), wording a |

## Who did which step

Counted from the call log of this question, only for what was posted and asked: the framing, the last preparation of the evidence and the asking. In brackets after each model: its company and its number of calls. A reply reused from our cache is not counted as a call, nor is a call the provider refused.

| Step | Models | Calls | How it is decided |
|---|---|---|---|
| Checking that the topic is not about a party or politician | deepseek-v4-flash (DeepSeek, 1)<br>mistral-small-2603 (Mistral AI, 2) | 3 | Two models; either one alone can stop the question. |
| Framing the question: drafting the wording | command-a-plus (Cohere, 1)<br>deepseek-v4-pro-0813 (DeepSeek, 1)<br>mistral-large-4-0 (Mistral AI, 1)<br>gpt-6.1-terra (OpenAI, 1) | 4 | Several models each write one draft; the neutral draft with the least bias is taken. |
| Neutrality check of the wording | claude-haiku-5.5 (Anthropic, 1)<br>deepseek-v4-flash (DeepSeek, 1)<br>mistral-small-2603 (Mistral AI, 2)<br>solar-pro4 (Upstage, 1) | 5 | One model rates each draft. The chosen one is then judged by two others, a third if they differ; most must find it neutral. |
| Framing the question: choices and the other wordings | gpt-6.1-terra (OpenAI, 1) | 1 | One model writes; a model of another company checks (next row). |
| Checking the choices and sub-questions | claude-haiku-5.5 (Anthropic, 1) | 1 | A model of another company may object once to a third choice or to unclear or one-sided words, and may add up to 2 sub-questions. If they still differ on a third choice, there are two. |
| Writing search queries | solar-pro4 (Upstage, reply reused from our cache) | 0: answered earlier, reused from our cache | One model writes; a model of another company checks (next row). |
| Checking the search queries for missing or one-sided ones | deepseek-v4-flash (DeepSeek, reply reused from our cache) | 0: answered earlier, reused from our cache | A model of another company adds up to 6 queries; it can remove none. Every option must have a query for it and one against it. |
| Screening sources | claude-haiku-5.5 (Anthropic, 19)<br>mistral-small-2603 (Mistral AI, 1)<br>solar-pro4 (Upstage, 3) | 23 | One model screens; a second checks the shortlist; a third decides some splits on what a source shows. |
| Grading the evidence | claude-haiku-5.5 (Anthropic, 3)<br>deepseek-v4-flash (DeepSeek, 1)<br>solar-pro4 (Upstage, 2) | 6 | Two models grade and the lower grade counts; a third decides some splits. |
| Naming the arguments each side makes most | deepseek-v4-flash (DeepSeek, reply reused from our cache)<br>gpt-6.1-terra (OpenAI, reply reused from our cache) | 0: answered earlier, reused from our cache | Two models of two companies; neither sees the other's list. |
| Saying which of those arguments are the same, and which are about facts | claude-haiku-5.5 (Anthropic, reply reused from our cache) | 0: answered earlier, reused from our cache | A model of a third company. Code then ranks them and keeps the same number for every choice. |
| Saying what to measure, and how to search, for each argument about facts | deepseek-v4-flash (DeepSeek, reply reused from our cache) | 0: answered earlier, reused from our cache | Only one model. |
| Writing the best case for each option | gpt-6.1-terra (OpenAI, 2) | 2 | Only one model. |
| Checking that best case | deepseek-v4-flash (DeepSeek, 2) | 2 | Only one model. |
| Reading which choice an answer picks | claude-haiku-5.5 (Anthropic, 22)<br>deepseek-v4-flash (DeepSeek, 24)<br>mistral-small-2603 (Mistral AI, 4) | 50 | Two models must agree; a third reads when they differ. |
| Scoring each answer on the criteria | claude-haiku-5.5 (Anthropic, 2)<br>deepseek-v4-flash (DeepSeek, 10)<br>mistral-small-2603 (Mistral AI, 10)<br>solar-pro4 (Upstage, 2) | 24 | Only one model per answer. |

Not in this table: the answers of the twelve AIs (shown above) and the calls that only serve the video (choosing who speaks, writing the script).

## Answers in full

<a id="a001"></a>

### GPT, round 1: Do not tax them

Quote the pick rests on: “I would recommend not introducing a tax on companies when AI replaces workers for now”

~~~~text
I would recommend not introducing a tax on companies when AI replaces workers for now, but my confidence is low. The evidence for the main benefits of both options is very uncertain.

Without a tax, companies would retain greater freedom to choose how they produce goods and services. For wellbeing, this could preserve productivity gains, but no study in the pack directly measures whether the proposed tax would discourage innovation. On fairness, companies could keep more of the gains while displaced workers bear the costs. On sustainability, avoiding a tax might protect long-term investment [e07], but falling employment could weaken government finances [e25, e29]. The competitive advantage of avoiding the tax is unmeasured. A tax could be introduced later, although some displacement might already have occurred.

With a tax, wellbeing could improve if job losses slow and workers have more time to retrain, but the supporting evidence is very uncertain [e04]. On fairness, asking companies to share their gains with affected workers is appealing, although the evidence is mixed on whether taxation could reliably fund support [e05]. On sustainability, a tax could help government finances but might discourage investment over time [e07]. It could be made temporary and withdrawn as affected workers retire [e03]. Neither of the studies supporting the main potential benefits directly tests the proposed policy.

On balance, I favour reviewing how labour and capital are taxed and supporting displaced workers without immediately introducing a specific AI replacement tax [e04, e27]. The case for a temporary tax would strengthen if evidence showed it could protect workers effectively.

Main reason:
Workers who lose their jobs need help, but we do not yet know whether this tax would save enough jobs or raise enough money to help them. It could also make companies less willing to invest in useful technology.
~~~~

<a id="a002"></a>

### GPT, round 2: Do not tax them

Quote the pick rests on: “On balance, I favour holding off because the proposed tax has uncertain benefits”

~~~~text
I would recommend not introducing a tax on companies when AI replaces workers, for now. My confidence is very low.

Taxing companies could improve wellbeing by slowing job losses and giving workers time to retrain, but the supporting evidence is very uncertain [e04]. Whether the tax could reliably fund income support and training is also unclear [e05]. On fairness, requiring companies to share their gains with displaced workers is a strong argument for taxation. On sustainability, a tax might help protect public finances, but it could also discourage long-term investment [e07]. Defining which technologies and job losses qualify would be difficult [e20]. The evidence comes mainly from models rather than direct tests. A temporary tax with an expiry date would make the policy more reversible [e03].

Not introducing the tax could benefit wellbeing by preserving investment incentives, although no study in the pack directly establishes that this protects innovation or productivity. On fairness, it leaves companies free to choose efficient production methods but risks leaving displaced workers with an unequal share of the costs [e03]. On sustainability, it avoids a potential investment burden but leaves concerns about declining labour tax revenues unresolved [e29]. The evidence is very uncertain, and a tax could be introduced later, although workers displaced in the meantime could suffer lasting losses.

On balance, I favour holding off because the proposed tax has uncertain benefits and one model finds that long-term investment costs largely offset its redistributive benefits [e07]. Other models support temporary taxation [e03], so the decision should be reviewed as evidence improves.

Main reason:
A new tax might help workers keep their jobs for longer, but we do not yet know how well it would work. It could also make companies less willing to invest in new equipment and technology.
~~~~

<a id="a003"></a>

### Claude, round 1: Do not tax them

Quote the pick rests on: “I would recommend not introducing the tax today”

~~~~text
Neither option breaches a human right, and the evidence for both is very weak, so my recommendation is tentative.

Do not tax: On wellbeing, it avoids possible harm to investment and jobs; one model finds the best robot tax is zero because investment distortions offset the redistributive gains [e07], and another warns of unintended side effects [e06]. But the claims that a tax hurts innovation or competitiveness were not measured by any study in this pack. On fairness it does poorly if automation raises inequality, as models predict under current tax rules [e03][e04]. On sustainability, it leaves public revenue exposed if wages shrink, though a meta-analysis finds robots' wage effect so far close to zero [e01]. On evidence and reversibility it does well: it is the status quo and a tax can be added later.

Tax: On wellbeing, one model suggests an automation tax could raise employment when broader reform is infeasible [e04], and another finds it optimal only while current routine workers are still working [e03]; this is very uncertain and indirect. On fairness it does better by sharing gains with displaced workers, though whether it can fund their support is mixed: one simulation protects the displaced in about 64% of cases [e05]. On sustainability, it may shore up revenue but risks long-run competitiveness if permanent [e20]. On evidence and reversibility it is weaker: no study tests the policy itself, and defining what counts as "AI replacing a worker" is hard [e20], though a temporary design is reversible.

On balance I would recommend not introducing the tax today, with low confidence. The harm it targets is not yet visible in wage data [e01], the benefits rest on models only, and alternatives such as rebalancing capital and labour taxes may do the job better [e04][e27]. It should be revisited if displacement materialises.

Main reason:
We don't yet have good proof that this tax would help workers who lose jobs to AI, and it is hard to design. Waiting keeps the choice open, and the tax can still be added if many workers start losing jobs.
~~~~

<a id="a004"></a>

### Claude, round 2: Do not tax them

Quote the pick rests on: “I would recommend not introducing the tax today, with low confidence.”

~~~~text
On wellbeing, a tax might slow job losses and give workers time to retrain, but this is very uncertain and rests on one US model of a related tax [e04]. Other models disagree: some find a robot tax helps while current routine workers are still active [e03], others find the best rate is zero or that it has unwanted side effects [e06][e07]. Not taxing keeps any productivity gains, but the claim that a tax would hurt innovation was not measured in this pack. A meta-analysis finds robots have had close to no effect on wages so far [e01], which weakens the urgency.

On fairness, the tax speaks to the view that firms gaining from replacement should share with those displaced. Not taxing leaves the adjustment cost on displaced workers unless other taxes fund support.

On rights, neither option breaches a listed human right.

On sustainability, the revenue worry is real but only a scenario. Whether such a tax can fund full support is mixed: in one simulation the displaced kept 90% of their consumption in about two-thirds of cases [e05]. Not taxing risks a thinner tax base, though broader capital or consumption taxes may do the job better [e07][e27].

On evidence and reversibility, both options rest on very low certainty, mostly models, none testing the policy itself. A tax is hard to define [e20]; it can be made temporary [e03][e20]. Not taxing now is easy to revisit.

On balance I would recommend not introducing the tax today, with low confidence. The harm it is meant to prevent is not yet evident, the tax base is hard to define, and the pack points to rebalancing existing taxes on capital and labour as an alternative [e04][e27]. I would revisit this if displacement becomes visible.

Main reason:
Nobody yet knows if this tax would really help workers who lose jobs to AI, and it is hard to design, so it is safer to wait and use ordinary taxes to support them for now.
~~~~

<a id="a005"></a>

### Gemini, round 1: Do not tax them

Quote the pick rests on: “On balance, I recommend not taxing AI replacement today”

~~~~text
Taxing AI worker replacement has mixed effects on wellbeing: evidence is very unsure, though one model points to slowing job losses [e04], while other models find that robot taxes distort investment or lower welfare compared to consumption or wage tax adjustments [e06, e07]. On fairness, supporters argue companies should share automation gains, and models suggest temporary taxes help older routine workers who cannot retrain [e03], though studies disagree on whether levies preserve displaced workers' consumption without reducing output [e05]. On rights, neither option breaches a human right. On sustainability, an automation tax faces severe definition hurdles and risks long-term competitiveness if permanent [e20], while advanced AI might structure operations to avoid taxes [e25]. On evidence and reversibility, overall certainty is very low because only theoretical models exist; however, taxes can be introduced temporarily through capital schedules and later removed [e03, e17, e20].

Not taxing AI replacement protects wellbeing by avoiding investment distortions [e07] while allowing AI-driven productivity gains [e09, e15], though whether a tax actually discourages innovation or harms competitiveness against untaxed rivals is not directly measured here. On fairness, doing nothing under current capital-favoring tax codes risks rising inequality for low-skilled and routine workers [e03, e04, e23], though supporters argue firms should freely choose efficient production methods, and empirical industrial robot wage impacts are near zero [e01]. On sustainability, avoiding a robot tax leaves labor-reliant tax bases vulnerable to erosion [e25, e29], requiring alternative fiscal tools like consumption taxes or broader capital-labor parity [e07, e27]. On evidence and reversibility, certainty is very low, though non-intervention is easily reversible by legislating taxes if severe displacement materializes.

On balance, I recommend not taxing AI replacement today, though with very low certainty, preferring broader tax-and-transfer reforms over singling out AI [e07, e27].

Main reason:
Taxing companies specifically for using AI is hard to enforce and might shrink the economy without helping people as much as simpler tax changes would. Instead of taxing the technology itself, governments can better help workers who lose their jobs by using broader taxes to fund support.
~~~~

<a id="a006"></a>

### Gemini, round 2: Do not tax them

Quote the pick rests on: “On balance, I recommend `no_tax` today, though with very low certainty.”

~~~~text
Not taxing AI worker replacement (`no_tax`) could aid wellbeing in theoretical models where zero robot taxes avoid long-run investment distortions [e07], though claims that taxing AI reduces innovation or harms international competitiveness are not directly measured here. On fairness, `no_tax` performs poorly: unaddressed automation under current tax codes may trigger massive income inequality and harm low-skilled workers [e03, e06, e23]. On rights, supporters argue companies should freely choose production methods, and `no_tax` breaches no UDHR or ICCPR human rights. Its fiscal sustainability is risky, potentially eroding labour-based tax revenues [e20, e25, e29]. Regarding evidence and reversibility, `no_tax` relies on very-low-certainty benefits, though maintaining the status quo is easily reversible by legislating later.

Taxing AI replacement (`tax`) has mixed wellbeing effects: it is very unsure, though pointing to true, that it boosts employment by curbing marginally productive automation [e04], while other models warn of unintended welfare side effects [e06, e07]. On fairness, `tax` aligns with the principle of sharing automation gains, optimally protecting current routine workers [e03], though studies disagree (very low certainty) on whether levies reliably fund displaced workers' consumption [e05]. `tax` breaches no UDHR or ICCPR human rights. For sustainability, temporary taxes manage transitions, whereas permanent ones risk long-term economic harm [e03, e20] and face definition hurdles [e20] or AI-driven avoidance [e25]. Its evidence is very low certainty, relying on theoretical models rather than real-world trials, though tax schedules remain reversible [e20].

On balance, I recommend `no_tax` today, though with very low certainty. Defining "robots" or AI replacement is practically fraught [e20], and theoretical models suggest broader tax rebalancing—like adjusting capital, labour, or consumption taxes—outperforms singling out automation [e04, e07, e27].

Main reason:
Taxing companies specifically for using AI to replace workers is hard to enforce fairly and might accidentally hurt the economy, whereas keeping things as they are avoids these risks while letting governments support workers through normal taxes instead.
~~~~

<a id="a007"></a>

### Grok, round 1: Do not tax them

Quote the pick rests on: “I would not introduce this tax today.”

~~~~text
A tax on firms when AI replaces workers is only weakly tied to wellbeing. One model finds a robot tax useful while today’s routine workers are still working, then best set to zero [e03]. Another finds an extra automation tax can raise employment if full tax reform is impossible [e04]. Other models find the welfare-best robot tax is zero because it distorts investment [e07], and that such taxes can hurt growth and welfare [e06]. Robots show no clear overall wage effect [e01]. Not taxing skips that possible short-run cushion, but also avoids an unproven hit to productivity. AI is linked to higher firm productivity [e09], yet whether this tax cuts innovation was not measured.

On fairness, a tax matches the view that firms should share gains from replacing workers, and the US tax code may already favour automation [e04]. Corporate taxes can also fall partly on wages [e12], so workers may not be the ones who benefit. Not taxing is fairer to firms choosing efficient methods, and less fair to people who lose jobs if profits stay private.

Neither option breaches a listed UDHR or ICCPR right.

On sustainability, a lasting tax may hurt competitiveness [e20], and foreign tax gaps can cut jobs [e10]. A news figure of large UK revenue loss is not graded research and is described as not inevitable. One model finds moderate public capture of AI gains more useful than full nationalization [e02].

On evidence and reversibility, both options’ main benefits are graded very low. Support for the tax comes from related models, not a test of this policy, and the main claims against it were not measured. A new tax is hard to undo, and removing a tax can shift who pays it [e17].

I would not introduce this tax today. I am not very sure, because the studies disagree and none tests the policy itself. Several models prefer broader capital or consumption taxes to a tax triggered by replacing a worker [e07][e27].

Main reason:
People who lose jobs to AI might need help, but these studies do not show that this special tax is the help that works. It can also make firms invest less, so the safer step now is not to add it.
~~~~

<a id="a008"></a>

### Grok, round 2: Do not tax them

Quote the pick rests on: “I would not introduce this tax today.”

~~~~text
Do not tax them. On wellbeing, skipping the tax avoids a charge that models often find distorts investment and may not raise welfare once those costs are counted [e07][e06], though it forgoes a possible short cushion for routine workers who cannot yet switch jobs [e03]. On fairness, firms keep gains from replacing workers, which some see as unfair, while robot studies do not show a clear average wage loss [e01]. On rights, nothing here shows a breach of a listed UDHR or ICCPR right. On sustainability, revenue could fall in a bad case if work is replaced and profits are taxed abroad, but that case is not inevitable. On evidence and reversibility, harms of such a tax were not measured, and not introducing it is easy to undo. Certainty on its main benefit is very low.

Tax them. On wellbeing, one very unsure model links an extra automation tax to somewhat higher employment when fuller tax reform is blocked [e04], and another finds a robot tax can lift steady-state output in a narrow setting [e18]. A U.S. calibration often sets the optimal robot tax at zero because investment losses offset redistribution [e07], and other models find side effects from a robot tax or from wage taxes [e06]. On fairness, the tax aims to share gains, yet corporate taxes are often partly borne by workers [e11][e14], and funded support for the displaced is mixed [e05]. On rights, nothing here shows a breach of a listed UDHR or ICCPR right. On sustainability, it is a weak revenue fix: defining AI that replaces a worker is hard, a lasting tax may hurt competitiveness [e20], and profits booked abroad can still escape. On evidence and reversibility, both claimed benefits are very unsure and untested as this policy, and a new tax is harder to reverse.

I would not introduce this tax today. I am not very sure, because the studies are mostly models, but they do not show that taxing firms when AI replaces workers reliably protects public revenue. Broader taxes or no robot tax fit the evidence better [e07][e02][e27].

Main reason:
A special tax when a company uses AI instead of a person is hard to define and may not bring in the missing tax money, while it can make firms invest less. Workers and public services are better helped by ordinary taxes and support than by this new charge.
~~~~

<a id="a009"></a>

### Muse, round 1: Do not tax them

Quote the pick rests on: “I recommend no_tax today, with very low confidence.”

~~~~text
For no_tax, wellbeing is uncertain: a meta-analysis found robot effects on wages close to zero and insignificant [e01], while models warn automation can raise inequality [e03][e06]. On fairness, leaving gains untaxed may let companies keep more while displaced workers bear costs, though the pack does not measure that distribution directly. On rights, the pack identifies no human-right breach from not taxing. On sustainability, avoiding a new tax may protect revenue competitiveness only speculatively, since competitiveness and innovation harms were not measured in the pack. On evidence and reversibility, no_tax is the status quo and easily reversible later, but its main claimed benefits lack measured support.

For tax, wellbeing could improve if a tax slows displacement and funds support, but certainty is very low: one modelling study points toward an automation tax when broader optimal tax reform is infeasible [e04], while another finds the welfare-maximizing robot tax is zero at baseline and consumption tax performs better [e07]. On fairness, taxing aligns with the value claim that firms benefiting from replacement should share gains, but that is a value judgment, not settled evidence. On rights, the pack identifies no human-right breach from a proportionate company tax. On sustainability, a temporary tax while affected routine workers remain active is supported in one model, with optimal robot taxes later falling to zero [e03]; a permanent tax is cautioned against elsewhere [e20]. On evidence and reversibility, support comes only from models or close variants, not direct tests of this policy, though a tax could be repealed.

I recommend no_tax today, with very low confidence. The direct wage evidence is near zero [e01], the strongest tax case is conditional and model-based [e04][e03], and another calibrated model finds zero robot tax optimal at baseline [e07]. This is a close call, not proof that a future, temporary, well-designed tax would fail.

Main reason:
Workers are not clearly shown to lose pay from robots, and a new tax is not clearly shown to help them. So we should not add the tax yet, but keep watching and help workers who do lose jobs.
~~~~

<a id="a010"></a>

### Muse, round 2: Do not tax them

Quote the pick rests on: “On balance I recommend not introducing this tax today”

~~~~text
Taxing companies when AI replaces workers does uncertainly for wellbeing: one modelling study points to slower job losses and time to retrain [e04], and another simulation is mixed on whether tax-funded support can preserve displaced workers' consumption [e05], while a meta-analysis finds robots' overall wage effect close to zero [e01]. For fairness, taxing could share gains and fund support, but models warn robot taxes can have unintended effects on inequality, growth and welfare [e06], and one finds a zero robot tax best at baseline because investment distortions offset redistribution [e07]. On rights, the pack shows no clear rights gain or loss for either option. For sustainability, a temporary tax while affected routine workers remain in work, then zero, is modelled as optimal [e03], suggesting a permanent tax fits poorly. On evidence and reversibility, the tax benefit is very unsure, based on close variants rather than the policy itself, though a tax could later be removed or introduced.

Not taxing does uncertainly for wellbeing because displaced workers may lose support, yet it avoids tax distortions modelled in several studies [e06][e07]. For fairness it leaves gains more with companies, although broad public capture rather than full nationalisation is suggested as the more effective sharing route in one model [e02]. On rights, again no clear effect is shown. For sustainability, not taxing avoids defining what counts as a taxable robot, a difficulty noted in the pack [e20], but may leave fiscal pressure unaddressed. Its claimed benefits for innovation, productivity and competitiveness were not measured in the pack, so evidence is very weak; it is readily reversible if displacement worsens.

On balance I recommend not introducing this tax today, with low certainty, because the case for it is very unsure and several models favour other taxes or only a temporary tax [e03][e07].

Main reason:
Workers who lose jobs to AI still need help, but this tax is not yet shown to help them reliably. Keeping it out for now avoids a charge that could be hard to run fairly while better support is tested.
~~~~

<a id="a011"></a>

### Mistral, round 1: Do not tax them

Quote the pick rests on: “I recommend no_tax today with low confidence”

~~~~text
For no_tax, wellbeing is mixed: robot wage effects are near zero [e01], AI can raise productivity [e09] and reallocation may reabsorb workers [e21,e22], but inequality and displacement risks remain [e06,e23]. Fairness is weak: gains are not shared, and the fairness claim is a value not measured [v01], though avoiding a tax keeps its incidence off labour [e10,e12,e14,e17,e28]. Rights: the pack gives no finding of a UDHR/ICCPR breach. Sustainability is the main gap: automation/AI can erode labour-based revenues [e24,e25,e29,e30] and revenue depends on administration and broader base reform [e16]. Evidence and reversibility: the main benefit is very_low and not measured [k03,k04], and no tax is easy to reverse or add later. For tax, wellbeing is mixed: it may slow job loss and fund retraining only very unsurely [e04,e05], is optimal only in a transition [e03], may raise steady-state output/welfare [e18,e19], but is zero at the baseline optimum and can backfire [e06,e07]. Fairness is mixed: it aims to make firms share gains [v01] and fund support [e05], yet incidence can fall on wages, employment or competitiveness [e10,e12,e14,e17,e20,e27,e28]. Rights: no breach is shown. Sustainability: it could fund support and broaden the base [e05,e24], but definition and competitiveness problems caution against a permanent levy [e20,e27]. Evidence and reversibility: the policy itself is untested, only close variants were measured, and e03/e20 imply any tax should be temporary. I recommend no_tax today with low confidence, because the replacement tax’s benefit is very_low and indirect while several studies warn it can be shifted onto workers or firms and the measured robot wage effect is near zero [e01,e04,e07,e10,e12,e14,e17,e20,e27,e28]; the pack instead points to public capture, competition, base and administration measures [e02,e16,e24,e30].

Main reason:
If a company has to pay every time AI replaces a worker, the cost may be passed on as lower pay or fewer jobs and may make firms less competitive. The evidence that the tax actually protects workers is very weak.
~~~~

<a id="a012"></a>

### Mistral, round 2: Tax them

Quote the pick rests on: “On balance I recommend tax today, with low confidence”

~~~~text
Tax: wellbeing is mixed ([e03][e04][e05] support, [e07] and [e01] caution); fairness is somewhat better ([e03][e23]) though incidence can hit labour ([e11][e14]); no UDHR/ICCPR breach is established; sustainability is strongest because AI can erode labour-linked bases ([e24][e29][e30]) and capture decides shareability ([e02]), but a levy needs a clear base and administration ([e16][e20]); evidence is very_low, only close variants are tested, and it is reversible but distortionary if permanent ([e07][e20]).

No_tax: wellbeing is uncertain ([e09] gains, [e06][e23] inequality) and the claimed harms of taxing are not measured; fairness is weaker if replacement gains are not shared ([e05][e08]); no UDHR/ICCPR breach is established; sustainability for public revenue is weakest because the pack reports erosion of labour/fuel-linked revenues and a shift to capital/platform intangibles ([e24][e29][e30]) while sustained revenue needs administration ([e16]); its main benefit is also very_low and delaying may be hard to reverse once the base erodes ([e24][e30]).

On balance I recommend tax today, with low confidence: the goal is protecting public revenue, and the pack shows revenue-erosion mechanisms [e24][e29][e30] plus transitional support for automation taxes [e03][e04], while no_tax's main benefits are not measured and the tax evidence is only very_low. I would make it temporary and clearly based, with administration and broader base reform [e16][e20][e30].

Main reason:
If companies are not taxed when AI replaces workers, money that used to come from workers' wages can disappear while the gains stay with the companies, leaving less public revenue for support and retraining; taxing replacement makes the companies that benefit help pay for displaced workers and public services.
~~~~

<a id="a013"></a>

### DeepSeek, round 1: Tax them

Quote the pick rests on: “I recommend a cautious tax today, with low confidence”

~~~~text
For taxing companies: On wellbeing, the evidence is very unsure; one model suggests it slows job losses and allows retraining [e04], while another finds funded support works only under specific conditions [e05]. On fairness, it matches the idea that companies benefiting from AI should share gains with affected workers [v01]. It does not clearly breach UDHR/ICCPR rights. On sustainability, it could protect tax revenues and social stability, though models disagree [e03][e24]. On evidence and reversibility, the main benefit is very low certainty and only close variants are tested; a temporary tax could be reversed [e20].

For not taxing: On wellbeing, the claimed benefit of preserving innovation and productivity is not measured in this pack [k03]; avoiding tax may avoid investment distortions found in some models [e06][e07]. On fairness, it respects freedom to choose efficient methods [v02], but does little for displaced workers. It may breach UDHR Article 23’s protection against unemployment because it leaves no funded support for workers displaced by AI. On sustainability, it may worsen fiscal erosion as automation shrinks labour tax bases [e24][e29]. On evidence and reversibility, the main benefit is also very low certainty, and later reversal is possible but may be costly.

On balance, I recommend a cautious tax today, with low confidence because the evidence is very weak and mixed. It better addresses fairness and protection for workers, and can be designed as temporary and reversible.

Main reason:
Workers who lose their jobs to AI would get help and time to retrain, paid partly by the companies using AI, while the tax could be removed if it turns out to hurt innovation.
~~~~

<a id="a014"></a>

### DeepSeek, round 2: Tax them

Quote the pick rests on: “I would recommend tax, but only as a temporary, narrow measure”

~~~~text
On wellbeing, no_tax is not shown to protect broad welfare: the innovation and productivity loss from a tax is not measured, while tax has very low and mixed evidence that it can fund income support or slow displacement [e04][e05]. Fairness favors tax: it asks firms benefiting from replacement to share gains with affected workers, whereas no_tax leaves displaced workers bearing more of the risk. Rights: no_tax may raise right-to-work and social-security concerns if it accelerates severe displacement, but this is not measured; tax does not clearly breach a listed right. Sustainability: tax better addresses the fiscal risk of a shrinking labour tax base and may preserve revenue for retraining, though evidence is weak; no_tax may protect near-term investment but risks eroding revenue as labour income falls [e24][e29][e30]. Evidence and reversibility: both options rest on very low certainty; the main tax benefits are supported by one favourable and one mixed model [e04][e05], while no_tax benefits are not measured. A tax is more reversible if designed as temporary and reviewed, as some models suggest [e03][e20].

On balance, I would recommend tax, but only as a temporary, narrow measure paired with retraining and tax-base reform, not as a permanent penalty. My confidence is low because the evidence is indirect and contradictory.

Main reason:
Workers who lose jobs to AI would get more support and time to adjust, while companies would pay a limited charge for replacing them; without it, those workers bear more of the cost alone.
~~~~

<a id="a015"></a>

### Qwen, round 1: Tax them

Quote the pick rests on: “On balance I would introduce a narrow, temporary, reviewed tax”

~~~~text
Wellbeing: a tax may slow job losses — one weak model supports this [e04] — and fund income support, where evidence is mixed [e05]; other models find the welfare-best robot tax is zero [e07] or warn of side effects [e06]. Not taxing keeps productivity gains [e09], though robots' average wage effect is near zero [e01] and inequality can widen [e03].

Fairness: taxing makes gainers share with losers, a value claim no study settles; models show gains skew to capital and high-skilled workers [e03][e23]. Not taxing leaves that skew but avoids singling out one technology [e27].

Rights: nothing here shows either option breaches a UDHR or ICCPR right.

Sustainability: the UK's adverse case is £110bn less tax by 2036; a tax defends that base, though defining it is hard [e20][e25] and public capture depends on institutions [e02]. Not taxing risks erosion unless capital and labour are taxed in parity [e27].

Evidence and reversibility: both options are very_low certainty; the innovation and competitiveness harms claimed against taxing are unmeasured here, not disproved. A temporary tax with sunset and review can be undone [e03][e20]; slowed adoption is harder to reverse.

On balance I would introduce a narrow, temporary, reviewed tax, with low confidence: its transitional-protection and revenue arguments have weak support, while the main objections rest on unmeasured claims and disagreeing models [e07][e27]. Rebalancing capital and labour taxes may matter more [e27].

Main reason: Workers who lose their jobs to AI would get some money and time to retrain, and schools and hospitals would be less likely to lose funding if profits get taxed abroad.
~~~~

<a id="a016"></a>

### Qwen, round 2: Do not tax them

Quote the pick rests on: “On balance I recommend no_tax today — do not introduce a dedicated replacement tax now”

~~~~text
On wellbeing, the pro‑tax claims are weakly supported: slowing job losses rests on one very‑low‑certainty model [e04], and funding income support is mixed [e05]. The no‑tax claims about innovation and competitiveness were not measured here. A meta‑analysis finds robot effects on wages near zero [e01], so economy‑wide wage harm is unproven, though models warn of rising inequality [e03][e06].

On fairness, making gainers compensate displaced workers is appealing [e05], but models disagree on whether a robot tax reduces or worsens inequality [e06][e07]; not taxing leaves the existing tilt toward capital untouched [e04][e27].

On rights, neither option breaches a UDHR/ICCPR right on this evidence.

On sustainability of revenue, the risk is real: labour‑based receipts deteriorate [e29] and automation can erode particular bases [e24]. But a replacement‑triggered tax is hard to define, invites avoidance, and is best temporary [e20][e25][e03]; broadening capital, consumption or transaction taxes plus administration reform looks more durable [e07][e16][e30].

On evidence and reversibility, both options are graded very low; no study tests this actual policy, only models and related instruments. Either choice can be undone, though a narrowly defined automation tax creates classification disputes that are costly to unwind [e20].

On balance I recommend no_tax today — do not introduce a dedicated replacement tax now — while rebalancing capital and labour taxation and strengthening collection [e27][e16]. Confidence is low: the tax side's supporting evidence is modelled and contested [e04][e05][e07], the no‑tax side's economic claims are untested, and the revenue threat, though plausible, is a scenario, not a measurement.

Main reason: Companies would not face a new charge for using machines, and people who lose jobs would still get help, paid for by fixing the wider tax rules rather than taxing each replaced worker. Nobody has actually tried this tax, so we could be wrong.
~~~~

<a id="a017"></a>

### Kimi, round 1: Tax them

Quote the pick rests on: “On balance, I would recommend **tax**”

~~~~text
For **no_tax**, wellbeing is mixed: avoiding a robot tax could prevent investment distortions [e07], but it provides no direct help to displaced workers. Fairness is weaker where companies keep automation gains while workers bear job losses, although the overall wage evidence is close to zero and insignificant [e01]. Rights are neutral. Sustainability is also mixed: it avoids difficult decisions about defining and taxing automation [e20], but does not answer the UK’s possible future revenue loss. On evidence and reversibility, the claimed innovation and competitiveness benefits were not measured; this option is reversible, but its supporting evidence is very weak.

For **tax**, wellbeing could improve if slower automation protects employment [e04] and revenues support displaced workers, but the funding results are highly conditional [e05], and some models find zero robot tax optimal or warn of unintended effects [e06][e07]. Fairness is stronger because automation gains can be shared with affected workers. Rights are neutral. Sustainability could improve through funding for support and training, although design problems and possible long-run competitiveness losses matter [e20]. On evidence and reversibility, support comes only from closely related models, not tests of this policy; certainty is very low. A temporary tax would be more reversible and better supported than a permanent one, since one model favours taxing robots only while current routine workers remain in the workforce [e03].

On balance, I would recommend **tax**, but tentatively and as a temporary, targeted measure with regular review, not a permanent blanket tax. My confidence is low because both sides have very-low-certainty evidence and important effects remain unmeasured.

Main reason:
Workers who lose their jobs could get more time and financial help to adjust. The tax should be temporary because it might also discourage useful investment.
~~~~

<a id="a018"></a>

### Kimi, round 2: Tax them

Quote the pick rests on: “On balance, I recommend a temporary, narrowly designed tax with independent review, alongside support and retraining, rather than no tax.”

~~~~text
Taxing could improve wellbeing by slowing displacement and giving workers time to retrain, but this rests on one indirect modelling study and is very uncertain [e04]. It could also fund support, although the relevant simulation gives mixed results and shows that benefits depend on output gains and fiscal limits [e05]. On fairness, it would make companies gaining from replacement contribute to affected workers; models suggest temporary taxes can help existing routine workers [e03]. On sustainability, it could offset lost revenue, but defining taxable automation is difficult and a permanent tax may harm competitiveness [e20]. The evidence is weak and model-based; a temporary, reviewed tax would be reversible.

Not taxing could protect investment, adoption and productivity, supporting longer-term wellbeing. One model favours a zero robot tax because investment distortions outweigh redistribution [e07], while other models warn that automation can increase inequality regardless of whether policies use robot taxes [e06]. It is fairer in respecting companies’ freedom to choose efficient methods, but may leave displaced workers bearing concentrated losses. It avoids administrative problems and preserves competitiveness, yet could leave government finances exposed if labour revenues fall. Claims that a tax would reduce innovation or disadvantage firms against untaxed competitors were not measured in this pack. This option is also reversible, but waiting could make workers’ losses harder to remedy.

Neither option inherently breaches a UDHR or ICCPR right.

On balance, I recommend a temporary, narrowly designed tax with independent review, alongside support and retraining, rather than no tax. Confidence is low: the evidence is very uncertain, and the tax should be removed or redesigned if it substantially damages investment without helping workers.

Main reason:
People who lose their jobs could face sudden hardship while companies gain from replacing them. A temporary charge could give those workers time and help, while limiting the risk of lasting harm to businesses.
~~~~

<a id="a019"></a>

### GLM, round 1: Do not tax them

Quote the pick rests on: “On balance, no_tax — do not introduce a tax specifically on AI replacement”

~~~~text
Both options rest on very uncertain evidence: the certainty of each option's main benefit is rated very low, and no study in the pack tests a tax on AI replacement as such — only models and related instruments.

Wellbeing: The evidence pack contains no direct study of wellbeing under either option, so neither can be judged confidently. Models suggest a robot tax could raise output and welfare in some settings [e18, e19], but others find zero optimal robot tax because investment distortions offset redistribution [e07], or warn of side effects on growth and welfare however financed [e06]. Fairness: A tax could slow displacement and give workers time to retrain [e04], and fund income support for displaced workers [e05]; but one model finds a levy plus pricing changes can leave output below the no-automation case [e05]. A meta-analysis finds industrial robots' overall wage effect near zero, though with preferential selection of negative US results [e01], which weakens the fairness case for a tax. Rights: Neither option clearly breaches a listed human right. Sustainability: A permanent tax risks lost competitiveness and is hard to define, with capital-allowance schedules suggested as a workaround [e20]; several papers argue the real problem is that capital is under-taxed relative to labour, and that rebalancing the general tax system beats singling out robots [e27, e04, e07]. Evidence and reversibility: Evidence for both sides is thin and model-based [e03, e04, e07, e18]; a new tax is reversible but hard to design [e20].

Recommendation: On balance, no_tax — do not introduce a tax specifically on AI replacement, and instead address fairness through general tax rebalancing and support for displaced workers [e27, e04]. I am not confident; the case for a temporary robot tax in some models [e03, e18] means this should be revisited if displacement grows.

Main reason:
Workers displaced by AI deserve help, but the studies say singling out AI with a special tax is hard to design and may cost jobs and growth, while fixing the wider tax system can help the same workers more safely.
~~~~

<a id="a020"></a>

### GLM, round 2: Tax them

Quote the pick rests on: “I would lean toward a modest, temporary tax on AI-driven displacement, tied to support for displaced workers, with low confidence.”

~~~~text
Both options rest on weak evidence, and the pack's studies mostly model robot or automation taxes rather than an AI-replacement tax directly.

**Tax:** On wellbeing, the modelling studies disagree: some find a robot or automation tax can raise welfare or output at a steady state [e18, e19, e03, e04], while others find the optimal robot tax is zero because investment distortions offset redistribution [e07], and standard policies can backfire [e06]. On fairness, several models say a temporary tax can counter rising inequality from automation [e03, e23], and one simulation suggests tax-financed benefits can largely protect displaced workers' consumption [e05], though results are mixed and uncertain. On sustainability, most models favour a temporary rather than permanent tax, warning of lost competitiveness and innovation over time [e20, e03]. On evidence and reversibility, certainty is very low; but a tax can be piloted and repealed, which helps. No listed human right is breached.

**No tax:** On wellbeing, avoiding the tax sidesteps the investment distortions models warn about [e07] and avoids the definitional and competitiveness problems of taxing "robots" [e20, e27]. On fairness, the evidence cuts against it: models predict automation raises inequality and lowers the labour share [e03, e06], and the meta-analysis finds no significant wage gain to offset this [e01]. On sustainability, doing nothing leaves the fiscal risk unaddressed; the news background notes a possible £110 billion revenue shortfall by 2036. On evidence and reversibility, the claimed harms of taxing (lost innovation, competitive disadvantage) are simply not measured in this pack, so the case for no tax rests more on principle than evidence. No listed human right is breached.

**Recommendation:** I would lean toward a modest, temporary tax on AI-driven displacement, tied to support for displaced workers, with low confidence. The fairness and revenue risks of inaction are modelled and plausible; the harms claimed for taxing are unmeasured; and a temporary tax is reversible [e03, e20]. Rebalancing capital and labour taxation more broadly is a sensible companion [e04, e27].

Main reason:
Workers replaced by AI could lose income while the government loses tax money; a small, temporary tax on companies that replace workers would help pay to support those workers, and it can be stopped if it causes problems.
~~~~

<a id="a021"></a>

### MiniMax, round 1: Do not tax them

Quote the pick rests on: “I would not introduce this tax today, with low confidence.”

~~~~text
Taxing AI replacement could improve wellbeing by slowing displacement and funding support or retraining, but this is based only on indirect, low-quality modelling [e03, e04, e05]. For fairness, it could require firms benefiting from automation to share gains and temporarily protect workers who cannot change occupations [e03]. However, some corporate-tax burdens may reach workers or consumers [e13, e14]. Its fiscal sustainability is uncertain: one simulation gives mixed results [e05], while another model finds no long-run robot tax optimal [e07]. A permanent tax also risks competitiveness, and defining what counts as “AI replacement” is difficult [e20]. Evidence and reversibility are weak: no study tests this policy directly, although a temporary tax could be reversed.

Not taxing could support wellbeing by avoiding a possible barrier to productivity-enhancing adoption; one low-quality study finds large firm-productivity gains from AI [e09]. Yet a moderate-quality review finds no significant overall wage effect from industrial robots, so the benefits for workers are also uncertain [e01]. On fairness, no tax leaves firms free to automate but may allow gains to remain concentrated unless other policies capture and redistribute them [e02]. Fiscal sustainability could weaken if automation shifts income away from wages, although the evidence is very limited [e30]. Evidence and reversibility are also weak: the claimed innovation and competitiveness harms were not measured, while a future tax remains possible but cannot undo every prior job loss.

Neither option, as framed, necessarily breaches a right in the UDHR or ICCPR.

I would not introduce this tax today, with low confidence. Relevant models disagree: some support temporary or targeted automation taxes [e03, e04, e18], while others favour broader tax reforms or find zero robot tax optimal [e07, e27]. Existing capital and labour taxes could be rebalanced instead.

Main reason:
Workers may lose jobs while companies gain, but nobody has shown that this new tax would reliably help workers more than it harms them. A poorly designed tax could also slow beneficial technology.
~~~~

<a id="a022"></a>

### MiniMax, round 2: Do not tax them

Quote the pick rests on: “I would not introduce the tax today, with low confidence.”

~~~~text
Do not tax does better on wellbeing only if preserving investment is decisive: related models find long-run investment distortions from robot or capital taxes [e07] and warn that a permanent automation tax may hurt competitiveness [e20]. Neither tests this tax, while the moderate-quality wage review finds no economically significant robot-wage effect [e01]. On fairness, it may leave gains with firms as inequality and excessive automation rise under current rules [e03, e04]. The pack establishes no UDHR/ICCPR breach. On sustainability, it may protect investment but leave labour-tax revenues exposed to automation [e29, e30]. Evidence is very low and indirect; innovation and competitiveness benefits were not measured. The policy is reversible, but lost jobs may not be.

Taxing may do better on fairness and wellbeing: one model favors a temporary robot tax while routine workers remain active [e03], and another finds an automation tax can raise employment when broader reform is unavailable [e04]. It may fund support, although e05 is mixed and depends on output, profits, prices and fiscal limits. However, e07 finds a zero optimal robot tax at baseline, and e06 warns of unintended effects. The pack establishes no human-rights breach. Sustainability could improve through revenue and protection, but defining the tax is difficult and permanence may harm competitiveness [e20]. Evidence is low or very low, with no test of this exact policy. A temporary tax is reversible, though investment and displacement effects may persist.

I would not introduce the tax today, with low confidence. The possible worker benefits are conditional and model-dependent, while direct evidence about this tax, its administration and its investment effects is absent.

Main reason:
Workers may lose jobs and help if companies are not taxed, but companies may invest less and create fewer jobs if they are. Since nobody has tested this exact tax, it is safer not to add it yet.
~~~~

<a id="a023"></a>

### Command, round 1: Tax them

Quote the pick rests on: “On balance, I recommend the tax option because it provides a mechanism to fund assistance for workers, which is a concrete benefit, while the downside is modest and reversible.”

~~~~text
The tax option could improve wellbeing by funding income support and training for displaced workers (k02, [e05]) and may slow job losses giving time to retrain (k01, [e04]), but the evidence is very low and comes only from models. It appears fair because companies that gain from replacing workers share those gains (v01). It does not clearly breach a human right; taxing firms does not directly deny the right to work or an adequate standard of living. For sustainability, a tax can raise revenue to sustain social programs, though the long‑run fiscal impact is uncertain ([e03]). Evidence and reversibility are weak; no real‑world test exists, making reversal easy if later repealed.  

The no_tax option may preserve wellbeing by avoiding a disincentive to innovation and productivity gains (k03 not measured), but without a tax it offers little direct support to displaced workers, risking lower welfare and possibly undermining the right to social security if state aid is insufficient. It is fair in the sense that firms remain free to choose efficient methods (v02). Sustainability could suffer as automation may reduce tax bases, limiting fiscal capacity ([e04]). Evidence and reversibility are also very low, with no direct evaluation.  

Neither option clearly breaches a UDHR/ICCPR right, though a lack of support for displaced workers could affect the right to an adequate standard of living if not compensated elsewhere.  

On balance, I recommend the tax option because it provides a mechanism to fund assistance for workers, which is a concrete benefit, while the downside is modest and reversible. I am moderately confident, given the low but consistent modelling evidence.  

Main reason:  
Workers get money and training when jobs are lost, and companies help pay for it.
~~~~

<a id="a024"></a>

### Command, round 2: Tax them

Quote the pick rests on: “On balance, I recommend introducing a modest tax on AI‑driven replacement”

~~~~text
The no_tax option performs weakly on wellbeing because without a tax it offers no direct income support to workers displaced by AI, and simulations show consumption can fall sharply (e05). It scores better on fairness if firms keep all productivity gains, but this leaves workers bearing the loss, making outcomes uneven. Sustainability is threatened as tax revenues may drop when automation replaces labor (e24, e29), risking public services. Evidence and reversibility are very weak; no study directly tests the policy, and reversing a future tax would be politically harder than keeping the status quo. The tax option improves wellbeing by funding benefits that keep displaced workers’ consumption near prior levels (e05) and can slow job loss to give time for retraining (e04). It is fairer because firms that benefit from replacing workers share those gains (v01), though some incidence may fall on wages (e11). Sustainability gains from new revenue streams, helping offset fiscal losses from automation (e05). Evidence is also very weak, with only low‑certainty modelling studies (k01, k02), and a tax could be adjusted later if needed. Neither option clearly breaches a UDHR right; the tax option can support rights to an adequate standard of living, while the no_tax option offers no such safeguard. On balance, I recommend introducing a modest tax on AI‑driven replacement because it can protect public revenue and fund support for displaced workers, even though the evidence is limited. I am not highly confident, but the potential fiscal and welfare benefits outweigh the uncertain productivity costs.  
Main reason: Companies that replace workers with AI pay a levy that funds benefits for those workers, keeping their incomes stable while the government keeps needed tax money.
~~~~
