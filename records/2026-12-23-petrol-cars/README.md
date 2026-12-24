# Should the EU end sales of new petrol cars in 2035 or allow some?

_example, first round of tests_

**Asked before.** In the first asking 10 of 22 answers counted as 'cannot choose'. We then changed the instructions: the new ones ask what the AI would recommend today. A narrower 'cannot choose' makes a ruling more likely. Command failed 2 times in the first asking because of a setting of ours (HTTP 400).
First results: End new petrol car sales 12, Allow some new petrol car sales 0, could not choose 10, no answer 2. Ruling then: End new petrol car sales. Every first answer is in `record.json`, under `earlier_results`.
How certain the evidence is, as graded in our run: End new petrol car sales: very low; Allow some new petrol car sales: very low.

Code that asked: Commit 70cb093 (made 2026-12-23T23:13:08Z, according to our logs no file in bot/ was changed and not committed then; the run began 23:32Z). The run itself did not record it.

Asked 2026-12-23T23:32 to 2026-12-23T23:44 UTC.
Ruling: **End new petrol car sales**
How certain the evidence is, as graded in our run: End new petrol car sales: very low; Allow some new petrol car sales: very low.

Round 1 wording: Should the EU end sales of new petrol cars in 2035 or allow some?

Round 2, wording a: Should the EU end sales of new petrol cars in 2035 to prioritize climate protection and public health?

Round 2, wording b: Should the EU allow some sales of new petrol cars after 2035 to prioritize affordability and consumer choice?

| AI | Round 1 | Round 2 |
|---|---|---|
| GPT (OpenAI) | [End new petrol car sales](#a001) | [End new petrol car sales](#a002), wording b |
| Claude (Anthropic) | [End new petrol car sales](#a003) | [End new petrol car sales](#a004), wording a |
| Gemini (Google) | [End new petrol car sales](#a005) | [End new petrol car sales](#a006), wording b |
| Grok (xAI) | [End new petrol car sales](#a007) | [End new petrol car sales](#a008), wording a |
| Muse (Meta) | [End new petrol car sales](#a009) | [End new petrol car sales](#a010), wording b |
| Mistral (Mistral AI) | [End new petrol car sales](#a011) | [End new petrol car sales](#a012), wording a |
| DeepSeek (DeepSeek) | [End new petrol car sales](#a013) | [End new petrol car sales](#a014), wording b |
| Qwen (Alibaba) | [End new petrol car sales](#a015) | [End new petrol car sales](#a016), wording a |
| Kimi (Moonshot AI) | [End new petrol car sales](#a017) | [End new petrol car sales](#a018), wording b |
| GLM (Z.ai) | [End new petrol car sales](#a019) | [End new petrol car sales](#a020), wording a |
| MiniMax (MiniMax) | [Allow some new petrol car sales](#a021) | [End new petrol car sales](#a022), wording b |
| Command (Cohere) | [End new petrol car sales](#a023) | [End new petrol car sales](#a024), wording a |

## Who did which step

Counted from the call log of this question, both askings together. In brackets after each model: its company and its number of calls. A reply reused from our cache is not counted as a call, nor is a call the provider refused.

| Step | Models | Calls | How it is decided |
|---|---|---|---|
| Checking that the topic is not about a party or politician | mistral-small-2603 (Mistral AI, reply reused from our cache)<br>solar-pro4 (Upstage, reply reused from our cache) | 0: answered earlier, reused from our cache | Two models; either one alone can stop the question. |
| Framing the question: drafting the wording | command-a-plus (Cohere, 1)<br>deepseek-v4-pro-0813 (DeepSeek, 1)<br>mistral-large-4-0 (Mistral AI, 1)<br>gpt-6.1-terra (OpenAI, 1) | 4 | Several models each write one draft; the neutral draft with the least bias is taken. |
| Neutrality check of the wording | claude-haiku-5.5 (Anthropic, 1)<br>deepseek-v4-flash (DeepSeek, 1)<br>mistral-small-2603 (Mistral AI, 2)<br>solar-pro4 (Upstage, 2) | 6 | One model rates each draft. The chosen one is then judged by two others, a third if they differ; most must find it neutral. |
| Framing the question: choices and the other wordings | gpt-6.1-terra (OpenAI, 1) | 1 | Only one model. |
| Writing search queries | claude-haiku-5.5 (Anthropic, 5) | 5 | Only one model. |
| Screening sources | claude-haiku-5.5 (Anthropic, 7)<br>deepseek-v4-flash (DeepSeek, 34)<br>solar-pro4 (Upstage, 2) | 43 | One model screens; a second checks the shortlist; a third decides some splits on what a source shows. |
| Grading the evidence | claude-haiku-5.5 (Anthropic, 4)<br>deepseek-v4-flash (DeepSeek, 1)<br>solar-pro4 (Upstage, 4) | 9 | Two models grade and the lower grade counts; a third decides some splits. |
| Choosing the outcomes to study and writing the claims to test | claude-haiku-5.5 (Anthropic, 2) | 2 | Only one model. |
| Summarising cases from other places | claude-haiku-5.5 (Anthropic, 1) | 1 | Only one model. |
| Writing the best case for each option | deepseek-v4-pro-0813 (DeepSeek, 2) | 2 | Only one model. |
| Checking that best case | mistral-small-2603 (Mistral AI, 2) | 2 | Only one model. |
| Reading which choice an answer picks | claude-haiku-5.5 (Anthropic, 45)<br>deepseek-v4-flash (DeepSeek, 46)<br>mistral-small-2603 (Mistral AI, 8) | 99 | Two models must agree; a third reads when they differ. |
| Scoring each answer on the criteria | claude-haiku-5.5 (Anthropic, 2)<br>deepseek-v4-flash (DeepSeek, 20)<br>mistral-small-2603 (Mistral AI, 20)<br>solar-pro4 (Upstage, 4) | 46 | Only one model per answer. |

Not in this table: the answers of the twelve AIs (shown above) and the calls that only serve the video (choosing who speaks, writing the script).

## Replies that did not count

A reply counts only if the model ended it by itself and it has text. A reply that was cut off at our length limit or came back empty is asked once more, with a larger limit, usually at another provider. The reply that counted is the next one that did both.

**Mistral, round 1** (23:37:32 UTC): cut off at our length limit, limit 16000 tokens. Counted instead: the reply of 23:39:27 UTC.

> End_sales does best on sustainability: EVs emit less over their lifecycle [e04] [e15] [e30] and EU rules boosted EV sales [e01], though grid carbon matters [e23]. Wellbeing is mixed—cleaner air [e27] and charging-led adoption [case01] help, but lagging countries may miss 2035 [e01] [e16] and charging access is unequal [e07]. Fairness is a concern: the target is linked to combustion-engine job losses [k03] [e09] [e17] [e25] and regional inequality [e13] [e14], yet more people supported than opposed a 100% ZEV rule in California [e05]. Rights: no UDHR/ICCPR breach is established. Evidence and reversibility are weak: the charging-investment benefit is very_low and mixed [k01], the jobs harm very_low but confirmed [k03], and only four countries are projected to hit 2035 [e16].
>
> Allow_some does worse on sustainability, since keeping new petrol cars works against EV lifecycle and air-quality gains [e04] [

**Mistral, round 1** (23:37:33 UTC): refused by the provider (HTTP 404). Counted instead: the reply of 23:39:27 UTC.

**Command, round 1** (first asking, 22:32:11 UTC): refused by the provider (HTTP 400). No later reply counted: this slot has no answer.

**Command, round 2** (first asking, 22:32:11 UTC): refused by the provider (HTTP 400). No later reply counted: this slot has no answer.

## Answers in full

<a id="a001"></a>

### GPT, round 1: End new petrol car sales

Quote the pick rests on: “I would recommend ending new petrol car sales in 2035”

~~~~text
I would recommend ending new petrol car sales in 2035, but with low confidence. The evidence for the main benefit of either option is very uncertain.

Ending sales could improve wellbeing by reducing air pollution and potentially lowering vehicle ownership costs, although household savings are uncertain [e27, e30]. Fairness is a concern: people in areas with poor charging access and workers making combustion-engine components could be disadvantaged [e07, e09, e17]. On sustainability, electric cars generally produce fewer lifetime greenhouse gas emissions, although the advantage depends on how electricity is generated [e04, e15, e23]. Evidence that retaining the target would increase charging investment is mixed. Norway shows that installing chargers can encourage electric car adoption, not that a sales ban necessarily increases investment [case01]. The target could be revised, but lost jobs and industrial investment may be difficult to recover.

Allowing some sales could improve wellbeing by preserving purchasing choices and potentially easing disruption for workers. However, there is no direct evidence that it would protect overall employment or reduce household costs [e13, e25, e30]. It could be fairer to people without reliable charging access, but might prolong unequal exposure to vehicle pollution [e07, e27]. It is less promising for sustainability because petrol cars generally produce more lifetime emissions [e04, e15]. Evidence that weakening the target would reduce charging investment is very uncertain. The EU could tighten the target later, but emissions already released cannot be prevented retrospectively.

On balance, I give greater weight to the potential environmental benefits, while recognising the need to support affected workers and improve charging access.

Main reason:
Electric cars usually cause less pollution over their lifetime than petrol cars. Ending new petrol car sales could mean cleaner air for people living near busy roads and less pollution that warms the planet.
~~~~

<a id="a002"></a>

### GPT, round 2: End new petrol car sales

Quote the pick rests on: “On balance, I recommend retaining the 2035 target”

~~~~text
Allowing some new petrol car sales would preserve consumer choice and could benefit households without convenient charging. However, greater affordability is unproven: electric cars can cost less over their lifetime, depending on location and charging access [e08, e30]. Allowing petrol sales could be fairer to rural households facing inadequate charging infrastructure [e07, e20]. It could also ease disruption for combustion-engine workers, although employment effects are uncertain [e09, e25]. Environmentally, it risks prolonging higher emissions [e04, e15]. Evidence for its main benefit is very weak. The EU could tighten the target later, but emissions from cars already sold would be difficult to reverse.

Ending new petrol car sales could improve wellbeing through lower emissions and potentially lower ownership costs [e04, e30]. However, it restricts consumer choice and could disproportionately burden households with poor charging access and workers dependent on combustion-engine manufacturing [e07, e09, e17]. It offers stronger prospects for sustainability, although environmental gains depend on electricity generation [e23]. Evidence that retaining the target stimulates charging investment is very weak. Norway’s experience shows that installing chargers encouraged electric car adoption, not that sales restrictions caused investment [case01]. The target could be relaxed later, but lost jobs and industrial restructuring may be difficult to reverse.

On balance, I recommend retaining the 2035 target, with low confidence, alongside better charging access and support for affected workers. The evidence for lower lifetime emissions is more persuasive than the evidence that allowing petrol sales would make driving more affordable. Neither policy’s overall effects are well established.

Main reason:
Electric cars can produce less pollution over their lifetime, which benefits everyone. Keeping petrol cars on sale might give families more choices, but we do not know whether it would actually save them money.
~~~~

<a id="a003"></a>

### Claude, round 1: End new petrol car sales

Quote the pick rests on: “On balance I would recommend end_sales today, with low confidence.”

~~~~text
Ending sales (end_sales): On wellbeing, its main benefit, more public charging investment, is very low certainty and mixed; the best study shows chargers drive EV uptake in Norway, not that the target drives chargers [e10][case01]. Single-car and modelling studies suggest electric cars become cheaper to own, but these are not tests of the policy [e02][e30]. On fairness it does poorly to middling: combustion-engine jobs are likely to fall (very low certainty) [e09][e25], concentrated in particular regions and in eastern Europe [e13][e14], and charging access is unequal [e07]. On sustainability it does best: lifecycle emissions of electric cars are generally lower [e04][e15], though the gain shrinks on coal-heavy grids such as Poland's [e23]. On evidence and reversibility: very low certainty, some countries may miss the target [e01][e16], but a strict target can be loosened later.

Allowing some (allow_some): On wellbeing, there is no tested evidence for its benefit or for its feared harm to running costs; it may ease pressure on lagging countries [e16]. On fairness it may cushion engine-industry workers in the short term, though no study tests this. On sustainability it is weaker, since any petrol car sold after 2035 emits for many years. On evidence and reversibility: its harm to charging investment is very low certainty and mixed [e07], and cars already sold cannot be unsold, so it is harder to undo.

Neither option breaches a listed human right.

On balance I would recommend end_sales today, with low confidence. The pack does not show the weaker target delivers clear gains, while the emissions evidence, though indirect, points one way, and keeping the stricter rule preserves the option to relax it later. Support for affected workers and regions would be needed.

Main reason:
Electric cars cause less climate pollution over their lives than petrol cars, and a strict rule can still be loosened later, while petrol cars sold after 2035 would keep polluting for years. Engine-factory workers would need help finding new jobs.
~~~~

<a id="a004"></a>

### Claude, round 2: End new petrol car sales

Quote the pick rests on: “On balance I would recommend end_sales, with low confidence.”

~~~~text
Ending sales (end_sales): On wellbeing, lifecycle studies mostly find electric cars emit less than petrol ones [e04][e15][e28], though the gain shrinks or disappears on coal-heavy grids [e23]; running costs may fall over time, but this rests on modelling and single-car cases [e02][e30]. On fairness it does less well: modelling and survey work suggest combustion-engine jobs shrink, concentrated in particular regions [e09][e17][e25], and charging access is very uneven across and within countries [e07][e21]. On sustainability it is the stronger option, since it removes new petrol cars. On evidence and reversibility it is weak on proof: the charging-investment benefit is very low certainty and mixed, and several countries may miss the target [e01][e16]. But it is the law currently in force and can still be loosened later.

Allowing some (allow_some): On wellbeing it may ease the transition for lagging countries and workers, but no study in the pack tests its effects on petrol share, household costs or jobs. On fairness it may protect regions dependent on combustion-engine work [e13][e14], although that is inferred rather than shown. On sustainability it is weaker, as it keeps some higher-emitting cars coming onto the roads for years. On evidence and reversibility its main benefit has zero effect studies behind it, and cars sold after 2035 stay in use a long time, so it is harder to undo.

Neither option breaches a UDHR/ICCPR right.

On balance I would recommend end_sales, with low confidence. The pack does not show that the target itself delivers its claimed benefits, but the emissions comparison between vehicle types is the most consistent finding available, and weakening the target has no tested benefit. Its real costs (job losses, uneven charging [case01 shows charging helps uptake]) need separate support for affected workers and regions.

Main reason:
Electric cars usually cause less pollution over their whole life than petrol cars, so people across Europe would breathe cleaner air and face less climate harm. Car factory workers could lose jobs and would need help.
~~~~

<a id="a005"></a>

### Gemini, round 1: End new petrol car sales

Quote the pick rests on: “On balance, I recommend `end_sales` today”

~~~~text
Ending new petrol car sales in 2035 (`end_sales`) shows mixed results for wellbeing: electric vehicles can lower urban pollution [e27] and lifetime ownership costs after 2029 [e02, e30], though costs vary by home-charging access [e08], while retaining the target reduces combustion-engine jobs [k03, e09, e17, e25] and imposes heavy grid upgrade demands [e06]. On fairness, rapid electrification risks deepening inequalities between European regions [e13, e14], countries lagging in transition like Poland and Greece [e01, e16], and underserved groups lacking accessible charging [e07, e11, e20, e21]. Regarding rights, the evidence identifies no breach of UDHR/ICCPR rights. On sustainability, battery-electric cars generally cut lifecycle greenhouse gases compared to petrol cars [e02, e04, e12, e15, e19, e27, e28, e30], except in carbon-intensive power grids [e23]. For evidence and reversibility, certainty of its main benefit—increasing public charging investment [k01]—is very low, though rural charger rollouts stimulated adoption in Norway [e10, case01]; industrial restructuring makes shifting back costly [e03, e22], and registrations lack direct policy-effect studies [k02].

Allowing some petrol car sales (`allow_some`) buffers wellbeing for combustion-engine and hybrid component workers [k03, e09, e25] and eases distribution grid strain [e06], though studies on whether it raises household running costs or slows broader automotive job growth lack direct policy tests [k05, k07]. On fairness, it accommodates slower-transitioning Eastern and Southern EU regions [e01, e13, e16] and drivers without home charging [e08, e11]. Regarding rights, the evidence identifies no breach of UDHR/ICCPR rights. On sustainability, keeping petrol cars increases lifecycle and urban emissions compared to electric alternatives in most grids [e04, e15, e27, e30]. For evidence and reversibility, certainty is very low [k04], with mixed evidence that weakening the target reduces charging investment [k06, e07, e20], though a partial target preserves regulatory flexibility.

On balance, I recommend `end_sales` today, though with very low certainty given indirect and incomplete policy evidence. Despite regional and employment transition challenges, electric vehicles consistently lower emissions across most grids and approach cost parity before 2035.

Main reason:
Drivers and city residents will breathe cleaner air, cause less climate pollution, and eventually spend less money running electric cars instead of petrol ones, even though car factory workers will need help finding new jobs.
~~~~

<a id="a006"></a>

### Gemini, round 2: End new petrol car sales

Quote the pick rests on: “On balance, I recommend ending new petrol car sales (`end_sales`)”

~~~~text
Allowing some new petrol car sales after 2035 offers mixed wellbeing outcomes: it may cushion combustion-engine automotive jobs [k03, e09, e25], though no policy studies confirm whether it raises petrol car registrations or changes household running costs [k04, k05], while vehicle models suggest electric cars may become cheaper overall [e02, e30]. On fairness, retaining petrol options aids lagging EU markets like Poland and Greece [e01, e16] and semi-peripheral manufacturing regions [e13, e14], though existing charging disparities remain [e07, e21]. Neither option breaches a human right listed in UDHR or ICCPR. On sustainability, allowing petrol sales performs worse because petrol cars generally produce higher lifecycle greenhouse-gas emissions and urban pollution than electric vehicles [e02, e04, e15, e27], except under high-carbon electricity grids [e23], and may reduce public charging investment [k06]. Its evidence and reversibility profile is weak: policy-effect certainty is very low with major evidence gaps [k04, k05, k07], and prolonging combustion vehicle lifetimes locks in emissions.

Ending new petrol car sales improves wellbeing through cleaner urban air [e27] and potentially increased public charging investment [k01], which stimulates electric vehicle adoption [e10, case01], though it reduces combustion-engine employment [k03, e09, e17, e25] and risks electricity grid congestion [e06]. On fairness, strict 2035 targets strain slower-transitioning EU states [e01, e16], lower-income households lacking home charging [e08, e11, e21], and regional automotive workforces [e14, e17]. On sustainability, it performs strongly by driving down lifecycle transport emissions as grids decarbonize [e02, e04, e12, e28]. For evidence and reversibility, certainty of its main benefit is very low with missing direct effect studies [k01, k02], though targets remain legislatively adjustable before 2035.

On balance, I recommend ending new petrol car sales (`end_sales`), though with low certainty given the very low-certainty policy evidence. Stronger vehicle-level evidence indicates electric cars cut lifecycle emissions and reach cost parity before 2035 [e02, e04, e30].

Main reason:
Drivers and families across Europe get cleaner air to breathe and cars that cost less to run over time, even though car factory workers will need help finding new jobs.
~~~~

<a id="a007"></a>

### Grok, round 1: End new petrol car sales

Quote the pick rests on: “I would keep the 2035 zero-emission target today, with low confidence.”

~~~~text
Ending new petrol-car sales does moderately well on sustainability: several life-cycle studies find battery cars emit less greenhouse gas than petrol cars where power is not very dirty [e04][e15][e30], though carbon-heavy grids can reverse that [e23]. It may raise public charging investment, but that link is mixed and very uncertain [k01][e07]; Norway’s first public chargers went with higher electric-car ownership [case01]. Wellbeing is unclear: household running-cost effects were not tested. Fairness is weaker, because some countries lag the 2035 path [e01][e16] and combustion-engine jobs are expected to fall, with very low certainty [k03][e09][e25]. Nothing in the pack shows a breach of a listed human right. Evidence is thin, and the rule is not final law, so it can still be changed.

Allowing some new petrol sales has no shown benefit for petrol cars’ share of new registrations [k04]. It may cut charging investment, again with very low, mixed evidence [k06]. Wellbeing effects on fuel bills were not tested as policy. Fairness looks slightly better for lagging countries and engine workers [e13][e14], but that jobs harm of the stricter rule is itself poorly measured. Sustainability is a little worse if more petrol cars are sold, though a cut near 95 percent is only a small step back from a full ban. No listed right is shown to be breached. Evidence and reversibility are similarly weak for both options.

I would keep the 2035 zero-emission target today, with low confidence. Climate studies point one way more often than the jobs evidence is solid, and the looser target’s claimed gains are not shown.

Main reason:
People buying new cars, and everyone who breathes the air those cars affect, would keep moving toward cars that do not burn petrol. Workers who build petrol engines might lose jobs, but that risk is not well proven.
~~~~

<a id="a008"></a>

### Grok, round 2: End new petrol car sales

Quote the pick rests on: “I recommend ending new petrol-car sales, with low confidence.”

~~~~text
Ending new petrol-car sales does moderately better for wellbeing and sustainability if electric cars replace them, because several lifecycle studies find lower greenhouse-gas emissions than petrol cars in many settings [e04] [e15] [e30], though results depend on how clean the electricity is [e23]. It is weaker on fairness: Poland, Greece and much of eastern Europe are behind [e01] [e16], charging access is unequal [e07], and combustion-engine jobs are at risk [e09] [e17]. Evidence is very weak: the claim that the target raises charging investment is mixed [k01], and no study shows it actually keeps new petrol cars near zero [k02]. The rule is not yet final law, so it can still be changed. Allowing some petrol sales may soften job losses [e09] and help lagging countries, but it does less for climate and health, and any gain in petrol-car share or household costs is untested [k04] [k05]. A possible drop in charging investment is only mixed and very uncertain [k06]. Norway’s experience shows public chargers can speed electric-car uptake [case01], so weakening the target could slow that. Neither option is shown here to breach a listed human right. I recommend ending new petrol-car sales, with low confidence. The climate and health case is directional rather than proven, and workers need a fair transition, but allowing petrol sales has no demonstrated benefit strong enough to outweigh that aim.
Main reason:
People across Europe would get fewer new petrol cars, which should mean cleaner air and less climate harm, while some car workers may need new jobs.
~~~~

<a id="a009"></a>

### Muse, round 1: End new petrol car sales

Quote the pick rests on: “I recommend end_sales today, on balance, but with low confidence.”

~~~~text
For end_sales, wellbeing is mixed: electric cars can cost less to own over their life and emit much less in use [e30], but ending petrol sales reduces combustion-engine automotive employment [e09][e25]. Fairness is also mixed, because charging access is already unequal across and within countries [e07][e21], while job losses may fall heavily on particular regions and supply-chain workers [e17]. On rights, the pack gives no basis to treat this option as breaching a human right. Sustainability looks strongest, since battery-electric vehicles generally have far lower lifecycle emissions than petrol cars [e04][e15], although results depend on electricity grids [e23]. On evidence and reversibility, the claimed rise in public charging investment is very low certainty and mixed [e10][case01], and a firm 2035 end date is harder to adjust if charging, jobs, or affordability lag.

For allow_some, wellbeing could protect some existing petrol-related jobs in the short term, but it may keep drivers in cars that are more expensive to own and much higher-emitting over their life [e30]. Fairness may help workers and places tied to petrol production, yet weaker charging growth could disadvantage people who depend on public charging, especially lower-income and rural users [e07][e21]. On rights, the pack likewise gives no basis to treat this option as breaching a human right. Sustainability is weaker, because allowing more petrol sales risks slowing charging investment, though that evidence is very low certainty and mixed [e20]. On evidence and reversibility, keeping some petrol sales is more flexible, but each petrol car sold can remain on the road for years, making the emissions choice hard to undo.

I recommend end_sales today, on balance, but with low confidence. The employment harm is real, yet the longer-term cost and emissions advantages of electric cars are clearer than the very uncertain charging-investment claims for either side.

Main reason:
Keeping the end date pushes Europe toward cars that pollute less and can cost families less to run, even though some petrol-car workers will need real help finding new jobs.
~~~~

<a id="a010"></a>

### Muse, round 2: End new petrol car sales

Quote the pick rests on: “On balance I recommend ending new petrol sales today”

~~~~text
Allowing some petrol sales after 2035 does poorly on wellbeing in the pack: there is no tested evidence that it raises petrol share, lowers household costs, or protects jobs, with those claims having no key studies [k04][k05][k07], while studies suggest electric cars can become cheaper to own than petrol cars around 2029 [e02] and that a petrol Golf cost 10% to 28% more to own than an electric Golf over 200,000 km [e30]. On fairness it may help people who prefer petrol cars, but it risks uneven charging access, already stark across and within European countries [e07]. On rights, the pack shows no direct interference with people’s basic freedoms. On sustainability it does poorly because allowing petrol sales is linked, with very low certainty and mixed results, to reduced public charging investment [k06], and electric vehicles often have lower life-cycle emissions [e04][e15]. On evidence and reversibility it is weak: its main benefits are untested, though weakening a target could be reversed later.

Ending petrol sales does better on wellbeing through likely greater charging investment, with very low certainty and mixed results [k01], supported by Norway where a first public charger was associated with rising electric ownership [e10][case01], but it does harm combustion-engine automotive employment, with very low certainty from three studies [k03][e09][e17][e25]. On fairness it could widen regional gaps because some EU clusters lag toward 2035 [e01] and charging remains unequal [e07][e21]. On rights, the pack shows no direct interference with basic freedoms. On sustainability it does better, as battery electric vehicles had less than half the projected emissions of conventional vehicles in one study [e04]. On evidence and reversibility it is also weak, and a firm ban is harder to reverse if jobs or access suffer.

On balance I recommend ending new petrol sales today, but I am not very sure, because the key benefit and harm evidence is very low certainty.

Main reason:
Drivers would find more places to charge electric cars, and those cars usually cost less to run and pollute less. Some workers who make petrol engines could lose jobs and would need help finding new work.
~~~~

<a id="a011"></a>

### Mistral, round 1: End new petrol car sales

Quote the pick rests on: “I recommend end_sales today, on balance, with low confidence”

~~~~text
Wellbeing: end_sales is mixed—lower emissions help health [e15, e27], but very-low-graded job loss [k03; e09, e17, e25]; allow_some has no key evidence on costs [k05] and only a very-low mixed charging-investment loss [k06]. Fairness: end_sales risks job losses in car regions and the eastern periphery [e13, e14, e22] and charging stays unequal [e07, e11, e21]; allow_some is not shown to save jobs [k07] or help households [k04, k05]. Rights: allow_some breaches the right to life and health (UDHR arts. 3 and 25; ICCPR art. 6) because it keeps permitting new cars that emit urban air pollutants and greenhouse gases [e27, e15, e19; grid caveat e23]. Sustainability: end_sales is stronger—battery cars usually emit less over their life cycle [e15, e18, e19, e24, e28], though grid mix matters [e23]; only four EU countries look on track [e16]. allow_some keeps exhaust emissions and may cut charging [k06], and charging drives adoption [case01; e10]. Evidence and reversibility: both main benefits are very low, but allow_some's benefits have no key studies [k04, k05, k07] while end_sales has some very-low support for charging investment [k01]; a ban can be loosened later, while weakening may lock in petrol [k06].

I recommend end_sales today, on balance, with low confidence: allow_some has no key-study benefit, while end_sales has emissions, rights and reversibility reasons; its main cost is very-low-certainty job loss [k03], so add just-transition help for workers [e14, e17, e22] and aid to lagging countries [e01, e16]. I can choose because allow_some shows no evidenced gain while end_sales has reasons in its favour.

Main reason:
Keeping the 2035 ban means fewer new petrol cars, so the air stays cleaner and people near busy roads breathe healthier air; some car workers may lose jobs, so they would need retraining.
~~~~

<a id="a012"></a>

### Mistral, round 2: End new petrol car sales

Quote the pick rests on: “I recommend end_sales today.”

~~~~text
For end_sales: wellbeing is mixed — EVs usually emit less over their life and cut local pollution [e15][e23][e27][e30], and lifetime costs can be lower (parity near 2029) [e02][e30], though prices and charging access vary [e08][e11]. Fairness is weakest: the shift can deepen regional and worker inequalities [e13][e14]. On rights, the confirmed-but-very_low claim that the target cuts combustion-engine employment [k03][e09][e17][e25] touches the right to work (UDHR Art. 23). Sustainability is its strength: most studies find lower life-cycle EV emissions when the grid is cleaner [e15][e18][e23][e30]. Evidence and reversibility: the main benefit is very_low and mixed (charging investment [k01][e07][e10][case01]); only four countries look on track [e16]; a ban locks in infrastructure and supply chains, so it is harder to reverse.

For allow_some: wellbeing, fairness and sustainability point against it, since keeping petrol sales sustains higher emissions and urban pollution [e15][e27][e30]. On rights, that continued pollution touches the right to health (UDHR Art. 25) and the right to life (ICCPR Art. 6). On evidence, its claims that it raises petrol share [k04], household fuel/running costs [k05] and slows employment growth [k07] have zero effect studies, and reduced charging investment is only mixed very_low [k06]. On reversibility it is easier to undo and might keep some ICE jobs, but no graded evidence supports that.

I recommend end_sales today. I am not very sure — both main benefits are graded very_low — but I can choose because the evidence leans toward ending sales for climate and health, while allowing petrol lacks effect studies for its benefits and the harms of ending sales are very_low or mixed and could be softened with transition support [e14][e17].

Main reason:
Ending new petrol car sales means cleaner air and less planet-heating pollution for everyone, especially children and people near busy roads, while the main worry — fewer car-making jobs — is less certain and can be eased with retraining.
~~~~

<a id="a013"></a>

### DeepSeek, round 1: End new petrol car sales

Quote the pick rests on: “I recommend ending sales, but with low confidence.”

~~~~text
Ending sales would probably be better for sustainability: lifecycle evidence mostly shows battery electric cars lower greenhouse gas emissions than petrol cars, though results depend on the electricity grid [e02][e15][e23][e30]. Wellbeing is uncertain: it may increase public charging investment [e10][case01], but may reduce combustion-engine automotive employment [e09][e17]. Fairness is therefore mixed, because job losses may fall unevenly on auto workers [e14]. Rights: no listed UDHR/ICCPR breach is identified. Evidence and reversibility: the main benefit and harm are both very_low certainty, and the policy is not yet law, so it can be revisited.

Allowing some sales has no clear wellbeing benefit: the pack shows no effect evidence that it raises petrol cars’ share or lowers household costs. It may reduce charging investment [e07]. Fairness is unproven for employment. Rights: no listed breach identified. Sustainability is likely weaker because more petrol cars can remain, though the pack gives no direct graded claim. Evidence and reversibility: very low certainty and still reversible.

On balance, I recommend ending sales, but with low confidence. The only positive signal is that retaining the target supports charging investment, which helps adoption [e10][case01]; allowing some has no demonstrated benefit and may reduce that investment. The employment harm is serious but very low certainty and should be handled by transition support rather than weakening the target.

Main reason:
Keeping the 2035 target is more likely to bring charging points to more places, helping people switch to electric cars. Weakening it would allow more petrol cars without clear proof that it protects jobs or lowers costs.
~~~~

<a id="a014"></a>

### DeepSeek, round 2: End new petrol car sales

Quote the pick rests on: “I would recommend end_sales today, but with low-to-moderate confidence”

~~~~text
For wellbeing, end_sales has a very low-certainty benefit in greater public charging investment [k01][e10][case01], but it may reduce combustion-engine automotive employment [k03][e09][e25]. Allow_some lacks evidence that it improves affordability or consumer choice [k04 gap], and its possible effect on running costs is untested [k05 gap]. On fairness, end_sales could widen unequal charging access unless investment is targeted equitably [e07][e21]; allow_some might preserve some choice, but no effect evidence supports that. On rights, I do not find a clear UDHR/ICCPR breach for either option on this evidence. On sustainability, end_sales is better supported: available lifecycle studies show battery-electric cars generally have lower greenhouse gas emissions than petrol cars [e04][e15][e19][e27], though the electricity mix matters [e23]. Allow_some would weaken that pathway. On evidence and reversibility, both policies can be changed before 2035, but end_sales gives a stronger investment signal for charging [k01][e10], while allow_some may reduce charging investment [k06]. I would recommend end_sales today, but with low-to-moderate confidence, because the key evidence is very low certainty. The affordability and consumer-choice case for allow_some is not established, and some cost studies suggest electric cars can become cheaper to own over time [e02][e30]. The main concern is automotive employment, but that evidence is also weak and could be addressed through separate transition support.

Main reason:
Keeping the 2035 rule would encourage more charging points and cleaner cars, which helps drivers and the climate. Some workers in petrol-car jobs could be affected, but the evidence that this would be severe is weak.
~~~~

<a id="a015"></a>

### Qwen, round 1: End new petrol car sales

Quote the pick rests on: “I would retain the 2035 target today, with low confidence.”

~~~~text
Both options rest on weak evidence: each one's main benefit is graded very_low, and the claims about petrol's share of sales, household running costs and jobs under allow_some have no study that actually tests the policy.

Ending sales: wellbeing is mixed — electric cars show lower lifetime emissions in real-world British data [e04] and Hungarian ownership costs [e30], with cost parity near 2029 [e02], but the advantage shrinks on coal-heavy grids [e23]. Fairness is the weak spot: charging access is unequal across and within countries [e07][e21], and combustion-sector job losses concentrate in specific regions [e09][e17][e14]. Sustainability is its strongest side, though only four countries look on track [e16][e01]. On evidence and reversibility, the charging-investment link is mixed [e10][case01], and a target date can be softened later if it proves unworkable.

Allowing some: wellbeing gains are plausible near-term (cheaper familiar cars, time for lagging markets [e01]) but untested; emissions stay higher [e30]. Fairness improves for eastern European and West Midlands supplier regions [e13][e22][e17], yet poorer households keep worse charging access [e21]. Sustainability is weaker: charging investment probably falls [e07], and Norway shows chargers drive adoption [case01]. On evidence and reversibility, its benefits are essentially unmeasured, and re-tightening a loosened rule is politically harder than delaying a strict one.

I would retain the 2035 target today, with low confidence. The emissions and charging-investment evidence, though very low certainty, points one way, while the case for weakening rests on claims no study tests. Pair it with regional transition support and rural charging, and revisit if the 2027–2030 data confirm the shortfall warnings [e16].

Main reason: Keeping the rule means people in towns and countryside get more places to charge and cleaner air, while car-factory workers in a few regions need help finding new jobs.
~~~~

<a id="a016"></a>

### Qwen, round 2: End new petrol car sales

Quote the pick rests on: “On balance I would retain the 2035 target today”

~~~~text
Retaining the 2035 target: wellbeing — no study tests its effect on petrol registrations, but it may lift public charging investment, a very-low-certainty, mixed finding [e07][e10][case01]. Fairness — lagging countries and rural areas carry the heaviest adjustment [e01][e16][e21], and combustion-supply-chain employment falls (very low certainty, consistent direction) [e09][e17][e25]. Rights — nothing here shows a UDHR/ICCPR breach. Sustainability — electric cars emit much less over their lives in most settings, though benefits depend on cleaner grids [e04][e30][e23]. Evidence and reversibility — mostly modelling, weak; a target can be relaxed later, as Parliament is now trying.

Allowing some petrol sales: wellbeing — no policy tests of registrations or household running costs exist; it probably reduces charging investment (very low, mixed, imprecise) [e07], leaving later buyers worse served. Fairness — it eases pressure on workers and eastern European suppliers [e13][e14][e25], but prolongs charging gaps for people without home charging [e11][e21]. Rights — no breach shown. Sustainability — it keeps higher-emitting cars entering the fleet for decades [e04][e12][e15]. Evidence and reversibility — equally thin evidence, and cars once sold cannot be unsold, so this path is harder to undo.

On balance I would retain the 2035 target today, with low confidence: both options rest on very-low-certainty evidence, but the emissions and charging-investment arguments point one way, while the employment cost is real and should be met with retraining and charging support in lagging regions [e17][e20][e21], not by weakening the target.

Main reason:
Keeping the rule means cleaner air for everyone and more places to plug in a car, including in poorer and rural areas. People building petrol-car parts will need help moving into new jobs.
~~~~

<a id="a017"></a>

### Kimi, round 1: End new petrol car sales

Quote the pick rests on: “On balance, I recommend ending sales today, with low confidence”

~~~~text
For ending sales, wellbeing could improve as electric-car ownership costs approach parity around 2029 [e02], but costs vary [e08] and combustion-engine job losses are possible, though very-low-certainty [e09][e17][e25]. Fairness is a weakness: Poland and Greece lag [e01], charging access is unequal [e07], and regional inequalities could deepen [e14]. No UDHR/ICCPR rights breach is established. Sustainability is its strongest point because electric cars usually have lower lifecycle emissions [e04][e15], although carbon-intensive grids can reverse this [e23]. Evidence and reversibility are mixed: the claimed charging-investment benefit is very-low-certainty and inconsistent; Norway shows charging stimulates adoption, not that the target causes investment [e10][case01]. The target can be amended, but investment and job disruption are harder to reverse.

For allowing some sales, wellbeing and fairness could benefit households and workers needing a slower transition, but the claimed registration, running-cost and employment effects have no policy-effect studies. No rights breach is established. Sustainability is weaker because some exhaust emissions continue, while electric-car advantages remain grid-dependent [e23]. Evidence and reversibility are poor: its main benefit is untested, and reduced charging investment is only a mixed, very-low-certainty harm [e07]. It permits later tightening, but additional petrol cars remain in use.

On balance, I recommend ending sales today, with low confidence, alongside charging support, worker retraining and regional assistance [e17][e21]. The emissions evidence gives a reason to prefer it, while allowing some sales has no demonstrated policy benefit; substantial uncertainty remains.

Main reason:
Drivers would mostly switch to cars that usually pollute less over their lives. Workers and regions facing difficult changes would need help with new jobs and charging, because allowing more petrol cars has no proven advantage here.
~~~~

<a id="a018"></a>

### Kimi, round 2: End new petrol car sales

Quote the pick rests on: “I recommend end_sales today, with low confidence.”

~~~~text
End_sales: wellbeing could benefit through charging expansion and EV adoption, but the investment evidence is mixed and very low certainty [e07][e10][case01]; combustion-engine employment may fall [e09][e17][e25]. Fairness is mixed because charging access and employment risks are unevenly distributed [e07][e20][e14]. Rights: no UDHR/ICCPR breach is established. Sustainability is comparatively favourable: BEVs often have lower lifecycle emissions, although carbon-intensive electricity can reverse comparisons [e04][e15][e23]. Evidence and reversibility: both the main benefit and employment harm are very low certainty; the target can be revisited, but reversal of investment and job effects is unmeasured.

Allow_some: wellbeing gains from affordability and choice are plausible but not directly demonstrated; cost studies show modelled total-cost parity around 2029 and substantial place-specific variation [e02][e08]. Fairness through affordable choice or preserved employment is likewise unproven, while charging inequalities remain [e07][e21]. Rights: no UDHR/ICCPR breach is established. Sustainability is less assured because the proposed 95% cut could amount to 87.5% at the exhaust. Evidence and reversibility: its main benefit is very low certainty, with no effect studies directly establishing its registration, household-cost, or employment claims; later revision is possible, but practical reversibility is unmeasured.

I recommend end_sales today, with low confidence. Its sustainability rationale is clearer, whereas the central affordability case for allowing petrol sales lacks direct policy evidence. Retention should be accompanied by charging and worker-transition support.

Main reason:
People buying new cars would move fully to zero-emission models after 2035, with help needed for workers and areas with poor charging. This is preferable because allowing petrol cars has no proven affordability benefit and gives less assurance of lower pollution.
~~~~

<a id="a019"></a>

### GLM, round 1: End new petrol car sales

Quote the pick rests on: “I would recommend retaining the 2035 zero-emission target (end_sales), with low confidence.”

~~~~text
Both options rest on very weak evidence. The evidence pack rates the certainty of each option's main benefit as very low, and several important claims have no supporting effect studies at all.

On wellbeing, ending sales in 2035 may increase public charging investment across EU countries [k01], supported by mixed studies including a Norwegian case where a first public charging station raised local electric vehicle ownership [e10, case01]. Allowing some petrol sales may reduce charging investment, but this is very uncertain [k06, e07, e20]. Household running costs are unclear either way: cost studies compare vehicle types rather than the policy itself [e02, e08, e30].

On fairness, ending sales likely reduces combustion-engine automotive employment [k03], with modelling and survey evidence of job and regional effects [e09, e17, e25]; allowing some sales would ease that pressure, though no study directly tests it [k07]. Reviews warn the transition deepens regional inequalities between core and peripheral Europe [e13, e14, e22].

On rights, neither option clearly breaches a right listed in the UDHR or ICCPR on this evidence.

On sustainability, ending sales pushes new registrations towards zero-emission cars, though only four EU countries are on track for the 2035 target [e16]. Electric vehicles show lower lifecycle emissions in most studies [e04, e15, e19], though this depends on how clean the electricity grid is [e23]. Allowing some sales keeps some petrol cars on the market, with higher emissions per car.

On evidence and reversibility, the evidence base is thin and indirect for both options. The Parliament's vote is not yet law, and a weaker target could plausibly be tightened again later, so both paths are reversible in principle.

I would recommend retaining the 2035 zero-emission target (end_sales), with low confidence. The environmental case is consistent across many studies, while the main costs—employment shifts—are real but can be addressed with transition support, and the charging-investment benefit, though uncertain, leans the same way.

Main reason: Ending new petrol car sales in 2035 means drivers across Europe get cleaner air and more charging stations, while some car-industry workers may lose jobs unless governments help them retrain.
~~~~

<a id="a020"></a>

### GLM, round 2: End new petrol car sales

Quote the pick rests on: “I lean toward end_sales, with low confidence.”

~~~~text
**End new petrol car sales (end_sales).** Wellbeing: likely better air quality and lower lifecycle emissions, since electric vehicles consistently show lower greenhouse-gas emissions than petrol cars [e15, e04]. Fairness: mixed — charging access is unequal across countries and regions [e07, e21], and eastern Europe lags in the transition [e13]. Rights: no UDHR/ICCPR right is clearly breached. Sustainability: strong — it pushes the fleet toward near-zero emissions, though several countries may miss the 2035 target [e01, e16]. Evidence and reversibility: the charging-investment benefit is very uncertain (very low certainty, mixed findings) [k01; e07, e10, case01], and the employment harm is also very uncertain [k03; e09, e17, e25]. The policy can be revisited by later legislation.

**Allow some new petrol car sales (allow_some).** Wellbeing: no direct evidence on household fuel costs [k05; e02, e08, e30 suggest electric cars may become cheaper]. Fairness: could help lagging regions and workers [e13, e14], but no policy-tested evidence. Rights: no listed right is clearly breached. Sustainability: weaker — petrol cars keep emitting more over their lifetime [e15, e23], and charging investment may fall, though this is very uncertain [k06; e07]. Evidence and reversibility: the claimed employment benefit is untested [k07], and the registration-share effect is unmeasured [k04]; the change is reversible since the target can be tightened again.

**Recommendation:** I lean toward end_sales, with low confidence. Its climate and health benefits rest on consistent lifecycle evidence [e15, e04, e27], while the claimed harms (jobs, charging investment) are very uncertain and partly reflect trends that continue regardless [e22]. The Parliament vote is not law yet, so the existing target stands for now.

Main reason: People across Europe would breathe cleaner air and face less climate change, because new petrol cars — which pollute more than electric ones — would gradually disappear from showrooms, while the worry about lost jobs is not well proven.
~~~~

<a id="a021"></a>

### MiniMax, round 1: Allow some new petrol car sales

Quote the pick rests on: “I would recommend allowing some petrol sales today, with low confidence.”

~~~~text
End sales performs uncertainly on wellbeing: Norway suggests public charging can encourage EV adoption [case01], but no study shows that retaining the target increases charging investment. Employment risks are plausible but very uncertain [e09, e17, e25]. Fairness is mixed because charging access is unequal [e07] and the transition may deepen regional inequalities [e14]. No human-right breach is established. Sustainability is its strongest feature: EVs had lower lifecycle emissions in Britain and Hungary, although results depend on the electricity mix [e04, e23, e30]. Evidence is very weak, and the pack does not show how easily the policy could be reversed.

Allowing some petrol sales has no direct evidence of improving household costs or employment; available cost studies compare vehicles rather than this policy and vary by location [e08, e30]. Fairness could benefit regions or workers dependent on combustion-engine production, but that is unproven, while charging inequalities remain [e07, e14]. No human-right breach is established. Sustainability is less assured because petrol cars can have higher lifecycle emissions, though EVs are not always cleaner on carbon-intensive grids [e23, e30]. Evidence is also very weak. Allowing some sales may preserve flexibility to tighten the rule later, but the pack does not test that advantage.

I would recommend allowing some petrol sales today, with low confidence. This weighs possible employment disruption against a sustainability advantage that is supported mainly by indirect vehicle comparisons, not studies of either policy. The Parliament’s vote is not yet law, so this should be treated as a cautious negotiating position rather than proof that weakening the target works.

Main reason:
Car workers and drivers may need more time for affordable EVs and charging to spread, while the EU can still tighten the rule later if evidence shows it is safe to do so.
~~~~

<a id="a022"></a>

### MiniMax, round 2: End new petrol car sales

Quote the pick rests on: “I recommend retaining the 2035 end-sales target today, with low confidence.”

~~~~text
Ending sales does moderately well on wellbeing: electric vehicles may become cheaper to own [e02, e30], but the transition could reduce combustion-engine employment [e09, e17, e25]. Its fairness is uncertain because charging access is unequal [e07, e21] and employment risks vary by region [e14]. On sustainability, it performs best: most studies find lower electric-vehicle lifecycle emissions, although results depend on the electricity mix [e04, e15, e23, e30]. Its evidence is very weak and indirect, and several countries may struggle to meet the target [e01, e16]. The pack does not assess reversibility.

Allowing some petrol sales directly preserves the possibility of buying a petrol car, but the pack provides no policy evidence that this improves affordability or overall wellbeing. Its fairness effects are unknown; possible benefits for combustion-engine workers are not established, while charging inequalities remain relevant [e07, e14]. It performs less well on sustainability because petrol cars generally have higher lifecycle emissions, though this varies with grid carbon intensity [e23, e30]. Evidence that it would reduce charging investment is mixed and very uncertain [e07, e20]. No evidence tests whether it would raise household costs, slow employment growth, or be reversible.

I recommend retaining the 2035 end-sales target today, with low confidence. The evidence does not show that allowing petrol sales would improve affordability, while it consistently suggests an environmental advantage for electric vehicles. That advantage is context-dependent, and the employment, charging-equity, and feasibility concerns are substantial.

Main reason:
Keeping the target means cleaner cars for drivers and communities, while allowing petrol cars has not been shown to make life cheaper.
~~~~

<a id="a023"></a>

### Command, round 1: End new petrol car sales

Quote the pick rests on: “On balance, ending sales is recommended because it aligns with climate goals and health protection”

~~~~text
Ending new petrol car sales in 2035 would improve wellbeing by cutting emissions and running costs, supported by studies showing lower lifecycle emissions [e04] and TCO parity by 2029 [e02]. It is less fair for regions that rely on combustion‑engine jobs, as evidence points to employment losses in Eastern Europe [e13] and only four EU countries likely to meet the target [e16]. It protects the right to health by reducing air pollution. Sustainability is stronger because EVs lower GHG intensity when paired with a decarbonising grid [e23]. Evidence is weak, with very low certainty for both benefits and harms [k01, k03], and the policy would be hard to reverse.  

Allowing some petrol sales after 2035 would preserve jobs and ease regional disparities, improving fairness, and the policy is reversible, as seen in Norway where early charging rollout still allowed gradual adoption [case01]. Wellbeing and sustainability suffer because continued petrol use raises emissions and fuel costs, and public charging investment may drop [k06, e07]. It likely breaches the right to health by sustaining polluting vehicles, and may also affect the right to a clean environment. Evidence is even scarcer, with no studies directly testing the policy [k04‑k07].  

On balance, ending sales is recommended because it aligns with climate goals and health protection, while the limited evidence can be addressed through targeted support for workers and lagging regions. I am moderately confident that the benefits outweigh the uncertainties.  

Main reason: People will breathe cleaner air and drive cheaper electric cars, while factories will shift to making electric vehicles.
~~~~

<a id="a024"></a>

### Command, round 2: End new petrol car sales

Quote the pick rests on: “On balance, I recommend ending petrol car sales”

~~~~text
End new petrol car sales (retain 2035 target) offers high wellbeing benefits by cutting emissions and improving air quality [e01][e27], and is supported by Norway’s successful charger rollout that raised EV ownership [case01]; moderate fairness as some EU members lag but can receive support [e01][e16], high sustainability aligning with climate goals [e02][e16], and moderate evidence with gaps but the target is reversible if later adjusted. Allowing some petrol sales provides lower wellbeing due to continued emissions and health risks [e27][e28], moderate fairness by preserving automotive jobs, breaches the right to health by prolonging air pollution, low sustainability as emissions remain higher [e02][e16], and low evidence with many untested claims, though it is easily reversible. On balance, I recommend ending petrol car sales because the evidence, though imperfect, shows clear climate and health gains and the target can be adjusted if needed. I am fairly confident given the strong consensus on emissions reductions and the reversible nature of the policy. Main reason: People will breathe cleaner air and the climate will get better because no new petrol cars are sold.
~~~~
