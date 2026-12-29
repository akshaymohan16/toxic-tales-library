"""Synthetic contest fixtures plus the previously accepted guppy pitch."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from datetime import datetime

if __package__:
    from .story_selection import narration_sha256, validate_contests
    from .enforce_reels_only import run
else:
    from story_selection import narration_sha256, validate_contests
    from enforce_reels_only import run


def lead(n):
    return {"doi": f"10.1234/lead{n}", "pmcid": f"PMC{100+n}", "topic": f"flower trigger {n}",
            "story": 10 if n == 1 else 9, "science": 8,
            "discovery": {"kind": "tested_consequence",
                "expectation": f"The bees should wait for the late flowers in plot {n}.",
                "comparison": f"Earlier openings attracted twice as many pollinators in trial {n}.",
                "consequence": f"Late flowers missed pollinators at site {n}.",
                "scores": {"surprise": 2, "stakes": 2, "evidence": 2,
                           "clarity": 2, "retell": 2 if n == 1 else 1}},
            "hook": f"Which flower opens at {n}?",
            "finding": f"The petals opened early in group {n}.",
            "limit": f"Rain was excluded from site {n}.",
            "visual": f"Replay the instant flower {n} opens.",
            "viewer": f"Let viewers predict the visiting bee at site {n}.",
            "scientist": f"Compare controlled changes against wild populations in trial {n}."}


def episode(n=22, pick=1, ids=range(1, 7)):
    production = {"renderer": "nature-motion-10", "script_author": "test-author", "segments": [
        {"speech": "Can opening late cost a flower its visitors?"},
        {"speech": "Early flowers attracted twice as many bees."},
        {"speech": "Researchers watched the two plots all morning."},
        {"speech": "Yet we still cannot tell how many seeds those flowers will produce."}]}
    reviews = {"doi": lead(pick)["doi"], "narration_sha256": narration_sha256({"production": production}),
               "scientist": {"reviewer": "test-editor", "decision": "pass",
                   "independent_from_script_author": True,
                   "objection": "Could the difference simply reflect longer observation?",
                   "support": "Table four compares visitor counts per equal observation period.",
                   "boundary": "Visitor counts do not measure seed production."},
               "viewer": {"reviewer": "test-reader", "decision": "pass",
                   "independent_from_script_author": True,
                   "takeaway": "The late flowers got only half the visits.",
                   "why_share": "I expected the bees to wait around.",
                   "stakes_quote": "cost a flower its visitors",
                   "result_quote": "Early flowers attracted twice as many bees."}}
    return {"id": f"TT-{n:03}", "production": production,
            "doi": lead(pick)["doi"], "evidence": {"full_text_url":
            "https://pmc.ncbi.nlm.nih.gov/articles/" + lead(pick)["pmcid"] + "/"},
            "story_contest": {"candidates": [lead(i) for i in ids], "reviews": reviews,
                "comparison": "An opening flower shows the timing difference more clearly than pollen alone.",
                "novelty": "Earlier films asked about predators while this one shows the pollinator."},
            "editorial_story": {"question": "Which blossom opens first?",
                "narrative_arc": "Follow a bee as its usual flower misses the morning sunlight.",
                "closing_payoff": "The bee visited the earlier flowers first."}}


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.ep = episode()
        self.slate = [lead(i) for i in range(1, 5)]
        self.rows = self.ep["story_contest"]["candidates"]

    def check(self, *others, posts=()):
        return validate_contests([*others, self.ep], self.slate, posts)["TT-022"]

    def test_scoring_and_casefolded_doi_tie(self):
        self.rows[1]["science"] = 9
        self.ep["doi"] = self.ep["doi"].upper()
        self.assertEqual(self.check(), {"doi": "10.1234/lead1", "weighted_score": 9.1,
                                        "screened": 6, "fresh": 2})
        self.rows[1]["story"], self.rows[1]["science"] = 10, 8
        self.rows[1]["discovery"]["scores"]["retell"] = 2
        self.rows.reverse()
        self.assertEqual(self.check()["doi"], "10.1234/lead1")

    def test_floor_beats_high_weighted_score(self):
        self.rows[0].update(story=10, science=7)
        self.rows[1].update(story=8, science=10)
        self.rows[1]["discovery"]["scores"]["clarity"] = 1
        with self.assertRaisesRegex(ValueError, "best eligible paper 10.1234/lead3"):
            self.check()
        for row in self.rows:
            row.update(science=7)
        with self.assertRaisesRegex(ValueError, "quality floors"):
            self.check()

    def test_guppy_rejected_even_with_perfect_scores_and_no_archive_match(self):
        # Isolate the discovery test from the separate coverage/duplicate check.
        fish = self.rows[0]
        fish.update(doi="10.1371/journal.pone.0061617", pmcid="PMC3629028",
                    topic="Poecilia reticulata aerial launch", story=10, science=10,
                    hook="What happens before takeoff?",
                    finding="Guppies backed up before jumping out of the water.",
                    limit="The experiment did not measure dispersal success.")
        self.ep["doi"] = self.ep["story_contest"]["reviews"]["doi"] = fish["doi"]
        self.ep["evidence"]["full_text_url"] = "https://pmc.ncbi.nlm.nih.gov/articles/PMC3629028/"
        fish["discovery"].update(expectation="A fish might accelerate directly forward.",
            comparison="Video shows a short reverse movement before the launch.",
            consequence="No survival or dispersal benefit was tested.",
            reason="A preparatory movement alone cannot settle why fish jump.")
        for kind in ("description_only", "predictable", "speculation_only", "vetoed"):
            fish["discovery"]["kind"] = kind
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "best eligible paper 10.1234/lead2"):
                self.check()

    def test_no_visual_or_science_bonus_overrides_a_weak_discovery(self):
        for factor in ("surprise", "stakes", "evidence"):
            self.rows[0] = lead(1)
            self.rows[0].update(story=9, science=10)
            self.rows[0]["discovery"]["scores"][factor] = 1
            with self.subTest(factor=factor), self.assertRaisesRegex(ValueError, "best eligible paper"):
                self.check()

    def test_missing_or_inflated_scorecard(self):
        for field in ("scores", "kind", "expectation", "comparison", "consequence"):
            self.rows[0] = lead(1)
            del self.rows[0]["discovery"][field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.check()
        for value in (1, 3, True):
            self.rows[0] = lead(1)
            self.rows[0]["discovery"]["scores"]["evidence"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "five discovery"):
                self.check()

    def test_review_veto_staleness_and_spoken_evidence(self):
        for role, field, invalid in (
                ("scientist", "decision", "reject"), ("viewer", "decision", "reject"),
                ("scientist", "support", "TODO"), ("viewer", "reviewer", "TEST editor"),
                ("scientist", "reviewer", "TEST author"), ("viewer", "independent_from_script_author", False),
                ("viewer", "result_quote", "opening late cost a flower its visitors"),
                ("viewer", "takeaway", " ".join(str(i) for i in range(26))),
                ("viewer", "stakes_quote", "how many seeds those flowers will produce"),
                ("viewer", "result_quote", "the two plots all morning"),
                ("viewer", "result_quote", "The plants had many more offspring")):
            self.ep = episode()
            self.ep["story_contest"]["reviews"][role][field] = invalid
            with self.subTest(role=role, field=field), self.assertRaises(ValueError):
                self.check()
        self.ep = episode()
        self.ep["production"]["segments"][-1]["speech"] += " Or did they?"
        with self.assertRaisesRegex(ValueError, "stale"):
            self.check()
        del self.ep["story_contest"]["reviews"]
        with self.assertRaisesRegex(ValueError, "winning DOI"):
            self.check()

    def test_empty_or_borrowed_rationale_invalid_even_for_loser(self):
        for key in ("viewer", "scientist", "hook", "visual", "finding", "limit", "topic"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.rows[-1][key] = self.rows[0][key]
                self.check()
            self.rows[-1] = lead(6)
        for obj, key in [(self.ep["story_contest"], "novelty"), (self.ep["story_contest"], "comparison"),
                         (self.ep["editorial_story"], "narrative_arc")]:
            old = obj[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                obj[key] = "TBD"
                self.check()
            obj[key] = old

    def test_invalid_lead_or_duplicate(self):
        for changes in ({"story": True}, {"science": 8.5}, {"science": 11}, {"story": 0},
                        {"doi": "10.1234/LEAD2"}, {"pmcid": "PMC102"}, {"pmcid": "PMC"},
                        {"doi": "https://example.org"}, {"topic": "Sleep in spiders"},
                        {"pmcid": "PMC9388130"}):
            self.rows[-1] = {**lead(6), **changes}
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.check()
        self.rows.pop()
        with self.assertRaisesRegex(ValueError, "six"):
            self.check()

    def test_archive_source_and_ledger_exclude_even_an_unselected_paper(self):
        with self.assertRaisesRegex(ValueError, "already covered"):
            self.check({"id": "TT-021", "doi": lead(6)["doi"]})
        with self.assertRaisesRegex(ValueError, "already covered"):
            self.check(posts=[{"episode_id": "TT-005", "doi": lead(3)["doi"]}])
        self.ep["evidence"]["full_text_url"] = "https://example.com/articles/PMC101/"
        with self.assertRaisesRegex(ValueError, "full-text URL"):
            self.check()

    def test_growth_and_future_winners_do_not_rewrite_old_decisions(self):
        self.slate.append({**lead(5), "from_episode": "TT-023"})
        later = episode(23, 2, range(2, 8))
        with self.assertRaisesRegex(ValueError, "TT-023: need two fresh"):
            self.check(later)
        later["story_contest"]["candidates"].append(lead(8))
        self.assertEqual(self.check(later, posts=[{"episode_id": "TT-023", "doi": lead(2)["doi"]}])["fresh"], 2)
        later["story_contest"]["candidates"][-1]["topic"] = lead(1)["topic"]
        with self.assertRaisesRegex(ValueError, "already covered"):
            self.check(later)

    def test_lead_slate_and_identity_integrity(self):
        self.slate.append(lead(5))
        with self.assertRaisesRegex(ValueError, "two fresh"):
            self.check()
        self.rows[4]["pmcid"] = "PMC789"
        with self.assertRaisesRegex(ValueError, "pair conflicts"):
            self.check()

    def test_approved_format_allows_pilot_paper_to_compete(self):
        self.rows[0].update(doi="10.1371/journal.pone.0038951", pmcid="PMC3374759")
        self.ep["doi"] = self.rows[0]["doi"]
        self.ep["story_contest"]["reviews"]["doi"] = self.ep["doi"]
        self.ep["evidence"]["full_text_url"] = "https://pmc.ncbi.nlm.nih.gov/articles/PMC3374759/"
        self.assertEqual(self.check()["doi"], self.ep["doi"])

    def test_enforcer_runs_before_queue_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def put(path, data):
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(data))
                return target
            put("automation/config.json", {"slots": {"tuesday": "REEL", "friday": "REEL"},
                "target_weekly_posts": {"reels": 2, "carousel": 0},
                "target_weekly_destination_posts": {"instagram": 2, "youtube": 2, "total": 4},
                "first_reels_only_publication": "2026-11-17T10:00:00+01:00"})
            for n in range(1, 22):
                if n == 17:
                    continue
                put(f"episodes/tt-{n:03}.json", {"id": f"TT-{n:03}"})
            self.assertEqual(run(root)["decision"], "pass")
            put("automation/story_leads.json", self.slate)
            put("automation/published.json", {"posts": []})
            path = put("episodes/tt-022.json", self.ep)
            before = path.read_bytes()
            self.assertEqual(run(root)["story_contests"]["TT-022"]["fresh"], 2)
            self.assertEqual(path.read_bytes(), before)
            now = datetime.fromisoformat("2026-12-29T11:00:00+01:00")
            row = {"id": "TT-022-REEL", "episode_id": "TT-022", "format": "REEL",
                   "doi": self.ep["doi"].upper(), "quality_released": True,
                   "scientifically_reviewed": True, "publication_date": "2027-01-05T10:00:00+01:00"}
            queue = put("site/publish-queue.json", [row])
            self.assertEqual(run(root, sanitize=True, now=now)["queue_count"], 1)
            for fields in ({"doi": ""}, {"doi": lead(2)["doi"]}, {"episode_id": "TT-021"},
                           {"episode_id": "TT-017", "id": "TT-017-REEL"},
                           {"episode_id": "TT-023", "id": "TT-023-REEL"}):
                candidate = {**row, **fields}
                put("site/publish-queue.json", [candidate])
                with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, "queue"):
                    run(root, sanitize=True, now=now)
                self.assertEqual(json.loads(queue.read_text()), [candidate])
            queue = put("site/publish-queue.json", [{"id": "preserve"}])
            invalid = copy.deepcopy(self.ep)
            del invalid["story_contest"]
            put("episodes/tt-022.json", invalid)
            for sanitize in [False, True]:
                with self.assertRaisesRegex(ValueError, "six"):
                    run(root, sanitize=sanitize)
                self.assertEqual(json.loads(queue.read_text()), [{"id": "preserve"}])


if __name__ == "__main__":
    unittest.main()
