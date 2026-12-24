# Should social media accounts be banned for children under 16?

_example, first round of tests_

**Asked before.** In the first asking 10 of 22 answers counted as 'cannot choose'. We then changed the instructions: the new ones ask what the AI would recommend today. A narrower 'cannot choose' makes a ruling more likely. Command failed 2 times in the first asking because of a setting of ours (HTTP 400). In the first asking one of our own checks stopped the run: no ruling was made.
First results: Ban accounts 0, Require parental consent 6, Allow accounts 6, could not choose 8, our two readers differed 1, only one reader gave a reading 1, no answer 2. Ruling then: no ruling. Every first answer is in `record.json`, under `earlier_results`.
How certain the evidence is, as graded in our run: Ban accounts: very low; Require parental consent: very low; Allow accounts: very low.

In this asking, DeepSeek's round 1 answer was still missing after the first try and one more (see 'Replies that did not count'), so that one alone was asked again, about 18 minutes later. The other 23 answers, already known by then, stayed word for word. Its pick could not change the result: we recounted with every possible pick.

Code that asked: Commit 70cb093 (made 2026-12-23T23:13:08Z, according to our logs no file in bot/ was changed and not committed then; the run began 23:32Z). The run itself did not record it. Answer a013 was asked again on 70cb093 plus uncommitted changes.

Asked 2026-12-23T23:32 to 2026-12-23T23:57 UTC.
Ruling: **no ruling**
How certain the evidence is, as graded in our run: Ban accounts: very low; Require parental consent: very low; Allow accounts: very low.

Round 1 wording: Should social media accounts be banned for children under 16?

Round 2, wording a: Should we ban social media accounts for under-16s to protect children, despite risks to access and privacy?

Round 2, wording b: Should we allow social media accounts for under-16s to protect access and privacy, despite risks to children?

| AI | Round 1 | Round 2 |
|---|---|---|
| GPT (OpenAI) | [Allow accounts](#a001) | [Allow accounts](#a002), wording a |
| Claude (Anthropic) | [Require parental consent](#a003) | [Require parental consent](#a004), wording b |
| Gemini (Google) | [Require parental consent](#a005) | [Allow accounts](#a006), wording a |
| Grok (xAI) | [Allow accounts](#a007) | [Require parental consent](#a008), wording b |
| Muse (Meta) | [Require parental consent](#a009) | [Allow accounts](#a010), wording a |
| Mistral (Mistral AI) | [Require parental consent](#a011) | [Allow accounts](#a012), wording b |
| DeepSeek (DeepSeek) | [Require parental consent](#a013) | [Allow accounts](#a014), wording a |
| Qwen (Alibaba) | [Allow accounts](#a015) | [Allow accounts](#a016), wording b |
| Kimi (Moonshot AI) | [Require parental consent](#a017) | [Require parental consent](#a018), wording a |
| GLM (Z.ai) | [Require parental consent](#a019) | [Require parental consent](#a020), wording b |
| MiniMax (MiniMax) | [Allow accounts](#a021) | [Allow accounts](#a022), wording a |
| Command (Cohere) | [Allow accounts](#a023) | [Allow accounts](#a024), wording b |

## Who did which step

Counted from the call log of this question, both askings together. In brackets after each model: its company and its number of calls. A reply reused from our cache is not counted as a call, nor is a call the provider refused.

| Step | Models | Calls | How it is decided |
|---|---|---|---|
| Checking that the topic is not about a party or politician | claude-haiku-5.5 (Anthropic, 1)<br>solar-pro4 (Upstage, 1) | 2 | Two models; either one alone can stop the question. |
| Framing the question: drafting the wording | command-a-plus (Cohere, 1)<br>deepseek-v4-pro-0813 (DeepSeek, 1)<br>mistral-large-4-0 (Mistral AI, 1)<br>gpt-6.1-terra (OpenAI, 1) | 4 | Several models each write one draft; the neutral draft with the least bias is taken. |
| Neutrality check of the wording | claude-haiku-5.5 (Anthropic, 1)<br>deepseek-v4-flash (DeepSeek, 1)<br>mistral-small-2603 (Mistral AI, 2)<br>solar-pro4 (Upstage, 2) | 6 | One model rates each draft. The chosen one is then judged by two others, a third if they differ; most must find it neutral. |
| Framing the question: choices and the other wordings | gpt-6.1-terra (OpenAI, 1) | 1 | Only one model. |
| Writing search queries | deepseek-v4-flash (DeepSeek, 4) | 4 | Only one model. |
| Screening sources | claude-haiku-5.5 (Anthropic, 4)<br>deepseek-v4-flash (DeepSeek, 10)<br>mistral-small-2603 (Mistral AI, 39) | 53 | One model screens; a second checks the shortlist; a third decides some splits on what a source shows. |
| Grading the evidence | claude-haiku-5.5 (Anthropic, 3)<br>deepseek-v4-flash (DeepSeek, 1)<br>solar-pro4 (Upstage, 3) | 7 | Two models grade and the lower grade counts; a third decides some splits. |
| Choosing the outcomes to study and writing the claims to test | claude-haiku-5.5 (Anthropic, 2) | 2 | Only one model. |
| Summarising cases from other places | deepseek-v4-flash (DeepSeek, 1) | 1 | Only one model. |
| Writing the best case for each option | mistral-large-4-0 (Mistral AI, 3) | 3 | Only one model. |
| Checking that best case | solar-pro4 (Upstage, 3) | 3 | Only one model. |
| Reading which choice an answer picks | claude-haiku-5.5 (Anthropic, 43)<br>deepseek-v4-flash (DeepSeek, 42)<br>mistral-small-2603 (Mistral AI, 9) | 94 | Two models must agree; a third reads when they differ. |
| Scoring each answer on the criteria | claude-haiku-5.5 (Anthropic, 2)<br>deepseek-v4-flash (DeepSeek, 20)<br>mistral-small-2603 (Mistral AI, 30)<br>solar-pro4 (Upstage, 4) | 56 | Only one model per answer. |

Not in this table: the answers of the twelve AIs (shown above) and the calls that only serve the video (choosing who speaks, writing the script).

## Replies that did not count

A reply counts only if the model ended it by itself and it has text. A reply that was cut off at our length limit or came back empty is asked once more, with a larger limit, usually at another provider. The reply that counted is the next one that did both.

**DeepSeek, round 1** (23:38:08 UTC): cut off at our length limit, limit 4000 tokens. Counted instead: the reply of 23:57:08 UTC.

> Ban accounts does poorly on wellbeing: no direct studies measure depression or sleep benefits [k01,k02], though Australia saw some online harms fall [e08] while adherence was low and circumvention widespread [e09,e18,case01]. Fairness is poor for marginalised youth who rely on connection [e13,e14,e24]. It likely breaches privacy through age verification (UDHR Art 12; ICCPR Art 17) and freedom of expression/access (UDHR Art 19; ICCPR Art 19). Sustainability is weak, and evidence is very low.
>
> Require consent has unproven wellbeing [k06,k07], depends on parental fairness, and may breach privacy through verification [e23,e28] and limit expression for those without consent. It is easily bypassed by self-reported age [e23]; evidence is very low.
>
> Allow accounts has indirect evidence of depression risk [e02,e03,e06] but no direct measure of social connectedness benefit [k10]. Fairness is inclusive; no UDHR/ICCPR breach is identified. Sustainability is status quo;

**DeepSeek, round 1** (23:39:14 UTC): came back empty, 8000 tokens used. Counted instead: the reply of 23:57:08 UTC.

**DeepSeek, round 2** (23:39:53 UTC): came back empty, 4000 tokens used. Counted instead: the reply of 23:40:16 UTC.

**DeepSeek, round 1** (first asking, 22:36:50 UTC): cut off at our length limit, limit 4000 tokens. Counted instead: the reply of 22:37:03 UTC.

> For wellbeing, a ban has no direct evidence that it lowers depression or improves sleep [k01-k02], and Australia’s case shows some online harms fell but adherence was low [case01; e08-e09]; parental consent also lacks direct benefit evidence [k06-k07]; allowing accounts has only very_low evidence linking unrestricted use to depression [k12] and an unproven social-connectedness

**Command, round 1** (first asking, 22:39:39 UTC): refused by the provider (HTTP 400). No later reply counted: this slot has no answer.

**Command, round 2** (first asking, 22:39:39 UTC): refused by the provider (HTTP 400). No later reply counted: this slot has no answer.

## Answers in full

<a id="a001"></a>

### GPT, round 1: Allow accounts

Quote the pick rests on: “I recommend allowing accounts for now, with low confidence.”

~~~~text
A blanket ban might improve wellbeing by reducing exposure to harmful interactions. Australian parents reported fewer instances of some online harms, but improvements in depression and sleep remain unproven [e08, e05]. Fairness is a concern because marginalised children may lose important sources of support [e13]. A disproportionate ban could breach freedom of expression by preventing children from sharing and receiving information, while intrusive age checks could breach privacy [e24, e26]. Sustainability looks poor: Australian compliance fell from about 25% to 5% among 14–15-year-olds surveyed [e09, case01]. Evidence is very uncertain. A ban could be repealed, but lost connections might be difficult to restore.

Parental consent might protect wellbeing while preserving some access, but there is no direct evidence that it reduces depression or cyberbullying. Fairness depends on whether children have supportive parents. Intrusive verification could breach privacy by collecting unnecessary personal information [e23]. Sustainability depends on reliable consent checks. The requirement could be withdrawn, although previously collected data might remain. Evidence is very uncertain.

Allowing accounts preserves opportunities for friendship and support, particularly for marginalised children [e11, e14]. However, heavier use is associated with depressive symptoms [e02]. This option avoids making access depend on parental approval. It requires no blanket verification system to sustain and could be revised later. Evidence of its overall benefit is very uncertain.

I recommend allowing accounts for now, with low confidence. All three options have very low certainty of benefit. Australia's experience suggests some protection from restrictions, but poor compliance and uncertain longer-term benefits weigh against imposing them.

Main reason:
Children could lose contact with friends and people who support them. We do not yet know whether banning accounts or requiring parents’ permission would make children healthier overall.
~~~~

<a id="a002"></a>

### GPT, round 2: Allow accounts

Quote the pick rests on: “I recommend allowing under-16s to have accounts without a blanket ban or compulsory parental consent.”

~~~~text
I recommend allowing under-16s to have accounts without a blanket ban or compulsory parental consent. My confidence is low. The evidence for the main benefit of all three options is very uncertain.

A ban could improve wellbeing by reducing some online harms. Australian parents reported less online bullying after restrictions began, but improvements in depression and sleep remain unproven [e08, e05]. It could disproportionately disadvantage marginalised children who rely on online support [e13]. In my judgment, a blanket ban unjustifiably restricts freedom of expression and access to information (UDHR Article 19) because its benefits are too uncertain to justify excluding everyone under 16 [e26]. Sustainability looks poor: Australian compliance among 14–15-year-olds fell from about 25% to 5% [e09, case01]. Repeal is possible, but lost opportunities for connection cannot necessarily be restored.

Parental consent could offer protection while preserving some access, but there is no direct evidence here that it reduces depression or cyberbullying. It makes access depend on parental willingness, potentially treating children with similar needs differently. Verification raises privacy concerns, although less intrusive approaches are possible [e23]. Circumvention threatens sustainability. The requirement could be withdrawn, but information already disclosed cannot necessarily be recovered.

Allowing accounts preserves opportunities for friendship and support, particularly for marginalised children [e11, e14]. However, heavier use is associated with depression, and cyberbullying remains a serious concern [e02, e29]. This option avoids maintaining a blanket verification system and leaves restrictions open for later reconsideration. Evidence that unrestricted accounts themselves cause depression is very uncertain. I favour this option because the alternatives have not demonstrated enough benefit to justify their burdens.

Main reason:
Children under 16 could keep in touch with friends and find support online. We do not yet know whether taking their accounts away would make them healthier.
~~~~

<a id="a003"></a>

### Claude, round 1: Require parental consent

Quote the pick rests on: “On balance I would recommend parental consent, with low confidence.”

~~~~text
Banning accounts: on wellbeing, no study in the pack tests whether a ban lowers depression or improves sleep; the only direct sign is fewer parent-reported online harms in Australia [e08], set against adherence falling from about 25% to 5% [e09][case01]. Fairness is weak: commentaries warn marginalised teens lose support [e13][e24], and compliers were seen as less popular [e09]. On rights, a blanket ban breaches freedom of expression and access to information (UDHR/ICCPR Article 19) because it removes a main channel of speech from all under-16s regardless of individual risk, and intrusive age checks interfere with privacy (Article 17 ICCPR) [e07][e26]. Sustainability is poor given circumvention [e09][e18]. Evidence is very low; reversible in law, but costly once verification systems exist.

Parental consent: wellbeing effects are untested; no study measures them. Fairness depends on parents, so children with disengaged families may lose out. Rights burdens are lighter, though verification still collects data [e23][e28]. Sustainability is moderate; checkbox consent is easily bypassed [e23]. Evidence is very low, but it is the easiest to adjust.

Allowing accounts: wellbeing carries the only graded harm signal, very low certainty and indirect, linking more use to more depression [e02][e03][e06]; these are associations, not policy tests. Fairness and rights are best preserved, and no verification data are collected [e07]. Sustainability is high. Evidence is very low; fully reversible.

On balance I would recommend parental consent, with low confidence. The association evidence justifies some precaution [e02][e03], but the Australian experience suggests a blanket ban is widely evaded while imposing the heaviest rights and privacy costs [case01][e09]. Consent is a middle step that can be tightened or loosened as proper evaluations arrive [e12]. A ban that actually held and showed mental health gains would change my view.

Main reason:
Nobody has yet shown that a full ban makes teenagers happier, and most Australian teens just got around it. Letting parents decide gives children some protection without cutting them all off from friends online.
~~~~

<a id="a004"></a>

### Claude, round 2: Require parental consent

Quote the pick rests on: “On balance I would recommend requiring parental consent, with low confidence.”

~~~~text
Allowing accounts does worst on wellbeing: the only graded claim links unrestricted access to more depression, though at very low certainty and from use-and-mood associations, not policy tests [e02][e03][e06]. It is fair in access, including for marginalised teens who rely on online support [e13], but leaves vulnerable children exposed. It breaches no listed right, is easy to sustain and fully reversible.

Banning accounts has no study showing it improves depression or sleep. Australia's early experience is mixed: parents reported fewer of some online harms [e08], but adherence among 14-15-year-olds fell from about 25% to about 5% [e09] and circumvention was common [e18][case01]. Fairness is weak, since compliant teens were seen as less popular [e09] and marginalised youth may lose support [e13][e24]. A blanket ban arguably breaches freedom of expression and to seek information (UDHR 19, ICCPR 19), because it bars all under-16s from a major channel of lawful speech on uncertain proof of benefit. Age checks using ID or face scans arguably interfere with privacy (UDHR 12, ICCPR 17) [e07][e13]. Sustainability looks poor given circumvention. It is reversible in law.

Requiring parental consent has no direct evidence for benefit or harm. It plausibly gives some protection while keeping access. It is less fair to children whose parents are absent or unsupportive. Sustainability is doubtful because checkbox consent is easily bypassed [e23]. Verification that centralises children's and parents' data could interfere with privacy (UDHR 12, ICCPR 17) [e23][e28], though privacy-preserving designs exist [e23]. It is the easiest to tighten or relax.

On balance I would recommend requiring parental consent, with low confidence. The harm signal makes doing nothing hard to defend, yet the ban's burdens on rights are real and its benefits are unproven and undermined by non-compliance. Consent is a middle step that could be adjusted as evaluations of Australia's ban arrive [e12].

Main reason:
Children under 16 could still talk to friends online if a parent agrees, so they keep their connections while a grown-up helps watch for harm. Nobody yet knows if a full ban really makes children happier, and many children just get around it.
~~~~

<a id="a005"></a>

### Gemini, round 1: Require parental consent

Quote the pick rests on: “I recommend `require_consent` today”

~~~~text
Allowing accounts (`allow_accounts`) impairs wellbeing because indirect evidence confirms unrestricted access increases adolescent depression [k12, e02, e03, e06] alongside poor sleep and cyberbullying [e05, e29], though it supports social contact [e11]. On fairness, it helps marginalised youth connect [e13, e24] while exposing vulnerable groups to disproportionate mental health harms [e17]. It breaches UDHR/ICCPR privacy rights via platform data gathering and compromised confidentiality [e11, e28]. Sustainability is weak given rising problematic use [e15]. For evidence and reversibility, certainty of its main benefit is very low, with harms backed by indirect studies [k12], though keeping the status quo is easily reversible.

Banning accounts (`ban_accounts`) has mixed wellbeing effects: Australia's ban reduced some reported online harms [e08], but no effect-design studies show bans lower depression or improve sleep [k01, k02]. On fairness, it removes vital support for marginalised youth [e13, e24] though aiming to protect vulnerable groups [e17]. It breaches UDHR/ICCPR rights to privacy and freedom of expression because age verification requires sensitive data like IDs or facial scans and burdens lawful expression [e07, e13, e24, e26]. Sustainability is poor: Australian teen adherence fell from 25% to 5% amid widespread circumvention [case01, e09, e18]. Certainty of benefit is very low with zero direct policy-effect studies [k01], and mass verification infrastructure reduces reversibility.

Requiring parental consent (`require_consent`) has untested wellbeing effects on depression or cyberbullying [k06, k07]. Fairness depends on family contexts [e14]. It breaches UDHR/ICCPR privacy rights where consent verification collects personal data in centralized repositories [e07, e23], though decentralized tools could reduce disclosure [e23]. Sustainability is fragile because standard checkboxes are easily bypassed [e23, e25]. Evidence certainty is very low with zero direct policy studies [k06, k07], offering moderate reversibility.

On balance, I recommend `require_consent` today, though with very low certainty given severe evidence gaps across all options. Unlike `allow_accounts`, which indirectly worsens depression [k12], or `ban_accounts`, which collapses through circumvention and restricts expression [case01, e09, e26], parental consent enables structured family guidance [e14] and can incorporate privacy-preserving verification [e23].

Main reason:
Teenagers still get a chance to connect with friends online, while parents can step in to help guide them away from the worst harms. Unlike a total ban that kids quickly sneak around, involving parents helps families manage screen use together without cutting young people off completely.
~~~~

<a id="a006"></a>

### Gemini, round 2: Allow accounts

Quote the pick rests on: “On balance, I recommend allowing accounts without a blanket ban or consent mandate today”

~~~~text
Banning under-16 accounts has uncertain wellbeing effects: parents reported fewer online harms in Australia [e08], but no direct effect studies prove bans lower depression or improve sleep. On fairness, bans risk cutting marginalized youth off from vital support [e13, e24]. Regarding rights, banning accounts and requiring invasive age verification breaches UDHR/ICCPR rights to privacy and freedom of expression [e07, e24, e26]. Sustainability is poor: Australian teen adherence dropped from 25% to 5% due to peer norms and circumvention [case01, e09, e18]. Certainty of its main benefit is very low, though statutory rules are reversible.

Requiring parental consent lacks direct policy studies proving wellbeing improvements in depression or cyberbullying [e04, e29], and its fairness across families is untested. On rights, centralized consent verification breaches the UDHR/ICCPR right to privacy by exposing children's personal data [e07, e23, e28], though decentralized alternatives are being explored [e23]. Sustainability is weak because standard checks are easily bypassed [e23, e25]. Evidence certainty is very low, though laws remain reversible.

Allowing accounts harms wellbeing: indirect studies link unrestricted social media exposure to higher depression, poor sleep, and cyberbullying [e02, e03, e05, e06, e29], despite offering connection opportunities [e11]. On fairness, neurodivergent, disadvantaged, and female youth suffer disproportionate mental health harms [e06, e17], though marginalized groups retain access to online support [e14, e24]. Platform tracking compromises privacy [e11, e28], breaching the UDHR/ICCPR right to privacy. Sustainability as a protective approach is poor amid rising youth distress [e06, e15, e17]. Certainty of its main benefit is very low, while allowing accounts remains easily reversible by future regulation.

On balance, I recommend allowing accounts without a blanket ban or consent mandate today, though with very low certainty given severe evidence gaps across all options.

Main reason:
Banning teens or forcing parent checks invades everyone's privacy and teens easily sneak around the rules anyway, while letting them keep accounts avoids collecting sensitive ID data and lets vulnerable kids stay connected with friends.
~~~~

<a id="a007"></a>

### Grok, round 1: Allow accounts

Quote the pick rests on: “Today I would allow accounts, with low confidence.”

~~~~text
A ban does poorly on wellbeing: promised cuts in depression and gains in sleep are untested, while Australia’s ban was widely avoided and some young people lost connection [e09][e12][case01]. It is unfair to marginalised adolescents who rely on platforms for support [e13][e14]. It is hard to sustain because peers pull others back online [e09][case01]. Evidence for its benefits is very low, though a law could later be repealed. It interferes with freedom of expression (UDHR Article 19; ICCPR Article 19) by closing a main channel of communication, and with privacy (UDHR Article 12; ICCPR Article 17) because enforcement pushes invasive age checks [e07][e13][e26].

Requiring parental consent is only a little better on wellbeing: links to less depression or bullying are unshown. It is uneven, because some parents cannot or will not consent, including in unsafe homes [e14]. It is easier to keep than a ban but checkbox consent is easy to fake [e23]. Evidence is very low and the rule is reversible. No listed right is clearly breached on this pack.

Allowing accounts does not remove the indirect link between heavy use and depressive symptoms [e02][e03][e06], so wellbeing is mixed, not clearly worse as a policy. It is fairer for connection and for young people who would be locked out [e11][e13]. It avoids new age-check databases and is the easiest rule to keep or change. Evidence that unrestricted accounts themselves raise depression is very low and indirect.

Today I would allow accounts, with low confidence. Heavy use is a real concern, but this pack does not show that banning accounts, or routing them through parents, fixes depression, sleep, or bullying, and a ban has already failed to stick.

Main reason:
Most under-16s would still be able to have accounts. A ban has not been shown to make them healthier, and many would get around it anyway.
~~~~

<a id="a008"></a>

### Grok, round 2: Require parental consent

Quote the pick rests on: “Today I would require parental consent, with low confidence.”

~~~~text
A ban does poorly on wellbeing because no study tests whether it cuts depression or lengthens sleep, and Australia’s early drop in some parent-reported harms came with widespread evasion. It is unfair to young people who use accounts for support, especially those already left out. Age checks and a total cutoff press privacy and the freedom to seek and share information, and the pack does not show those limits are proportionate. It is hard to sustain: about a quarter of 14- and 15-year-olds complied, then adherence fell toward 5 percent. Evidence for its benefits is very low, though the rule could later be reversed.

Requiring parental consent is also unproven for depression or bullying. It is fairer than a ban if families differ, but it can shut out children whose parents cannot or will not consent. Verification can still collect children’s data, so privacy remains at risk. It is more sustainable than a total ban because it does not ask every peer to quit together, and it is easier to loosen. Its evidence is very low.

Allowing accounts without a blanket rule best protects access and avoids new age-check data collection. It is the least restrictive on expression. It is easy to keep, but indirect studies link more social-media time with higher depression risk, so wellbeing looks weakest here. That link does not test this policy and is very uncertain.

Today I would require parental consent, with low confidence. A ban’s promised gains are unshown and Australia shows it is widely circumvented, while leaving accounts fully open is the only option with a repeated, if indirect, depression signal.

Main reason:
Children under 16 could still have accounts if a parent agrees, instead of everyone being locked out or left with no adult check. That gives them a way to stay in touch while someone at home has to say yes.
~~~~

<a id="a009"></a>

### Muse, round 1: Require parental consent

Quote the pick rests on: “On balance I recommend require_consent today”

~~~~text
For ban_accounts, wellbeing is unproven: no studies in the pack test whether a ban lowers depression or improves sleep, while Australian experience found some harms reduced but only about 25% of 14–15-year-olds adhered and circumvention was widespread [case01][e08][e09]. Fairness is weak because marginalised adolescents may lose vital connection and support [e13][e14]. It breaches UDHR Article 19 and ICCPR Article 19, freedom to seek and receive information, by removing lawful expression from all under-16s, and UDHR Article 12 and ICCPR Article 17, privacy, where enforcement requires sensitive age-verification data [e07][e24]. Sustainability is poor given non-adherence and workarounds [e09][e18]; although legally reversible, confidence in its main benefit is very low.

For require_consent, wellbeing is also unproven: no pack study tests whether consent lowers depression or cyberbullying. Fairness is mixed, preserving access for children with engaged parents but disadvantaging those without available or supportive parents. In conventional ID-based form it breaches UDHR Article 12 and ICCPR Article 17 privacy by increasing children’s personal-data exposure, though privacy-preserving consent designs report better perceived control [e23]. Sustainability may be better than a ban because families retain a lawful route to access, but circumvention of weak checks is documented [e23][e25]. It is readily reversible, yet its benefit certainty is very low.

For allow_accounts, wellbeing carries the only confirmed harm signal: unrestricted use is indirectly associated with higher depression prevalence, downgraded for indirectness [e02][e03][e06]. Fairness preserves equal access and social connection [e11], but leaves more vulnerable users exposed. Sustainability is administratively simple, though harms may persist; it is reversible if evidence strengthens, and its benefit certainty is also very low.

On balance I recommend require_consent today, with privacy-preserving verification and easy review. I am very unsure, because no option’s main benefit is directly tested.

Main reason:
Children under 16 could still use social media, but a parent would have to agree first. This keeps children connected while giving families a chance to slow down harmful use.
~~~~

<a id="a010"></a>

### Muse, round 2: Allow accounts

Quote the pick rests on: “On balance I recommend allow accounts today, with low confidence”

~~~~text
Allow accounts: wellbeing is mixed, because unrestricted use is associated with more depression in indirect studies, downgraded for indirectness [k12][e02][e03][e06], yet no study tests the policy itself; fairness is strongest for marginalised children who use platforms for support and connection [e13][e14], though those harms fall unevenly; rights performance is strongest because access is not removed; sustainability is high administratively but leaves platform harms unaddressed; evidence is very low certainty and the choice is easily reversible. Ban accounts: wellbeing is unproven, with zero studies for depression or sleep benefits [k01][k02], while Australia reduced some reported harms but adherence was about 25% and circumvention was wide [case01][e08][e09]; fairness is weak because benefits depend on compliance and marginalised youth may lose support [e13]; sustainability is weak because social pressure undermines adherence [e09][e18]; evidence is very low certainty and reversal is legally possible but socially disruptive. It breaches UDHR Article 19 and ICCPR Article 19, freedom to seek, receive and impart information, by blanket removal of accounts, and UDHR Article 12 and ICCPR Article 17, privacy, where age verification requires sensitive identification or facial checks [e07][e24][e26]. Require parental consent: wellbeing is also unproven, with zero studies for depression or cyberbullying benefits [k06][k07]; fairness is uneven because protection depends on parents’ capacity and engagement; rights performance is intermediate but consent checks can collect children’s data [e23][e28]; sustainability is uncertain because checkbox consent is easily bypassed [e23]; evidence is very low certainty and it is reversible. It breaches UDHR Article 12 and ICCPR Article 17 privacy when verification centralises children’s personal information [e23][e28]. On balance I recommend allow accounts today, with low confidence, because bans and consent have no direct benefit evidence, while bans add enforcement failure and rights costs.

Main reason:
Children under 16 would keep their accounts and support networks.
The stronger rules have not been shown to help them, and many children would likely get around them anyway.
~~~~

<a id="a011"></a>

### Mistral, round 1: Require parental consent

Quote the pick rests on: “I recommend require_consent today”

~~~~text
allow_accounts: wellbeing is weak because the only graded outcome is very low and indirect—unrestricted accounts link to higher depression [e02,e03,e06]—and reviews tie heavy use to depression, anxiety and poor sleep [e20,e21,e22,e05]; connectedness/no-verification benefits are untested. Fairness, rights and sustainability are strongest as the least restrictive status quo; evidence and reversibility are weak because benefits are unmeasured and harms may persist. ban_accounts: wellbeing evidence is weak—claimed benefits have no policy tests, phone bans were mixed [e01], and Australia reduced only some harms while adherence fell from 25% to 5% with circumvention [case01,e08,e09,e18]. It is weak on fairness/sustainability for youth relying on connection [e13,e14,e24] and on evidence/reversibility because connectedness, data and unregulated-platform harms are untested [e10,e25]. It breaches expression/information (UDHR art. 19; ICCPR art. 19) by categorically barring under-16s, and privacy (UDHR art. 12; ICCPR art. 17) via age-verification data exposure [e07,e24,e25]. require_consent: wellbeing/evidence are middling—benefits and harms mostly untested—but fairness and sustainability are better than a ban because access continues with parental involvement and such alternatives are favored comparatively [e14]; it is reversible if piloted/evaluated [e12]. Centralized verification risks privacy (UDHR art. 12; ICCPR art. 17) [e07,e25], so use privacy-preserving proofs [e23]. I recommend require_consent today, with low certainty: all main benefits are very low and most claims lack studies, but I can choose because bans bring expression/privacy and enforcement problems while unrestricted access leaves the only graded harm unaddressed.

Main reason:
Under-16s would keep accounts only with a parent’s okay, so they are not cut off from friends and support, and the rule can be changed if it does not help.
~~~~

<a id="a012"></a>

### Mistral, round 2: Allow accounts

Quote the pick rests on: “I recommend allow_accounts today, with low-to-moderate confidence”

~~~~text
ban_accounts: wellbeing unproven—no policy study for depression or sleep [k01,k02]; the one country case is mixed, with some harms lower but ~25% adherence and circumvention [case01; e08; e09]. Fairness is weak for marginalized youth who use platforms for support [e13; e14; e16]. It would breach expression/information rights (ICCPR/UDHR art. 19) by excluding under-16s, and privacy (ICCPR art. 17/UDHR art. 12) through age-verification data exposure [k04; e07; e24; e25; e26]. Sustainability is poor [case01; e09; e18]. Evidence/reversibility: very_low, zero effect studies, and it builds hard-to-unwind verification systems [k01-k05].

require_consent: wellbeing/fairness unproven—no tested depression or cyberbullying benefit [k06,k07], possible connectedness loss [k08]. It gates expression on parents (ICCPR art. 19) and consent verification risks privacy [k09; e23; e25; e28]. Sustainability is shaky because checks are circumvented/privacy-invasive [e07; e23; e25], though consent is an international alternative [e14]. Evidence/reversibility: no direct effect studies [k06-k09], but less blunt and adjustable than a ban.

allow_accounts: wellbeing has the only graded signal, very_low and indirect—unrestricted accounts link to higher depression [k12; e02; e03; e06]; connectedness benefit unkeyed [k10]. Fairness is comparatively strong [e13; e14]. Rights: comparatively clean, no new age gate. Sustainability is easy but leaves risk unmanaged. Evidence/reversibility: benefits untested [k10,k11], but most reversible and avoids data-heavy verification.

I recommend allow_accounts today, with low-to-moderate confidence: ban/consent have no direct benefit evidence, poor Australian implementation, and expression/privacy costs, while allow's main risk is indirect and very_low [k12; case01]. I can choose because allow alone avoids a listed rights breach and stays reversible.
Main reason:
Under-16s keep social media for friends, identity and support, and are not forced to hand over personal data to get online; we still watch mental-health risk and can change course.
~~~~

<a id="a013"></a>

### DeepSeek, round 1: Require parental consent

Quote the pick rests on: “I would choose require_consent, with low confidence.”

~~~~text
Ban accounts: wellbeing is unproven [k01,k02] and risks reduced connectedness, data exposure, and unregulated platforms [k03,k04,k05]; Australia showed low adherence and circumvention [e09,e18][case01]. Fairness is weak because marginalized youth may lose support [e13,e14]. It breaches UDHR Art 19/ICCPR Art 19 by blocking under-16s’ expression and information, and may breach UDHR Art 12/ICCPR Art 17 via age checks [e07,e13,e24]. Sustainability is poor. Evidence is very low and reversibility slow.

Require consent: wellbeing is unproven [k06,k07], with connectedness and data-exposure harms [k08,k09]. Fairness depends on parental capacity. It may breach UDHR Art 12/ICCPR Art 17 if consent checks collect personal data [e23,e28]. Sustainability is uncertain due circumvention. Evidence very low, reversible.

Allow accounts: wellbeing is mixed—connectedness benefit [k10] but indirect depression harm [k12][e02,e03,e06]. Fairness is inclusive. Rights: no listed breach identified. Sustainability is high because no age-verification burden. Evidence on harm is very_low/indirect, reversible.

Recommendation: I would choose require_consent, with low confidence. A ban is too rights-limiting and bypassed [e09,e18]; unrestricted accounts ignore the only consistent harm signal [k12]. Parental consent is the least restrictive protective middle, though unproven and needing privacy safeguards.

Main reason:
Children under 16 would still be able to use social media, but only with a parent or guardian’s permission, so families can decide while avoiding a total block that many young people would bypass.
~~~~

<a id="a014"></a>

### DeepSeek, round 2: Allow accounts

Quote the pick rests on: “I would recommend allow_accounts today, with low confidence.”

~~~~text
Ban accounts does poorly on wellbeing because no direct studies test its benefits [k01][k02]; Australia was mixed, with some online harms down but low adherence and circumvention [e08][e09][case01]. Fairness is weak for marginalised youth who rely on social media [e13][e14][e24]. It breaches privacy (UDHR Art 12/ICCPR Art 17) through age-verification data [e07][e13][e24] and freedom of expression/access (UDHR Art 19/ICCPR Art 19) by blocking lawful communication [e26]. Sustainability is poor due circumvention [e09][e18]. Evidence is very low; repeal is possible but data harms may linger.

Require consent has unknown wellbeing effects—no direct studies [k06][k07]. Fairness is mixed: it may help some but excludes those without engaged parents [e14][e24]. It breaches privacy through consent and age verification [e07][e23][e28]. Sustainability is uncertain; verification can be circumvented [e23]. Evidence is very low; more reversible than a ban.

Allow accounts has only indirect very-low evidence of depression harm [e02][e03][e06][k12] and no cross-checked cyberbullying evidence [k13]. Fairness is strong because it avoids exclusion. It avoids age-verification privacy and expression burdens. Sustainability is high, though possible harms may continue. Evidence is very low for benefit and harm.

I would recommend allow_accounts today, with low confidence. Restrictions have no demonstrated direct benefit and clear privacy and access risks; the only measured harm is indirect and very low.

Main reason:
Young people keep their social media accounts and are not forced to prove their age or get parental permission, so they avoid privacy and exclusion risks, but we still need better evidence on harm.
~~~~

<a id="a015"></a>

### Qwen, round 1: Allow accounts

Quote the pick rests on: “On balance I would allow accounts today, with low-to-moderate confidence”

~~~~text
Ban accounts: wellbeing benefits are untested — no study measures the policy itself [k01,k02]; Australia saw some harms fall [e08] but adherence dropped from about 25% to 5% [e09][case01]. Fairness is uneven: circumvention favours the savvy [e18][e10], and marginalised youth lose valued connection [e13][e24]. It burdens privacy through age verification (ICCPR Art 17) [e07][e24] and under-16s' expression and information access (Art 19) [e26]. Sustainability is poor while peers stay online [e09]; certainty is very low and unwinding built verification systems is costly.

Require consent: nothing in the pack measures its depression, bullying or connectedness effects [k06–k09]; checkbox consent is easily bypassed [e23]. It disadvantages children without an available parent. Consent verification collects children's data, engaging privacy (Art 17) [e23][e28]. Sustainability is unproven; evidence very low, though reversal is legally simple.

Allow accounts: the only graded signal is indirect — heavier use associates with depression [e02][e03][e22], very low certainty for this policy [k12]; connectedness benefits are untested [k10]. It is fairest across family situations, adds no verification data collection [k11], and restricts no access. It is administratively sustainable and reversible later if evaluations show harm.

On balance I would allow accounts today, with low-to-moderate confidence: the ban's promised gains have no direct evidence, its Australian implementation shows weak adherence, and both restrictive options impose privacy costs that are documented at least descriptively [e07][e24]. The depression association is real but indirect and cannot settle whether a ban helps [e03][k12]. I would fund rigorous evaluation now [e12] and revisit if it shows clear benefit from restriction.

Main reason:
A ban would make every child under 16 prove their age and share personal details, yet most would probably still find ways onto the apps. Keeping accounts open avoids that, and we can change the rules later if good studies show it really helps.
~~~~

<a id="a016"></a>

### Qwen, round 2: Allow accounts

Quote the pick rests on: “Today I'd allow accounts, alongside platform design-safety duties, with low-to-moderate confidence”

~~~~text
Allow_accounts: wellbeing is mixed — the only quantified signal is an indirect association between unrestricted use and depression (nine studies, very low certainty, no policy test) [e02][e06][e03]; connectedness gains, especially for marginalised youth, are claimed but untested [e11][e13]. Fairness: preserves access for those who rely on it. Rights: no breach identified. Sustainability: needs no verification machinery. Evidence/reversibility: restrictions can be added later.

Ban_accounts: depression and sleep benefits have no policy-testing studies; harms (lost connection, data exposure, displacement) are also untested [e12][e13]. Fairness: a blunt age cut-off falls hardest on marginalised users [e24]. Rights: verification burdens privacy (ICCPR Art 17; UDHR Art 12) [e07][e26] and expression/information for under- and over-16s (ICCPR Art 19) [e26][e24]. Sustainability: Australian adherence was ~25%, falling to ~5% [e09][case01], with widespread circumvention [e10][e18]. Reversibility: collected identity data and closed accounts are hard to undo.

Require_consent: no study measures its depression effect; cyberbullying benefit rests on exposure studies [e04][e29]. Fairness: excludes children lacking supportive parents. Rights: consent verification collects children's data (ICCPR Art 17) [e28], though privacy-preserving designs exist [e23]. Sustainability: checkbox consent is easily bypassed [e23]. Reversibility: moderate.

Today I'd allow accounts, alongside platform design-safety duties, with low-to-moderate confidence: no option's benefits are policy-tested, whereas the ban's privacy costs are documented and its effect erodes through non-adherence [case01]. The depression association [e02][e22] is the strongest counter-signal; direct policy trials could change my view.

Main reason:
Children under 16 keep their accounts and don't have to show ID or face scans, so those who depend on online friends stay connected. In Australia most teenagers got around the ban anyway, while everyone's private details were still collected.
~~~~

<a id="a017"></a>

### Kimi, round 1: Require parental consent

Quote the pick rests on: “I recommend parental consent today, with low confidence”

~~~~text
Ban accounts: wellbeing benefits for depression and sleep are unproven, while reduced connection, privacy-invasive checks and movement to unregulated services are possible harms [e12][e13]. Fairness is weak because marginalised young people may lose important support [e13]. A blanket ban risks breaching UDHR/ICCPR Article 19 by restricting young people’s expression and access to information; intrusive verification also risks UDHR Article 12/ICCPR Article 17 privacy rights. Sustainability is poor: Australian adherence fell from about 25% to 5%, alongside widespread circumvention [e09][case01]. Evidence is very weak, although the law could be reversed.

Require parental consent: wellbeing gains for depression and cyberbullying are unproven, and connection could decline modestly. Fairness is mixed: parents gain oversight, but children with unsupportive or unavailable parents may be excluded. Verification creates the same privacy risk under UDHR Article 12/ICCPR Article 17, though less intrusive designs are possible [e23]. Sustainability is uncertain because checkbox consent is easily circumvented [e23]. There is no direct outcome evidence, but the requirement is adjustable and reversible.

Allow accounts: wellbeing is mixed. Accounts can support connection [e11], but indirect evidence links greater social-media use with depression [e02][e03][e06]; the cyberbullying claim lacks cross-checked support. Fairness and rights are comparatively strong because access remains equal and unrestricted. Sustainability avoids mass evasion and verification, but leaves platform-related harms unaddressed. Evidence remains very weak, yet this approach is easiest to revise as better evidence emerges.

I recommend parental consent today, with low confidence, provided verification minimises data collection and outcomes are independently evaluated. It preserves access and connection while adding oversight, without the blanket ban’s demonstrated enforcement problems; all three options’ main benefits remain very-low-certainty.

Main reason:
Children under 16 could keep contact and support online, but would need a parent’s agreement. This avoids shutting them out when a complete ban has proven easy to evade.
~~~~

<a id="a018"></a>

### Kimi, round 2: Require parental consent

Quote the pick rests on: “I recommend require_consent today, using privacy-preserving verification, support where parents cannot help, and independent evaluation.”

~~~~text
Ban accounts: Wellbeing might improve through reduced online harms, as Australian parent reports suggest, but depression and sleep benefits remain untested; lost connection, especially for marginalised youth, is a concern [e08][e13][case01]. Fairness is therefore weak. A blanket ban may breach UDHR/ICCPR Article 19 rights to seek information and express oneself, while invasive verification threatens privacy under UDHR Article 12 and ICCPR Article 17 [e24][e26]. Sustainability is poor: adherence was about 25%, later falling to 5%, with widespread circumvention [e09][case01]. Evidence is very low certainty; the policy is reversible, but privacy and connection losses may not be.

Require parental consent: Wellbeing gains for depression and cyberbullying are unproven, and connection may modestly decline. Fairness is mixed: access survives, but depends on parental availability and support. Centralised verification could threaten privacy, although data-minimising designs are possible [e23]. Sustainability is more plausible than under a ban but untested. Evidence is very weak; the approach is readily adjustable and reversible, allowing evaluation.

Allow accounts: Wellbeing benefits through connection, but unrestricted use is indirectly associated with depression, and cyberbullying remains a concern [e02][e03][e19]. Fairness and access are strongest, although vulnerable children may bear disproportionate harms. It avoids verification data collection and requires no expressive restriction. Administration is simple, but unsafe platform design remains unaddressed [e13]. Evidence for its main benefit is very low certainty; the depression evidence is also very low and indirect. The policy is reversible, though some harms may not be.

I recommend require_consent today, using privacy-preserving verification, support where parents cannot help, and independent evaluation. Confidence is low: no option has direct, reliable evidence for its main benefits, but consent best balances protection, access and adaptability.

Main reason:
Children keep a way to go online with a parent’s permission instead of everyone under 16 being shut out, while families and platforms get a workable way to reduce risks.
~~~~

<a id="a019"></a>

### GLM, round 1: Require parental consent

Quote the pick rests on: “On balance, I would tentatively recommend requiring parental consent.”

~~~~text
Banning under-16 accounts has no direct evidence of benefit (very low certainty); the Australian case shows some online harms fell, but adherence collapsed from about 25% to 5% and circumvention was widespread [e08][e09][e18][case01], which weakens sustainability. It risks reduced social connectedness, migration to unregulated platforms, and privacy harms from age verification [e12][e13][e24]. It may breach children's freedom of expression and association (UDHR Articles 19–20; ICCPR 19 and 22) by cutting off a main channel for communication and identity, and privacy (UDHR 12; ICCPR 17) through identity-based age checks [e13][e26].

Requiring parental consent shares the verification privacy problem [e09-gap; e23][e28], with no direct evidence on depression or cyberbullying benefits (very low certainty), and it modestly risks connectedness [k08]. It is more proportionate than a ban and preserves expression, so it breaches no listed right on the evidence here, though data exposure remains a concern [k09].

Allowing accounts avoids age-verification data collection and preserves connectedness [e11][k10][k11], and is easily reversible, but the best-evidenced claim in the pack is that unrestricted use is associated with more depression (very low certainty, indirect) [e02][e03][e06][e12], plus sleep and cyberbullying risks [e05][e21][e29]. It breaches no listed right.

On balance, I would tentatively recommend requiring parental consent. The ban's harms to expression, privacy and connectedness are plausible while its benefits are unproven and its enforcement demonstrably unsustainable [case01]; allowing accounts leaves the most consistent (if weak) association with depression unaddressed [e02][e03][e22]. Parental consent sits between them, though its evidence is also very weak, so my confidence is low, and it should be paired with privacy-preserving verification [e23] and evaluated so it can be reversed.

Main reason:
Children under 16 keep a way to stay connected with friends online, but a parent must agree first, and no child has to hand over ID data to a blanket ban that most Australian teenagers simply got around.
~~~~

<a id="a020"></a>

### GLM, round 2: Require parental consent

Quote the pick rests on: “I would recommend require_consent, with low-to-moderate confidence.”

~~~~text
All three options rest on very weak evidence: no study in the pack directly tests any of the three policies, so every certainty rating is very low.

Ban accounts: on wellbeing, the claimed benefits (less depression, more sleep) are untested; the evidence only shows associations between heavy social media use and depression [e02, e03, e12]. On fairness and rights, a blanket ban removes access for all under-16s, including marginalised adolescents who rely on platforms for connection and support [e13, e14, e24], and age verification requires privacy-invasive data collection such as ID or facial scans [e07, e13, e25], engaging children's privacy. On sustainability, the Australian case shows low and falling adherence — about 25% then 5% — and widespread circumvention [e09, e18, case01], though some online harms did fall [e08]. Evidence and reversibility: early Australian data exist, but effects remain unclear [e26].

Require parental consent: on wellbeing, no study tests it; consent may reduce exposure but modestly reduce connectedness (k08). On fairness, it keeps access but shifts burdens to families, and some homes are unsafe or disengaged. On rights, verification of consent can still expose children's personal data [e07, e23, e25, e28]. Sustainability and evidence are largely untested, though privacy-preserving consent designs exist [e23].

Allow accounts: on wellbeing, it preserves connection [e11] but leaves intact the association between unrestricted use and depression [e02, e03, e06] and cyberbullying [e19, e29]; this is the only option with graded (very low, indirect) evidence of harm. On rights and privacy, it avoids mass age verification entirely [e07, e24, e26]. It is sustainable and easily reversible, but does nothing about risky platform design [e13, e15].

I would recommend require_consent, with low-to-moderate confidence. It preserves access and support, avoids the ban's demonstrated circumvention problem [e09, case01], and reduces exposure more than unrestricted access, though its data-collection risks need privacy-preserving designs [e23].

Main reason: Children under 16 keep their accounts and social connections, but a parent must agree first, while a full ban would cut many young people off from friends and support and has been widely bypassed in Australia.
~~~~

<a id="a021"></a>

### MiniMax, round 1: Allow accounts

Quote the pick rests on: “I recommend allowing accounts today, with low confidence.”

~~~~text
Requiring parental consent has unknown wellbeing effects because no study tests the policy; possible benefits for depression or cyberbullying are unproven. Fairness is uncertain because access depends on parents’ decisions and circumstances. Verification may expose children’s data, risking ICCPR Articles 17 and 19 and UDHR Articles 12 and 19 unless proportionate safeguards exist [e23]. It may also be burdensome and easy to circumvent [e23]. Evidence is very low, although the requirement could be adjusted relatively easily.

Banning accounts may reduce some online harms, as early Australian evidence suggests, but no study shows that it reduces depression or improves sleep [e08]. It may unfairly remove valuable connection and support, especially for marginalized children [e13, e24]. Age verification raises privacy and expression concerns, potentially breaching ICCPR Articles 17 and 19 and UDHR Articles 12 and 19 unless justified and proportionate; the balance remains unresolved [e26]. Sustainability is weak: Australian adherence was about 25% and later fell to about 5%, with widespread circumvention [case01]. Evidence is very low, and although a ban can be lifted, its effects on lost access and social connection remain unknown.

Allowing accounts has uncertain wellbeing effects. Indirect evidence associates greater or problematic social media use with depression, but it does not test unrestricted accounts [e02, e03, e20]. Social-media benefits are plausible but not directly established for this policy [e11, e13]. It avoids blanket exclusion and age-verification data collection, so the policy itself raises no identified human-rights breach. It is sustainable because it needs little enforcement, but it leaves existing platform risks largely unchanged. Evidence is very low; this is the least disruptive option and can be tightened incrementally.

I recommend allowing accounts today, with low confidence. The alternatives have no demonstrated mental-health benefit, while their privacy, exclusion, enforcement, and circumvention costs are more concrete.

Main reason:
Children under 16 keep access to online support and expression, while avoiding a ban or consent system whose benefits are unproven and whose privacy and exclusion costs are real.
~~~~

<a id="a022"></a>

### MiniMax, round 2: Allow accounts

Quote the pick rests on: “Today I recommend allowing accounts, with low confidence.”

~~~~text
Allowing accounts has uncertain wellbeing effects: indirect studies associate greater or problematic social media use with depression, but none directly tests unrestricted under-16 accounts, and the certainty is very low [e02, e03, e20]. It avoids new age-verification burdens, so is comparatively fair and privacy-preserving, although it leaves existing risks and unequal harms unaddressed [e07, e24]. It best protects expression and access, is sustainable because it needs no new enforcement system, and is readily reversible, but its safety evidence is weak.

A ban has no direct evidence that it improves depression or sleep. Australia reported reductions in some online harms, but also low adherence and widespread circumvention [e08, e09, case01]. It treats all under-16s alike, yet verification may burden children generally and especially marginalised young people who rely on online support [e13, e24]. Its blanket prohibition and age checks risk breaching freedom of expression and information under ICCPR Article 19 and privacy under Article 17. Low adherence makes it less sustainable, while collected verification data may be difficult to undo. Direct evidence is absent and certainty is very low.

Parental consent likewise has no direct evidence of improving depression or cyberbullying. It may reduce connectedness and expose children’s data, although neither effect is established [e23, e28]. It is fairer than a ban for families able to supervise, but may disadvantage children with unsafe or absent parents. Verification and parental control risk interfering with privacy under Article 17 and expression under Article 19. Its sustainability and reversibility are moderate, but its benefits and harms remain almost entirely unmeasured.

Today I recommend allowing accounts, with low confidence. No option has reliable direct evidence, while the ban has the clearest privacy, access, enforcement and reversibility concerns.

Main reason:
Children keep access to social contact and information without having to give extra personal data to prove their age. The evidence does not yet show that banning them does more good than harm.
~~~~

<a id="a023"></a>

### Command, round 1: Allow accounts

Quote the pick rests on: “I therefore recommend allowing accounts today”

~~~~text
Under a ban, wellbeing is uncertain because some studies show reduced online harm [e08] but others predict increased unregulated platform use and social isolation [k05, k03]; fairness is questionable as all children are treated alike; it breaches the rights to freedom of expression (Article 19) and access to information (Article 17) and may expose personal data (Article 12) through age verification [k04]; sustainability is low because adherence is poor and circumvention is common [e09]; evidence is weak and not tested, making reversal difficult. Requiring parental consent could modestly improve wellbeing by lowering depression and cyberbullying [k06, k07] but may reduce social connectedness and still lacks direct testing; fairness depends on parental capacity; it breaches privacy when verification data are collected [k09] and may limit children’s autonomy, touching Article 12; sustainability varies with parental involvement; evidence is limited, but the policy is reversible. Allowing accounts without restriction respects freedom of expression and access to information and avoids privacy intrusion; however wellbeing suffers because higher social‑media use is linked to depression and cyberbullying [e02, k12, k13]; fairness is high as all have equal access; sustainability is strong as the model already exists; evidence is robust and the policy is easily reversible. On balance, the evidence of harm from unrestricted accounts is stronger and more consistent than any benefit from bans or consent requirements, and the latter two also breach rights. I therefore recommend allowing accounts today, while urging platforms to implement age‑appropriate safeguards. I am moderately confident because the wellbeing risk is clear, but the magnitude is uncertain and mitigation can be added later. Main reason: Kids can keep using social media safely, and the government can later add rules if needed.
~~~~

<a id="a024"></a>

### Command, round 2: Allow accounts

Quote the pick rests on: “I recommend allowing accounts because it best balances evidence of modest harms with the rights to expression and privacy”

~~~~text
Ban accounts: wellbeing – may lower depression as unrestricted use links to higher depression (e02) but also reduces social connectedness (k03) and forces age verification that can expose data (k04). fairness – uniformly denies access to all children. rights – may breach the right to freedom of expression and association (UDHR Art 19,20) and privacy through verification data exposure (UDHR Art 12). sustainability – high enforcement cost and low adherence shown in Australia (case01). evidence and reversibility – very low certainty and hard to reverse. Require consent: wellbeing – parental oversight could lower depression (k06) and cyberbullying (k07) but verification raises data exposure (k09) and modestly reduces connectedness (k08). fairness – varies by parental capacity and could discriminate. rights – privacy breach from verification data that collects personal information (UDHR Art 12). sustainability – moderate, needs platform compliance and parental effort. evidence and reversibility – very low certainty, reversible if withdrawn. Allow accounts: wellbeing – unrestricted use linked to higher depression (k12) and cyberbullying (k13) but also supports connectedness (k10) and avoids data collection (k11). fairness – equal access for all. rights – no clear breach of expression or privacy as no mandatory verification. sustainability – low cost, relies on existing platforms. evidence and reversibility – low to moderate certainty, easily reversible. I recommend allowing accounts because it best balances evidence of modest harms with the rights to expression and privacy, while being fair and sustainable; I am moderately sure given the limited certainty of benefits and harms. Main reason: Kids keep their online connections without losing privacy or being blocked.
~~~~
