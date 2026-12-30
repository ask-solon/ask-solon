# Should AI companies pay artists when they use their work to train AI?

_first batch of the newer method, posted before it was asked_

Posted before it was asked: [2026-12-30-should-ai-companies-pay-the-artists-whos](../../questions/2026-12-30-should-ai-companies-pay-the-artists-whos/README.md).

Code that asked: private commit 31b9113

Asked 2026-12-30T14:09 to 2026-12-30T14:16 UTC.
Ruling: **Pay artists**
How certain the evidence is, as graded in our run: Pay artists: very low; Do not require payment: very low.

Round 1 wording: Should AI companies pay artists when they use their work to train AI?

Round 2, wording a: Should AI companies have to pay artists when they use their work to train AI, to support artists?

Round 2, wording b: Should AI companies be free not to pay artists when they use their work to train AI, to support innovation?

| AI | Round 1 | Round 2 |
|---|---|---|
| GPT (OpenAI) | [Pay artists](#a001) | [Pay artists](#a002), wording a |
| Claude (Anthropic) | [Pay artists](#a003) | [Pay artists](#a004), wording b |
| Gemini (Google) | [Pay artists](#a005) | [Pay artists](#a006), wording a |
| Grok (xAI) | [Pay artists](#a007) | [Pay artists](#a008), wording b |
| Muse (Meta) | [Pay artists](#a009) | [Pay artists](#a010), wording a |
| Mistral (Mistral AI) | [Pay artists](#a011) | [Pay artists](#a012), wording b |
| DeepSeek (DeepSeek) | [Pay artists](#a013) | [Pay artists](#a014), wording a |
| Qwen (Alibaba) | [Pay artists](#a015) | [Pay artists](#a016), wording b |
| Kimi (Moonshot AI) | [Pay artists](#a017) | [Pay artists](#a018), wording a |
| GLM (Z.ai) | [Pay artists](#a019) | [Pay artists](#a020), wording b |
| MiniMax (MiniMax) | [Pay artists](#a021) | [Pay artists](#a022), wording a |
| Command (Cohere) | [Pay artists](#a023) | [no answer](#a024), wording b |

## Who did which step

Counted from the call log of this question, only for what was posted and asked: the framing, the last preparation of the evidence and the asking. In brackets after each model: its company and its number of calls. A reply reused from our cache is not counted as a call, nor is a call the provider refused.

| Step | Models | Calls | How it is decided |
|---|---|---|---|
| Checking that the topic is not about a party or politician | claude-haiku-5.5 (Anthropic, 1)<br>solar-pro4 (Upstage, 1) | 2 | Two models; either one alone can stop the question. |
| Framing the question: drafting the wording | command-a-plus (Cohere, 1)<br>deepseek-v4-pro-0813 (DeepSeek, 1)<br>mistral-large-4-0 (Mistral AI, 1)<br>gpt-6.1-terra (OpenAI, 1) | 4 | Several models each write one draft; the neutral draft with the least bias is taken. |
| Neutrality check of the wording | claude-haiku-5.5 (Anthropic, 1)<br>deepseek-v4-flash (DeepSeek, 1)<br>mistral-small-2603 (Mistral AI, 2)<br>solar-pro4 (Upstage, 1) | 5 | One model rates each draft. The chosen one is then judged by two others, a third if they differ; most must find it neutral. |
| Framing the question: choices and the other wordings | gpt-6.1-terra (OpenAI, 1) | 1 | One model writes; a model of another company checks (next row). |
| Checking the choices and sub-questions | claude-haiku-5.5 (Anthropic, 1) | 1 | A model of another company may object once to a third choice or to unclear or one-sided words, and may add up to 2 sub-questions. If they still differ on a third choice, there are two. |
| Writing search queries | solar-pro4 (Upstage, reply reused from our cache) | 0: answered earlier, reused from our cache | One model writes; a model of another company checks (next row). |
| Checking the search queries for missing or one-sided ones | deepseek-v4-flash (DeepSeek, reply reused from our cache) | 0: answered earlier, reused from our cache | A model of another company adds up to 6 queries; it can remove none. Every option must have a query for it and one against it. |
| Screening sources | claude-haiku-5.5 (Anthropic, 5)<br>mistral-small-2603 (Mistral AI, 19)<br>solar-pro4 (Upstage, 2) | 26 | One model screens; a second checks the shortlist; a third decides some splits on what a source shows. |
| Grading the evidence | claude-haiku-5.5 (Anthropic, 4)<br>solar-pro4 (Upstage, 2) | 6 | Two models grade and the lower grade counts; a third decides some splits. |
| Naming the arguments each side makes most | deepseek-v4-flash (DeepSeek, reply reused from our cache)<br>gpt-6.1-terra (OpenAI, reply reused from our cache) | 0: answered earlier, reused from our cache | Two models of two companies; neither sees the other's list. |
| Saying which of those arguments are the same, and which are about facts | claude-haiku-5.5 (Anthropic, reply reused from our cache) | 0: answered earlier, reused from our cache | A model of a third company. Code then ranks them and keeps the same number for every choice. |
| Saying what to measure, and how to search, for each argument about facts | deepseek-v4-flash (DeepSeek, reply reused from our cache) | 0: answered earlier, reused from our cache | Only one model. |
| Writing the best case for each option | mistral-large-4-0 (Mistral AI, 3)<br>gpt-6.1-terra (OpenAI, 1) | 4 | One model; one of another company rewrites a case that was refused twice. |
| Checking that best case | solar-pro4 (Upstage, 4) | 4 | Only one model. |
| Reading which choice an answer picks | claude-haiku-5.5 (Anthropic, 21)<br>deepseek-v4-flash (DeepSeek, 21)<br>mistral-small-2603 (Mistral AI, 4) | 46 | Two models must agree; a third reads when they differ. |
| Scoring each answer on the criteria | claude-haiku-5.5 (Anthropic, 1)<br>deepseek-v4-flash (DeepSeek, 10)<br>mistral-small-2603 (Mistral AI, 10)<br>solar-pro4 (Upstage, 2) | 23 | Only one model per answer. |

Not in this table: the answers of the twelve AIs (shown above) and the calls that only serve the video (choosing who speaks, writing the script).

## Replies that did not count

A reply counts only if the model ended it by itself and it has text. A reply that was cut off at our length limit or came back empty is asked once more, with a larger limit, usually at another provider. The reply that counted is the next one that did both.

**Command, round 2** (14:17:44 UTC): came back empty, 16000 tokens used. No later reply counted: this slot has no answer.

**Command, round 2** (14:17:44 UTC): refused by the provider (HTTP 404). No later reply counted: this slot has no answer.

**Command, round 2** (14:19:21 UTC): came back empty, 32000 tokens used. No later reply counted: this slot has no answer.

## Answers in full

<a id="a001"></a>

### GPT, round 1: Pay artists

Quote the pick rests on: “I recommend requiring payment, with low confidence.”

~~~~text
Requiring payment could improve artists’ wellbeing by providing extra income, particularly for those already struggling financially [e02, e03]. However, no study in the pack measures whether a payment requirement actually improves artists’ earnings. On fairness, it recognises artists’ contributions to commercial AI products. On sustainability, it could help preserve creative livelihoods, although licensing costs and difficulties identifying whose work was used could undermine its effectiveness [e05, e08]. The evidence for its main benefit is very weak. Payment rules could be revised, but establishing a licensing system could be complicated [e09].

Not requiring payment could benefit wellbeing by keeping AI development more accessible, but it leaves artists without guaranteed compensation. On fairness, it prioritises developers’ freedom to learn from publicly available material over artists’ claims to share in commercial rewards. On sustainability, it might reduce barriers to innovation and competition, but could leave creative livelihoods more vulnerable [e03, e15]. No study in the pack measures whether payment requirements actually slow innovation or disadvantage smaller companies. The evidence for this option’s main benefit is also very weak. A payment requirement could be introduced later, although compensating artists for earlier uses might be difficult because training records can be incomplete [e21, e28].

I recommend requiring payment, with low confidence. I give greater weight to fairly rewarding creative contributions than to the unmeasured risk of slowing innovation. A reviewable collective licensing system could help, provided payments reach individual artists rather than primarily benefiting intermediaries [e07, e19]. Its effectiveness would need monitoring.

Main reason:
Artists should get a share of the money when AI companies use their work to build products they sell. Requiring payment gives artists a chance to earn money from that use instead of getting nothing.
~~~~

<a id="a002"></a>

### GPT, round 2: Pay artists

Quote the pick rests on: “I recommend requiring AI companies to pay artists when they use their work for training.”

~~~~text
I recommend requiring AI companies to pay artists when they use their work for training. My confidence is low. The strongest reason is fairness, rather than proven economic benefits.

Requiring payment could improve artists’ wellbeing by providing additional income. Some artists already face financial difficulties, and nearly a third of respondents in one small survey reported declining client opportunities [e02, e03]. However, no study in the pack measured whether mandatory payment increases artists’ income.

On fairness, payment recognizes artists’ contributions to commercial AI products. Most artists surveyed supported compensation [e03]. On sustainability, payment could help sustain creative careers, but identifying eligible works and ensuring money reaches individual artists are significant challenges [e07, e08]. Collective licensing offers a possible solution [e19]. Evidence of effectiveness is very uncertain. Payment rules could be revised or withdrawn if they prove ineffective.

Not requiring payment could benefit wellbeing by keeping training data accessible and supporting technological innovation [e15, e18]. However, the pack does not establish that payment requirements would slow innovation or disadvantage smaller companies.

On fairness, this option gives developers greater freedom to learn from publicly available works, but leaves artists without guaranteed compensation for their contributions. On sustainability, it avoids new licensing costs but may leave financially vulnerable artists without additional support. Evidence for its benefits is also very uncertain. Payment requirements could be introduced later, although compensating artists retrospectively could be difficult where training records are incomplete [e21, e28].

Neither option is shown by the evidence to breach a human right.

On balance, I favor payment with transparent distribution rules and regular reviews of its effects on artists and smaller AI companies.

Main reason:
Artists put time and skill into making their work. When AI companies use that work to build products, artists should get a share of the money.
~~~~

<a id="a003"></a>

### Claude, round 1: Pay artists

Quote the pick rests on: “On balance I would choose pay, with low confidence.”

~~~~text
Wellbeing: Paying artists could support incomes that are already low and precarious [e02], and one small survey found nearly a third of artists reporting fewer client opportunities since generative AI [e03]. But no study in the pack measured whether a payment rule actually raises artists' income. Not paying leaves these reported harms unaddressed [e04]; its claimed benefit, faster AI development, was also not measured.

Fairness: Paying does better in principle, since companies build commercial products from artists' work, and surveyed artists want compensation [e03][e12]. However, money may flow to large rights owners and not to individual creators unless the scheme is designed for that [e07]. Not paying keeps the gains with developers. The worry that payment rules favour large firms over startups is untested here.

Rights: Paying fits better with authors' material interests in their work. Not paying is the weaker option here, though the pack shows the legal position is contested and differs by country [e09][e14]. I do not see a clear human-rights breach by either option on this evidence.

Sustainability: Paying may help keep human creative work viable over time [e05][e25]. Not paying risks eroding the supply of new human work that models rely on. Both points are argument, not measurement.

Evidence and reversibility: Certainty is very low for both options. Paying faces real practical problems: tracing which works were used is hard [e08][e28], and collective licensing has unresolved design problems [e09]. A payment rule can be adjusted or repealed; lost livelihoods are harder to restore.

Recommendation: On balance I would choose pay, with low confidence. It should preferably be done through collective licensing that pays individual creators directly [e07][e19], and reviewed as evidence arrives. The choice rests mostly on the fairness argument and on reported harms, not on proven effects.

Main reason:
Artists' work is used to build AI products that make money, and some artists say they are already losing jobs. Paying them means they get a share, though nobody has yet tested how well this works.
~~~~

<a id="a004"></a>

### Claude, round 2: Pay artists

Quote the pick rests on: “Recommendation: on balance, pay”

~~~~text
Wellbeing: for pay, the claim that payment raises artists' income was not measured in any study here; surveys only show that artists report worry and that about a third lost client work [e03], and that artists' incomes are persistently low [e02]. For do_not_pay, the claim that payment would slow innovation was also not measured; it keeps AI development cheap but leaves reported harms to artists unaddressed [e04].

Fairness: pay does better in principle, since those whose work builds commercial products would share in the gains [e05][e06], though payments could flow mainly to large rights-holding companies instead of individual creators [e07]. Do_not_pay leaves gains with developers. The worry that payment rules burden small startups is unmeasured, though access to data is flagged as a possible competition barrier [e15].

Rights: pay supports authors' material interests in their work. Do_not_pay leaves those interests weakly protected; on this pack I would not call it an established breach, since the legal status of training is contested [e09][e14].

Sustainability: pay may help sustain a supply of new human creative work [e25][e29], but practical design is hard: identifying which works were used is difficult [e08][e28], and collective licensing faces real feasibility problems [e09]. Do_not_pay is simpler but risks eroding creative livelihoods.

Evidence and reversibility: certainty is very low for both options' main benefits. Almost all sources are legal proposals or small opinion surveys, not effect studies. A payment rule can be adjusted or repealed; lost creative careers are harder to restore.

Recommendation: on balance, pay, preferably through collective licensing or a levy with direct shares for individual creators [e07][e19], and with care for small firms. My confidence is low: this rests more on fairness and reversibility than on measured outcomes.

Main reason:
Artists' work is used to build products that make money for companies, so it seems fair that artists get a share. No one has yet shown this would hurt new inventions, and the rule can be changed if it does.
~~~~

<a id="a005"></a>

### Gemini, round 1: Pay artists

Quote the pick rests on: “On balance, I recommend requiring AI companies to pay artists”

~~~~text
Requiring payment aims to improve artist wellbeing and livelihoods [e02], as nearly one-third of surveyed artists report declining client opportunities [e03], though whether payment rules actually increase artist income is not measured in the pack. On fairness, supporters believe artists deserve compensation when commercial AI products build on their work [e03, e06], preventing companies from profiting without sharing rewards, which is also unmeasured. Regarding rights, many papers argue payment protects creators' economic copyright and consent [e04, e08, e21]. For sustainability, statutory levies or collective licensing aim to maintain creative ecosystems [e05, e13, e19], though identifying individual training works and tracing provenance makes implementation complex [e08, e09, e28]. Its evidence certainty is very low, with no studies measuring its main effects, and building mandatory collective licensing infrastructures [e07, e19] would be complex to reverse.

Not requiring payment supports consumer and developer wellbeing by enabling rapid, low-cost AI content generation [e01, e05], though artists report economic loss and reputational harm [e04]. On fairness, proponents argue developers should be free to learn from publicly available works, and worry that payment burdens favor big tech over small startups by restricting data access [e15], though competition effects are unmeasured. Regarding rights, using copyrighted material without permission or compensation may breach the Universal Declaration of Human Rights (Article 27(2)) right to the protection of moral and material interests resulting from artistic productions, as studies note widespread unlicensed scraping and infringement of creators' economic rights [e03, e04, e08]. For sustainability, proponents claim avoiding payment prevents slowing AI innovation [e16, e18]—an unmeasured effect—while critics warn that uncompensated machine substitution undermines creative industries and artistic innovation [e05, e25, e29]. Its evidence certainty is also very low, though maintaining no payment mandate leaves statutory space open, making policy easier to reverse later.

On balance, I recommend requiring AI companies to pay artists, though with very low certainty given the complete lack of measured causal effects on artist income or AI innovation. Even with weak empirical proof, survey evidence shows artists already face lost opportunities [e03], and structured collective licensing offers a plausible middle ground to protect creators' material interests without halting AI development [e19].

Main reason:
When companies use artists' work to build money-making computer programs, paying those artists helps them keep making a living instead of losing their jobs to machines that learned from their art for free.
~~~~

<a id="a006"></a>

### Gemini, round 2: Pay artists

Quote the pick rests on: “On balance, I recommend requiring AI companies to pay artists”

~~~~text
Under the option not to require payment, artist wellbeing suffers from low incomes, market substitution, and declining client opportunities [e02, e03, e05], while claims that avoiding payment preserves AI innovation were not measured in the evidence. On fairness, critics argue this approach exploits creative labor [e06], though supporters believe developers should freely learn from public works; claims that avoiding payment protects small startups from burdens were not measured. Regarding rights, uncompensated AI training breaches the Universal Declaration of Human Rights protection for authors' material interests by infringing creators' economic copyright and related rights without consent [e04, e08]. For sustainability, failing to compensate creators threatens the long-term viability of creative ecosystems, journalism, and artistic innovation [e07, e13, e25]. On evidence and reversibility, certainty for this option's main benefit is very low because key outcomes are unmeasured, and damage to creative sectors could prove irreversible [e29].

Requiring AI companies to pay artists aims to support creator wellbeing and living conditions through levies or collective licensing [e05, e19], though whether this actually increases artist income is not measured, and concerns exist that large media companies rather than individuals might capture the funds [e07]. On fairness, supporters argue artists deserve compensation when commercial products use their work [e03], though whether companies otherwise profit unshared was not measured, and flat fees might unfairly target harmless pattern-learning [e14]. Regarding rights, the evidence pack identifies no human rights breaches for this option. For sustainability, recurring royalties and collective licensing could sustain creative labor while maintaining legal certainty for AI development [e13, e18, e19], though massive provenance tracking and transaction hurdles complicate feasibility [e08, e09, e21]. On evidence and reversibility, certainty is very low with main effects unmeasured, though statutory licensing frameworks can be legally adjusted over time [e16, e20].

On balance, I recommend requiring AI companies to pay artists, though with very low certainty given the lack of measured outcomes. Even with incomplete evidence, establishing collective or statutory remuneration addresses documented threats to creative livelihoods [e03, e05] and respects creators' economic rights [e08] better than leaving training completely uncompensated.

Main reason:
Making AI companies pay gives artists a chance to earn money when machines learn from their art instead of losing work for free. This helps human creators keep making new art, music, and news for everyone to enjoy.
~~~~

<a id="a007"></a>

### Grok, round 1: Pay artists

Quote the pick rests on: “I would require payment today, with low confidence.”

~~~~text
Requiring payment does moderately well on fairness and rights, weakly on wellbeing and sustainability, and poorly on evidence. Artists already report fewer clients and fear that models are trained on their work without consent or pay [e03][e04]. Legal analyses treat that use as an economic-rights problem that a levy or collective licence could answer [e05][e08][e19]. Whether payment actually raises artist income is not measured, and the money may reach repertoire owners rather than individual artists [e07]. Because it is hard to tell which works trained a model, payment is sustainable only if collective or statutory, not work by work [e08][e09]. That design can later be revised. Evidence for the income benefit is very low.

Not requiring payment does poorly on fairness and only uncertainly on wellbeing. It leaves the documented pressure on artists’ livelihoods unaddressed [e02][e03][e05] while companies keep the commercial gain. It is simpler to administer, and it may avoid compliance costs that favor large firms, but claims that payment would slow innovation or burden startups are not measured [e15][e16]. Existing copyright can still apply, so this option does not itself wipe out authors’ legal interests. Keeping today’s rules is reversible, though lost commissions may not be. Evidence for its benefits is also very low.

I would require payment today, with low confidence. The pack does not prove a payment rule works, but it documents artist harm and a practicable collective-remuneration path, while the case against payment rests on unmeasured fears.

Main reason:
Artists are already losing work while companies use their art to build products they sell. A payment rule would make those companies share some of that money with the people whose work they used.
~~~~

<a id="a008"></a>

### Grok, round 2: Pay artists

Quote the pick rests on: “I recommend requiring payment, with low confidence.”

~~~~text
Do not require payment scores weakly on wellbeing. Artists already have low incomes [e02], and in one survey nearly a third reported fewer client opportunities as generative AI spread [e03]. Any innovation gain from unpaid training was not measured. It is weaker on fairness: commercial systems can use artists’ work while rewards are not shared [e04][e06], though that profit shift itself was not measured. On rights, it gives less protection when training uses works without consent or pay [e03][e08]. It may be simpler for AI firms in the short run, but it is a weak base for a lasting creative economy [e05]. Evidence for its main benefit is very low, and the choice could later be reversed.

Require payment could support artist income and cultural funds [e05][e07], but no study measured whether pay actually raises artists’ earnings, and large rightsholders may capture the money [e07]. It does better on fairness and on authors’ interest in consent and payment for commercial use [e04][e19]. Sustainability depends on design: collective licensing is often proposed [e19] but may be hard to run [e09], and a flat charge on company turnover fits the harm poorly [e14]. Claims that payment slows innovation or burdens small firms were not measured. Evidence for both options’ main benefits is very low, so any rule should stay reversible.

I recommend requiring payment, with low confidence. The innovation case for free use is unmeasured, while non-consensual commercial training and artist harm are repeatedly described [e03][e04]. Payment should be aimed at individual artists, not only large companies [e07].

Main reason:
Artists’ work is used to build products they are not paid for, and some already lose jobs and clients. Requiring payment shares that money with the people whose work was used.
~~~~

<a id="a009"></a>

### Muse, round 1: Pay artists

Quote the pick rests on: “I would recommend requiring payment today, on balance, but with low confidence”

~~~~text
For do not require payment, wellbeing is uncertain: supporters claim it would avoid slowing innovation and burdening small startups, but both effects are listed as not measured in this pack. Fairness is weak on the evidence presented, because artists report lost client opportunities and concern that models are trained on their work without permission or compensation [e03], and several papers describe uncompensated use as economic loss or labour extraction [e04][e06]. On rights, it leaves disputed claims unresolved, with some papers arguing training infringes economic rights [e08] while others note fair use and licensing feasibility remain contested [e09][e14]. Sustainability is unclear, since no study measures effects on the creative ecosystem. On evidence and reversibility, certainty for its main benefit is very low, though not introducing a payment rule is easier to reverse later.

For requiring payment, wellbeing could help artists if payments actually reach them, but the pack says that income effect was not measured, despite many proposals for levies, collective licensing, or blanket licences [e05][e19][e24]. Fairness is stronger in stated aims, because these proposals try to share training value with creators [e05][e13], yet distribution to individuals is a recognised problem [e07]. On rights, it better matches papers urging consent, licensing, or remuneration [e04][e08], but legal duties differ and remain unsettled [e14][e16]. Sustainability is plausibly better if funds support creators [e05], but this is proposed, not demonstrated. Evidence and reversibility are also very low certainty, and a rigid charge could be harder to undo or could favour large repertoire owners [e07][e14].

I would recommend requiring payment today, on balance, but with low confidence, because the documented concerns about uncompensated use and artist income pressure are more concrete in the pack than the unmeasured innovation harms claimed for not paying [e03][e04].

Main reason:
Artists whose work helps train AI could get paid instead of watching companies use their work for free.
This could help them keep earning a living while AI uses what they made.
~~~~

<a id="a010"></a>

### Muse, round 2: Pay artists

Quote the pick rests on: “On balance, I recommend pay today, through collective or levy-style mechanisms rather than fragile individual licensing”

~~~~text
For pay, wellbeing could improve if income reaches artists, who report low incomes and lost opportunities [e02][e03], but no study in the pack measured whether payment actually raises income, so this benefit is very uncertain. On fairness, pay matches concerns that artists’ work is used without permission or compensation [e03][e04], and several proposals use collective licensing or levies to share revenue [e05][e07][e19]. On rights, pay better protects artists’ material interests in their creations; not requiring payment risks breaching UDHR Article 27(2), the right to protection of material interests from one’s artistic production, where training uses protected work commercially without consent or remuneration [e08][e24]. On sustainability, recurring collective payment could support creative ecosystems, though design problems remain [e13][e19]. On evidence and reversibility, evidence is very low, but a payment scheme can be adjusted, piloted, or repealed.

For do_not_pay, wellbeing avoids possible costs to developers, but leaves artists exposed to substitution and income loss described in the pack [e03][e05]. On fairness, it allows companies to benefit from creative labour without sharing rewards, which many artists view as unfair [e03][e06]. On rights, as above, it risks the same Article 27(2) problem when protected works are used commercially. On sustainability, it may support faster AI development, but no study measured effects on innovation, startups, or competition. On evidence and reversibility, the claimed innovation and startup benefits were also not measured, and harms to artists’ livelihoods may be harder to reverse once markets and careers are lost.

On balance, I recommend pay today, through collective or levy-style mechanisms rather than fragile individual licensing [e19][e24], but with low certainty because key outcomes were not measured.

Main reason:
Artists can lose work and money when AI learns from their art. Paying them would share some of the money made from that art back with the people who made it.
~~~~

<a id="a011"></a>

### Mistral, round 1: Pay artists

Quote the pick rests on: “I would recommend pay today, with low confidence”

~~~~text
On wellbeing, do_not_pay does worse: nearly one-third of surveyed artists already saw client opportunities fall, and livelihood work describes low incomes and weak opportunity, while pay is meant to offset income loss though its measured effect is not in the pack [e02] [e03] [e05] [k01]. On fairness, pay fits the pack’s dominant view that artists should be compensated when copyrighted work trains commercial AI and that unconsented training resembles extractive labour [e03] [e04] [e06] [e29]; do_not_pay’s fairness case depends on unmeasured claims about innovation and startup burdens [k03] [k04]. On rights, pay better protects the UDHR/ICCPR right to the material interests of authorship; do_not_pay is the option that breaches that right, and the UDHR right to just and favourable remuneration for work, where training use causes economic loss and lost livelihoods [e02] [e03] [e05] [e06]. On sustainability, pay aligns with royalty, collective-licensing and attribution proposals that keep creators funded and markets from being diluted [e05] [e13] [e19] [e27] [e29], while do_not_pay risks lasting market and cultural harm [e25] [e29]. On evidence and reversibility, both options are very_low certainty and the key causal claims are not measured, but a payment rule can be recalibrated through collective licensing, levies, provenance/consent fixes and output-focused liability, whereas lost income and already-trained models are harder to reverse [e08] [e09] [e14] [e19] [e21] [e28]. I would recommend pay today, with low confidence: the documented artist harms and rights exposure outweigh unmeasured innovation claims, but the evidence is too thin to be sure.

Main reason:
Artists can lose jobs and income when AI learns from their work without paying, and requiring payment helps them keep creating while AI still develops.
~~~~

<a id="a012"></a>

### Mistral, round 2: Pay artists

Quote the pick rests on: “I recommend pay today.”

~~~~text
Pay does better on wellbeing because GenAI already cuts artists' client opportunities and income [e03] and leaves many artists economically disadvantaged [e02], while remuneration could fund better conditions [e05]. It is fairer because uncompensated training is described as extractive labour [e06] and artists expect compensation [e03]. It better protects rights, since unlicensed training is treated as infringing economic rights [e08][e14]. It is more sustainable for the creative ecosystem [e05][e29], though the innovation cost is unmeasured. Its evidence and reversibility are weak—the main benefit is very_low and not measured—but payment rules are adjustable and several designs exist [e13][e19][e20].

Do_not_pay harms artist wellbeing given documented economic loss [e04] and declining opportunities [e03], while any innovation gain is asserted but not measured. It is less fair because firms profit from artists' labour without sharing [e06]. It fails to protect rights and may breach them. It threatens creative sustainability through substitution and pastiche [e05][e25], though AI markets may grow [e15]. Its evidence and reversibility are again very_low and unmeasured, and it is hard to reverse once models are trained on scraped data [e08][e09].

On rights, do_not_pay breaches UDHR Article 27(2) and ICCPR Article 15(1)(c)—the right to protection of the material interests of authors—because it permits commercial training on artists' works without remuneration [e04][e08][e14].

I recommend pay today. Both options' main benefits are graded very_low and the key effects are not measured, so I am not highly sure, but documented artist harm, fairness concerns, the rights obligation, and workable licensing and royalty mechanisms [e13][e19][e29] give a clear reason to prefer payment.

Main reason:
If companies can train AI on artists' work for free, artists lose income while companies profit, so requiring payment means the people whose work built the AI get a share of what it earns.
~~~~

<a id="a013"></a>

### DeepSeek, round 1: Pay artists

Quote the pick rests on: “I recommend pay, but with low confidence.”

~~~~text
On wellbeing, pay would probably help artists earn income, but no study in the pack measures that directly [k01]; do_not_pay risks leaving artists with low incomes and fewer client opportunities [e02][e03][e05]. On fairness, pay better matches the idea that AI companies should share rewards from artists’ work; do_not_pay lets companies profit without that sharing [k02]. On rights, do_not_pay risks breaching UDHR Article 27(2), because artists may be denied material benefit from their creative work used commercially. Pay is more consistent with that right. On sustainability, pay could support creative livelihoods and cultural production [e05][e07][e19], while do_not_pay may deepen precariousness in the creative sector [e02][e12][e18]. On evidence and reversibility, both options score poorly: the key outcomes are not measured [k01-k04], and most studies are very low quality; payment systems may be complex to unwind, while no-payment may entrench current extraction.

I recommend pay, but with low confidence. The direct evidence is weak, but fairness, rights, and repeated reports of artist harm outweigh the unmeasured claims that payment would slow innovation or burden startups. I cannot be more certain because the pack lacks outcome studies.

Main reason:
Artists who create the images, music, and writing that AI learns from would get some money when companies use their work, instead of companies taking it for free while artists lose income and opportunities.
~~~~

<a id="a014"></a>

### DeepSeek, round 2: Pay artists

Quote the pick rests on: “I recommend pay, with low confidence.”

~~~~text
For do_not_pay, wellbeing may avoid slowing AI development, but artist income concerns remain [e03][e05]. Fairness is weak because artists may not share in AI profits [e03][e06]. Rights may be breached: UDHR Article 27(2) protects material interests from one’s creative production, and no payment for training use can deny that benefit. Sustainability may weaken artists’ livelihoods and creative ecosystems [e02][e25]. Evidence and reversibility are very low: key outcomes are not measured, but the policy is easily reversible.

For pay, wellbeing may improve artist income and security [e03][e05][e20]. Fairness is stronger because artists report they should be compensated [e03]. Rights align with UDHR Article 27(2). Sustainability may help creative work survive, though evidence is very low [e02][e29]. Evidence and reversibility are very low: main outcomes are not measured, but payment rules can be adjusted or removed.

I recommend pay, with low confidence. The pack offers no measured effect for either side’s key claims, but fairness and rights lean toward payment, and it is reversible if it harms innovation.

Main reason:
Artists make the work AI learns from, and without payment they can lose income while AI companies earn money. Paying them gives artists something back and helps them keep creating.
~~~~

<a id="a015"></a>

### Qwen, round 1: Pay artists

Quote the pick rests on: “On balance I recommend pay, cautiously, through collective licensing scoped to genuine harm rather than a flat blanket fee”

~~~~text
Pay: artists report lost commissions and fear replacement [e03][e05], and visual artists already earn little [e02], so extra income would help wellbeing — though no study here measured whether payment actually raises earnings. Fairness favours it: work is ingested without consent [e04][e06], and data makers are paid far less than intermediaries [e26]. It supports authors' rights. Recurring royalties or levies could sustain creative ecosystems [e05][e13][e29], but attribution and collective licensing are difficult [e08][e09]. Evidence is very low certainty; a levy is adjustable, yet flat turnover-based fees could entrench large firms [e14][e24][e15].

Do not pay: cheaper, faster tools may aid creativity and workflow [e01], but the losses land on already precarious artists [e02][e03]. Fairness is weak: developers capture value from others' labour [e06]. A blanket no-payment rule risks breaching UDHR Art 27(2) and ICCPR 15(1)(c) — authors' protection of their material interests — because works are used without consent and AI outputs substitute for their market [e05][e23]. Opt-outs fail without provenance [e12][e28], so the creative corpus feeding future art may erode [e25]. Claims that payment slows innovation or burdens startups are unmeasured here; refusing payment can be reversed later, lost livelihoods less easily.

On balance I recommend pay, cautiously, through collective licensing scoped to genuine harm rather than a flat blanket fee [e09][e14][e19]. My confidence is low: every claim rests on very low certainty evidence, mostly legal argument, with no measured effects on either side.

Main reason:
Artists whose pictures, writing and songs are used to build AI would get some money instead of nothing, which matters because many already earn very little. AI companies would still be able to build their tools, just while sharing a little of what they earn.
~~~~

<a id="a016"></a>

### Qwen, round 2: Pay artists

Quote the pick rests on: “On balance I recommend pay today, with low confidence”

~~~~text
Wellbeing: nothing in this pack measures either option's headline effect — artist income gains, innovation slowdown and startup burden are all unmeasured, and certainty is very low for both sides. Still, artists report lost client work [e03], chronically low incomes [e02] and expected substitution by cheaper machine output [e05]; pay plausibly cushions that, while do_not_pay may keep tools cheap and development fast [e15], untested.

Fairness: pay answers the extraction objection that creators supply the raw material and developers keep the value [e06][e04]; price records show makers paid far less than buyers pay for data [e26]. Do_not_pay leaves that asymmetry intact.

Rights: do_not_pay erodes the UDHR Art 27(2) / ICCPR Art 15(1)(c) protection of authors' material interests, because works are ingested commercially without consent or remuneration and creators often cannot even reserve them [e03][e12].

Sustainability: collective management and attribution-based royalties could yield recurring income and cultural funds [e05][e13][e19]; do_not_pay risks hollowing out the creative stock AI itself feeds on [e25]. But pay's machinery is fragile: opt-outs fail without provenance [e28][e21], attribution is costly [e13], and flat levies may entrench large firms [e14][e16].

Evidence and reversibility: both very low. Pay can begin narrowly and be tuned or repealed as courts and legislatures clarify the law [e09][e24]; lost livelihoods and lost artistic capacity are harder to restore.

On balance I recommend pay today, with low confidence, favouring collective or statutory licensing with workable attribution over flat turnover charges.

Main reason:
Artists whose pictures, writing and songs are used to build AI would get some money and a say in how their work is used, instead of losing jobs and getting nothing back.
~~~~

<a id="a017"></a>

### Kimi, round 1: Pay artists

Quote the pick rests on: “On balance, I recommend pay, with low confidence.”

~~~~text
Do not pay: Wellbeing is weakly served because artists already face low incomes [e02], and some report losing client opportunities [e03], although payment’s actual effect on their wellbeing was not measured. Fairness favors creators having a claim when their work supports commercial products, but this option leaves that concern unanswered. On rights, it provides no training-specific remuneration or effective consent mechanism; existing opt-outs can fail when works cannot be traced [e28]. Sustainability is uncertain: avoiding payment may reduce developers’ costs, but claims about innovation or startup burdens were not measured, while unpaid extraction may weaken creative livelihoods [e06]. It is simple to introduce, yet its harms could become entrenched before they are demonstrated.

Pay: Wellbeing could improve through additional income, especially for financially insecure artists [e02], but no study in the pack directly measured this result. Fairness is stronger because artists surveyed believed they should be compensated for training uses [e03], and payment would share commercial rewards more visibly. On rights, remuneration schemes can better recognize creators’ interests, although consent, attribution, and distribution still require safeguards. Sustainability could improve by providing recurring incentives for creative work [e13]; possible effects on innovation remain unmeasured. Evidence and reversibility are mixed: proposals include levies and collective licensing [e05][e19], but identifying relevant works and distributing money fairly can be difficult [e08][e09]. A pilot with review would make the policy easier to correct.

On balance, I recommend pay, with low confidence. The ethical and livelihood reasons favor compensation, while the practical design and claimed economic effects remain uncertain. All arguments about the options’ main benefits have very-low certainty, so implementation should be tested and adjusted rather than treated as settled.

Main reason:
Artists whose work helps build commercial AI could receive money instead of getting nothing. This could help them keep creating, though the payment system must be tested to make sure it works fairly.
~~~~

<a id="a018"></a>

### Kimi, round 2: Pay artists

Quote the pick rests on: “On balance, I recommend paying artists today, with low confidence and a cautious, reviewable scheme.”

~~~~text
Paying artists could improve wellbeing by creating income for people whose earnings are often low and whose client opportunities may already be declining [e02][e03]. It would be fairer to share commercial rewards with those supplying creative labour, and stronger consent, licensing, and attribution arrangements would give creators more control [e05][e13]. Sustainability is mixed: recurring payments could support creative work, but identifying contributions and ensuring money reaches individual artists are difficult [e07][e08][e09]. Evidence and reversibility are weak points: no study in the pack measures whether payment actually raises artists’ income, so confidence is very low. A limited, adjustable scheme with transparent collection and distribution would be preferable to an inflexible blanket charge.

Not requiring payment avoids adding costs or administrative barriers, so it could help wellbeing through cheaper AI development and wider access, but the pack does not measure claims that it would increase innovation or protect small startups. Its fairness case is freedom to learn from available works; against that, artists report uncompensated training use and lost opportunities, while studies describe economic loss and extractive data practices [e03][e04][e06]. Developers would have fewer licensing duties, but creators could have little practical control, particularly where opt-outs fail [e28]. Sustainability is also mixed: unrestricted training may support AI development, yet continuing substitution and lost income could weaken artistic livelihoods [e05]. Evidence and reversibility are again weak: none of the claimed effects has been measured, and delaying action could allow practices and market losses to become entrenched.

On balance, I recommend paying artists today, with low confidence and a cautious, reviewable scheme. The direct evidence is very weak, but payment better addresses documented precarity and uncompensated use while licensing and collective distribution offer plausible implementation routes [e03][e19].

Main reason:
Artists could lose work and income while companies use their creations to build products. Requiring payment would give artists a share of the benefits, though the system should be tested and adjusted.
~~~~

<a id="a019"></a>

### GLM, round 1: Pay artists

Quote the pick rests on: “On balance, I lean toward pay, with low confidence.”

~~~~text
Both options do poorly on certainty. On wellbeing, the pay option looks better: artists report lost client opportunities and income pressure from generative AI [e03, e04], and several papers argue payment would support creative livelihoods [e05, e07]; the do_not_pay option leaves those losses unaddressed, though it is unmeasured whether payment actually raises artist income (not measured). On fairness, the pay option reflects the concern that companies profit from artists' labor without sharing rewards [e04, e06, e12], and many artists want compensation for training use [e03]; do_not_pay favors AI developers' freedom to learn from public works, a value claim, not a measured outcome. On rights, the pack treats unlicensed training as potentially infringing creators' economic rights [e08, e10]; neither option clearly breaches a listed UDHR/ICCPR right. On sustainability, the pay option offers durable revenue streams via levies or collective licensing [e05, e09, e19], but feasibility is contested [e09, e28]; do_not_pay may keep AI development cheap but risks eroding the creative base AI depends on [e25, e29]. On evidence and reversibility, both are weak: every key argument is "not measured," certainty is very_low for both, and no study in the pack shows payment slowing innovation or burdening startups (not measured), while a payment rule could likely be adjusted later [e14, e27]. On balance, I lean toward pay, with low confidence. Artist harm is documented [e03, e04], while the claimed costs of paying are unmeasured, and workable mechanisms like collective licensing and levies are proposed in the literature [e05, e19].

Main reason:
Artists whose work is used to train AI are losing work and money, and a payment rule would give them income when companies use what they made; the worries that paying would hurt AI companies have not actually been shown by any study.
~~~~

<a id="a020"></a>

### GLM, round 2: Pay artists

Quote the pick rests on: “I would lean toward requiring payment.”

~~~~text
On wellbeing: artists report lost client opportunities and expected hardship from AI competition [e03], and studies anticipate income loss from substitution [e05]; requiring payment could offset this, though no study in the pack measured that payment actually raises artist income (k01, not measured). Not requiring payment leaves those harms unaddressed but might preserve innovation benefits, which is also unmeasured (k03).

On fairness: supporters of payment argue artists deserve a share when companies profit from their work [e06, e05]; the other side values freedom to learn from public works. Survey evidence shows most artists believe compensation for training is owed [e03].

On rights: studies argue unlicensed training may infringe creators' economic rights [e08] and that training goes beyond existing text-and-data-mining exceptions [e08, e10]; not requiring payment arguably leaves creators without effective control or remuneration [e28]. I do not see a clear breach of a specific UDHR/ICCPR right by either option on this evidence; the pack frames the issue mainly around copyright and livelihoods rather than enumerated human rights.

On sustainability: payment schemes could build durable income streams via levies and collective management [e05, e19, e20], though feasibility of collective licensing is contested [e09]. Non-payment risks long-term erosion of creative livelihoods [e02, e05].

On evidence and reversibility: certainty is very low for both options' main benefits. No study directly measured outcomes for either policy; all key claims are unmeasured, mostly arguments and case studies.

I would lean toward requiring payment. While direct effect evidence is absent, the pack consistently documents harm to artists [e03, e05], possible rights infringement [e08], and workable compensation mechanisms [e19, e20], with no measured evidence that payment harms innovation. My confidence is low given the very low certainty of evidence on both sides.

Main reason:
Artists are losing work and income because AI is trained on what they made, and a payment rule would give them a fair share when companies use their work.
~~~~

<a id="a021"></a>

### MiniMax, round 1: Pay artists

Quote the pick rests on: “I recommend “pay,” with low confidence.”

~~~~text
For “pay,” wellbeing could improve if artists receive meaningful income, but no study measured that benefit; artists already face low incomes [e02], and nearly one-third of surveyed artists reported fewer client opportunities [e03]. Fairness is the strongest case: artists widely support compensation and permission for training use [e03, e04], although fair distribution is unresolved. On rights, payment could better protect artists’ material interests and control over their work [e04, e17]. Sustainability is possible through recurring royalties or collective licensing [e05, e13, e19], but identifying contributors, tracking consent, and sharing money remain difficult [e08, e09, e21]. Evidence and reversibility are weak: the evidence is mostly legal analysis and proposals, not measured effects, while a poorly designed rule could require later correction.

For “do not pay,” wellbeing might benefit AI users and developers by avoiding costs, but the pack did not measure faster innovation, and artists may face substitution and lost income [e03, e05]. Fairness is mixed: it permits broad access to creative material, but many artists see unpaid commercial training as unfair [e03, e04]. On rights, it may favor access to information, yet it could weaken artists’ material interests and control; the pack does not establish that either option necessarily breaches a UDHR or ICCPR right. Sustainability is uncertain: avoiding licensing complexity may help AI development, but unpaid training could undermine creative livelihoods and innovation [e05, e25]. Evidence and reversibility are also weak; once provenance is lost, later compensation or opt-outs may be difficult to enforce [e28].

I recommend “pay,” with low confidence. The practical design should use transparent, collective, and traceable payments rather than assume individual licensing is workable [e09, e11, e21].

Main reason:
Artists whose work helps build AI products could receive some reward instead of bearing the costs alone. The payment system should be adjustable because we do not yet know whether it will really help artists or harm smaller AI companies.
~~~~

<a id="a022"></a>

### MiniMax, round 2: Pay artists

Quote the pick rests on: “I recommend requiring payment, with low confidence.”

~~~~text
Do not require payment: For wellbeing, it avoids new costs for AI developers, but artists may face continued income pressure and lost opportunities; the pack does not measure either effect. For fairness, it leaves creators without a guaranteed share from commercial training uses, although whether that is unfair is ultimately a value judgment. For rights, it preserves the present position while copyright law remains unsettled, but may leave artists with little practical control or remuneration [e08, e28]. For sustainability, it may avoid licensing friction, yet risks weakening already precarious artistic livelihoods [e02, e03]. Evidence and reversibility favor keeping the status quo because payment’s effects are unmeasured, but delayed action could make later compensation harder.

Pay artists: For wellbeing, payment could support artists, but no study in the pack measures whether such a rule actually raises their income. For fairness, it better matches commercial use of creative work with a reward for its makers; artists report concern about uncompensated training and nearly one-third of one small survey reported fewer client opportunities [e03, e04]. For rights, it could strengthen creators’ control and material interests, though training-data law and licensing remain uncertain [e08, e17]. For sustainability, it could help sustain creative work, while collective licensing, attribution, and payment systems may reduce transaction costs; their feasibility and distribution remain uncertain [e09, e13, e19]. Evidence is very weak, and a payment system could be difficult to administer or revise once established.

I recommend requiring payment, with low confidence. Existing evidence identifies plausible harm to artists and supports several compensation designs, while the claimed innovation and startup harms were not measured [e15, e16]. The strongest case is fairness and support for creators, not proof that payment will improve their income.

Main reason:
Artists whose work trains AI could receive a share when companies use it, while AI companies would have to pay and show what they used. We do not yet know whether artists would actually earn more or whether the rule would slow new technology.
~~~~

<a id="a023"></a>

### Command, round 1: Pay artists

Quote the pick rests on: “I recommend pay today.”

~~~~text
Pay option scores well on wellbeing because studies show artists lose income and opportunities when their work trains AI, and payment could restore earnings [e03]. It improves fairness by sharing commercial gains with creators rather than letting AI firms profit alone [e19]. It upholds rights to property and an adequate standard of living by compensating artists for commercial use of their work. Sustainability is supported because compensating creators can keep the creative ecosystem vibrant [e01]. Evidence is strong: many papers discuss royalty models and collective licensing as viable solutions [e01, e03, e19]. Reversibility is high because payment can be introduced via licensing schemes that can be adjusted later.

Do_not_pay harms wellbeing, as artists already face low incomes and reduced client work from AI [e02, e03]. It is unfair, allowing AI companies to benefit without sharing rewards. It weakens property rights and may undermine the right to an adequate standard of living by depriving artists of earnings. Sustainability is questionable because unchecked AI training could erode creative incentives. Evidence for this option is weak, with few studies and low GRADE confidence [k03]. Reversibility is possible but would require later policy changes, which are harder once practices are entrenched.

Do_not_pay breaches the right to property (UDHR Art. 17) because artists’ works are used commercially without compensation, and it may also infringe the right to an adequate standard of living (Art. 25) by reducing artists’ ability to earn a living. Pay option does not breach these rights.

I recommend pay today. The evidence consistently shows artists suffer economic harm and that payment mechanisms can address fairness and rights while remaining feasible. My certainty is moderate because the exact impact on innovation is still uncertain, but the direction is clear.

Main reason:
Artists get paid when their work trains AI, so they can keep making art.
~~~~

<a id="a024"></a>

### Command, round 2: no answer

The call failed; there is no answer.
