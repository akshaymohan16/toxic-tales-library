"""Regression cases for forward-only story contests. All identifiers here are fixtures."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

if __package__:
    from .story_selection import validate_contests
    from .enforce_reels_only import run
else:
    from story_selection import validate_contests
    from enforce_reels_only import run


def lead(n):
    return {"doi": f"10.1234/lead{n}", "pmcid": f"PMC{100+n}", "topic": f"flower trigger {n}",
            "story": 9 if n == 1 else 8, "science": 8,
            "hook": f"Which flower opens at {n}?",
            "finding": f"The petals opened early in group {n}.",
            "limit": f"Rain was excluded from site {n}.",
            "visual": f"Replay the instant flower {n} opens.",
            "viewer": f"Let viewers predict the visiting bee at site {n}.",
            "scientist": f"Compare controlled changes against wild populations in trial {n}."}


def episode(n=22, pick=1, ids=range(1, 7)):
    return {"id": f"TT-{n:03}", "production": {"renderer": "nature-motion-10"},
            "doi": lead(pick)["doi"], "evidence": {"full_text_url":
            "https://pmc.ncbi.nlm.nih.gov/articles/" + lead(pick)["pmcid"] + "/"},
            "story_contest": {"candidates": [lead(i) for i in ids],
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
        self.assertEqual(self.check(), {"doi": "10.1234/lead1", "weighted_score": 8.55,
                                        "screened": 6, "fresh": 2})
        self.rows[1]["story"], self.rows[1]["science"] = 9, 8
        self.rows.reverse()
        self.assertEqual(self.check()["doi"], "10.1234/lead1")

    def test_floor_beats_high_weighted_score(self):
        self.rows[0].update(story=10, science=6)
        self.rows[1].update(story=7, science=10)
        with self.assertRaisesRegex(ValueError, "best eligible paper 10.1234/lead3"):
            self.check()
        for row in self.rows:
            row.update(story=7)
        with self.assertRaisesRegex(ValueError, "quality floors"):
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

    def test_unapproved_pilot_cannot_win(self):
        self.rows[0].update(doi="10.1371/journal.pone.0038951", pmcid="PMC3374759")
        self.ep["doi"] = self.rows[0]["doi"]
        self.ep["evidence"]["full_text_url"] = "https://pmc.ncbi.nlm.nih.gov/articles/PMC3374759/"
        with self.assertRaisesRegex(ValueError, "Pilot held"):
            self.check()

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
                put(f"episodes/tt-{n:03}.json", {"id": f"TT-{n:03}"})
            self.assertEqual(run(root)["decision"], "pass")
            put("automation/story_leads.json", self.slate)
            put("automation/published.json", {"posts": []})
            path = put("episodes/tt-022.json", self.ep)
            before = path.read_bytes()
            self.assertEqual(run(root)["story_contests"]["TT-022"]["fresh"], 2)
            self.assertEqual(path.read_bytes(), before)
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
