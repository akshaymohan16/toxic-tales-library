# Toxic Tales • Can you spot the moment?

**A wild thing happens. You get a guess. The experiment settles what it can.** Tell a friend what to watch, let them notice a change, then make the ecology worth retelling. Give the curious non-specialist a reason to watch without prior knowledge. Invite wildlife enthusiasts, students and researchers to check the evidence. Write plain spoken English. Use place and everyday sensory experience where relevant and true.

## Active for the TT-020 and TT-021 recuts and all new films from TT-022

Owner decision of 25 December 2026. Apply Living Proof to the two owner-approved recuts, the next unfilled production and all subsequent new episodes. The owner has approved the style. Keep independent research, rights, media and release checks. The review files remain outside the publication pipeline.

### Follow what viewers actually do

When selecting fresh work, inspect recent, dated science and wildlife examples in public sources, including relevant South Asian and global storytellers. Start with creator_examples.json. Compare at least three contemporary examples with less successful posts on the same pages if available. Separate demonstrated moments from descriptions, self-reports, channel totals and hypotheses. Public plays do not reveal retention. Record links and one specific creative test. Study the timing of the reveal, use of movement, sound and scale. Never copy a creator's footage, signature line, performed gesture, graphics, music or voice.

Use read-only brand insights for the last eight comparable organic Reels at similar age, ideally seven days. Evaluate Instagram average seconds watched, fraction of duration as a proxy, early skips or holds if reported, sends or shares per reach, curiosity questions, saves and follower conversion when available. Compare Shorts independently using stayed-to-watch, average percentage viewed, seconds and returning viewers where available. Do not mix the denominators. Missing data stays unknown. No private records in public files. Avoid inferring preferences from nationality. Test a single creative difference at a time against the baseline. A lift in starts alone can hide a lost payoff. Keep what sustains attention through the moment of discovery and generates sharing or real questions. Revisit after several comparable posts. Do not claim causation from a small sample.

### Find an experiment that can carry a film

Read story_leads.json for 30 examples. They are provisional discovery leads. No automatic release rights attach to any lead, study or supplement. Preserve the list, adding from_episode for later additions with the next unused TT ID. Keep the two painted-cow studies well apart. Check published, reserved, abandoned, pilot, archive and recent candidates for repeated subjects and explanations. Require a substantially different phenomenon when revisiting a species.

Combine a behaviour or interaction with a measurable change, plus terms for the actual visual record. Rotate freshwater, terrestrial and marine topics and include pollutants or restoration when the case is strong. Use Europe PMC or PubMed and current publisher pages. Include recent work and overlooked older experiments. Start searches such as these, varying taxon and local setting.

- ("predator" OR "mimicry") AND ("playback" OR "removal") AND ("Video S1" OR "supplementary movie")
- ("freshwater" OR "stream") AND ("runoff" OR "microplastics") AND ("recovery" OR "filtration" OR "behaviour")
- ("high-speed" OR "time-lapse") AND ("prey capture" OR "defence" OR "pollination")
- ("field experiment" OR "choice test") AND ("urban" OR "restoration") AND ("sound" OR "colour" OR "light")

Check primary research, PMC identity, rights, actual filmability and editorial novelty before ranking. Reject a pitch that only works by misleading the viewer, or has no defensible image or animated explanation. Follow PAPER_ACCESS_POLICY.md, current full-paper retrieval, competing evidence, correction and retraction checks, evidence notes and asset licensing. If the winner fails, replace the ineligible lead, rerank and document why. Never lower safeguards to fill a slot.

### Select the discovery first

From TT-022 onward, including unfinished work and replacements, apply the 29 December 2026 standard. Consult the [opening audit](DISCOVERY_AUDIT_2026-12-29.md) for the current queue. Old scores in the idea file are historical suggestions only. Start each contest blind to them. Never use a gap in the sequence of released episodes for a new production.

Read the primary study and write the most interesting defensible finding as one plain sentence. Strip away the music, superlatives, slow motion and species trivia. Would a stranger still want to repeat it? What would a reasonable person expect, what changed that expectation and what did it mean for an organism, interaction or ecosystem? Seek a second explanation that the evidence can distinguish. A study can establish an unexpected interaction without establishing its mechanism. Keep a proposed explanation out of the measured payoff.

Reject “a guppy backs up before jumping” even with beautiful footage. The movement alone leaves its biological importance unresolved. Adding an untested survival benefit makes the pitch worse. A strong alternative is “In the road runoff tests, the salmon exposed to water that passed through soil all survived.” Verify the actual exposure durations and the comparison before narrating it.

### Compare before signing

Every new source needs a top-level `story_contest`. Screen at least six different unused original studies, two or more beyond the slate and all earlier contests. Retain the current paper, rights, access, novelty and production checks. Record `comparison` explaining why the best eligible alternative lost and `novelty` explaining the difference from prior coverage, each with at least seven distinct words. Give every row of `candidates` its own evidence and wording.

- Use the bare `doi`, canonical `pmcid` and a `topic` naming both organism and phenomenon. Give the `hook` at least three distinct words.
- Give `finding`, `limit`, `visual`, `viewer` and `scientist` at least five distinct words each. Address the observation, strongest limitation, evidence shot, audience interest and scientific insight. Document licences and visual alternatives separately.
- Add a `discovery` object to each row. Write the plausible prior `expectation` (five distinct words), the measured `comparison` with groups, direction, outcome and scale where available (six), and the biological `consequence` (five). State any missing evidence honestly, even for a rejected idea.
- Its `kind` must be `tested_consequence`, `tested_explanation` or `unexpected_interaction` to qualify. Exclude `description_only`, `predictable`, `speculation_only` and `vetoed` regardless of points. Include a `reason` with six distinct words for each exclusion. A claim about fitness, intent, evolutionary origin or ecosystem recovery needs direct support.
- Give `discovery.scores` exactly five integers, each 0 absent, 1 partial or 2 strong. Score `surprise` for changing a plausible expectation, `stakes` for meaningful biological consequences, `evidence` for the actual measured payoff, `clarity` for immediate understanding and `retell` for a memorable standalone sentence. Set the row's `story` to their sum, minimum 1. The first three must each earn 2. Require at least 9/10 overall. Award no points for production quality.
- Score `science` from 1 to 10 on study fit, controls or appropriate comparison, replication and uncertainty, direct support and ecological interpretation, each worth 0–2. Require at least 8. Fatal flaws veto the claim regardless of totals. Rank survivors by 55% story plus 45% science. Break ties by higher science then alphabetical DOI. If none pass, search again. Leave the slot open while searching.

### Challenge the winning script

Before signing, get two distinct reviewers independent of the script author. Withhold scores and production plans. Give a fresh viewer only the narration first. Get their spontaneous takeaway and reason to tell a friend before asking for quotations. Give a separate science reviewer the paper, necessary supplements and proposed narration. Ask for the strongest reasonable objection, the evidence that answers it and the exact boundary the script must respect. A viewer who can only repeat a movement or superlative, a question left unanswered, or a decisive unsupported claim is a veto. Save the objection and decision. Revise a weak script and obtain new reviews, or mark the idea vetoed and rerank. Never change a failed review into a pass by renaming the reviewer.

Record `story_contest.reviews` before hashing the editorial source. Include the winning `doi`, `narration_sha256` computed with `automation.story_selection.narration_sha256(ep)`, and both objects below. The digest covers UTF-8 segment speech joined with one newline between segments. Changing any line requires fresh reviews. Record the author's stable credit in `production.script_author`. Use distinct, non-personal reviewer credits. Never invent a review.

- Both `scientist` and `viewer` require `reviewer`, `independent_from_script_author` set to true and `decision` set to `pass` to proceed.
- The scientist supplies `objection` (five distinct words), `support` (six, including a figure, table or results locator), and `boundary` (five).
- The viewer supplies `takeaway` (five distinct words, at most 25 words total) and `why_share` (five distinct words), in their own words. Also identify `stakes_quote` within the first 22 spoken words and a subsequent `result_quote` completed by halfway through the narration. Use separate, non-overlapping verbatim spans of at least four distinct words each. The result must answer the opening with observed evidence.

Bind the winner to the episode DOI and PMC or Europe PMC `evidence.full_text_url`. Keep `editorial_story.question`, `narrative_arc` and `closing_payoff` substantial (at least 3, 7 and 5 distinct words respectively) along with all pre-existing fields. Run `python automation/enforce_reels_only.py` before rendering. Check the winning episode and DOI again at queue cleanup and before either platform submission. Code verifies the record and script identity. Reviewers judge the science and the story.

In the independent final export review, record the time the stakes become clear and the first measured reveal under the existing story and payoff checks. Aim for a reason to care in the first three seconds. Require the measured contrast by halfway in the actual cut, with a legible comparison even on mute. Preserve denominators and uncertainty. Require the reviewer to retell what the study changes. A weak reveal, misleading illustration or failed retelling blocks release. Repair and independently review the new export. All existing release safeguards remain in force.

## Tell the story

Pick the form that best suits the discovery. Try spotting an animal and replaying its escape, changing one condition while holding the viewpoint still, or following a consequence from an everyday object into an ecosystem. Do not force a question on a stronger cold open. Give the first real payoff early. Reward viewers who stay with a second surprise or an experiment that separates two explanations. Tell them what happened to the organism and why that matters. Acknowledging a genuine mystery is a valid ending. Keep the species in the title or copy where it helps discovery. Write a natural Reel caption and a searchable Shorts title for the same approved MP4. Use one specific conversation prompt if relevant and supply study and licence credits. No padded hashtags, fabricated stakes or automatic follow request.

A cut should follow a movement, bridge two scales of the same feature or reveal the comparison. Hold when looking is the pleasure. Show the real action if rights permit. Use field_footage.extract_clip with a verified local asset, its timing and separate provenance receipt for new footage shots. Label study footage, reference imagery, replay, altered speed and reconstruction accurately. Never splice different animals into false continuity. Use animation for what the camera misses, with honest labels and physically legible geometry. Keep space around a moving animal. In every commissioned review ask a fresh viewer to retell what happened, what changed and what the study actually established. Repair the confusing part and review the exact export again.

## Living Proof is the approved identity

The viewer gets to make a discovery. Open inside a moving scene. A single physical detail should make someone curious before they hear the species name. Try to make the clue legible with the phone muted. If the story needs an invitation, name exactly what to watch. Let the first action land quickly and leave a second question open.

### Direct the film

- Begin at animal scale. Let highlights rake across a textured surface, give water or air depth and make the direction of movement easy to follow. Use deep green or blue shadows, warm natural colour and one lime accent on the clue. Protect the original small brand mark, clean sentence-case captions, voice and breathing room. Move a caption out of the action when needed.
- Follow something the eye already cares about across a cut. Match a droplet to a drain, an animal's gaze to a threat or an impact to the same event in the authors' recording. Show a wide view before a close crop if a viewer could lose their bearings. Give the important action time. Drop the sound at a genuine change. Prefer an original, precisely timed contact, ripple, wingbeat or rustle over a stock transition. No purchased or uncleared sound. Silence can carry the prediction.
- Stand behind the comparison. Look for an authorised original movie or image in the primary study and assess its readability. Use the most revealing seconds if the rights and identity hold. Mark it on screen. Show the difference in a repeated view with the same scale, labels and denominator where justified. Distinguish exposure, subsequent observation and measured outcome. Do not treat symptom footage as observed mortality. Keep all generalisations inside the evidence. A measured rate gets its own clear payoff even when its comparison is zero.
- Recognisable does not mean identical. Use the experiment, animal and location to choose the camera move and rhythm. Give every film a different world. Use a short replay only if it reveals something new. Close on an animal or an everyday place the viewer will now see differently. Trim out the second explanation of a joke, a generic call to follow or an extra title card.
- Watch the entire final export muted, then with audio. Can a new viewer point to the source of the surprise, describe what changed and retell why it matters? If the answer hinges on small print, fix the picture or rewrite the line. Never use public view counts as evidence of completion. Review retention and sends at matched ages on each platform and use a specific weak moment to guide the next episode.

### Make and publish without routine owner approval

For every new episode, use the native 1080 × 1920, 24 fps cinema build described in scripts/cinema/README.md. Produce original study-specific moving geometry and truthful evidence shots. Write the new versioned scene program in scripts/cinema, attach its digest and match the topic, version and DOI. Use the real logo, aligned neural narration, restrained original effects and readable disclosure labels. Preserve existing source, evidence, release, rights and editorial gates. Secure independent exact-film review before release. If a render or review fails, repair it and review the new bytes independently. Do not fall back to a generic renderer. No approval request for ordinary creative decisions.

Publish each new release's research record to the bio archive before scheduling it. Check the live page, working primary DOI and full-text links, exact claim locations, limitations, credit/licence links and media access. Keep the citation and links even when third-party PDF redistribution is unavailable. Attach verified social links after confirmed publication. Notify only under the existing rules. Leave already approved and reserved episodes intact.

### Two examples, one identity

The pitcher plant shows why a wet lid and an impact are different explanations. The coho example follows ordinary rain to two experimentally different outcomes. Both underlying papers are eligible to enter the normal contest. These short review files are creative references only. Rebuild any winning story as an independently checked native release with its own evidence page. Neither preview is a calendar reservation. Field Notes and After Dark were alternative treatments, not rotating templates.
