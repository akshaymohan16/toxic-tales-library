"""Deterministic tests for future week, overdue, duplicates and missing QA."""
import copy
import hashlib
import json
import io
import urllib.error
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from automation.verify_readiness import (audit, target_week, month_budget, ZONE,
                                        YOUTUBE_CHANNEL, metadata_digest, release_check,
                                        quota_observation,
                                        thumbnail_warning_publicly_verified,
                                        check_short_public_metadata)

DATES = ["2026-11-17T10:00:00+01:00", "2026-11-20T10:00:00+01:00"]


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.save("automation/config.json", {
            "allowed_repository": "akshaymohan16/toxic-tales-library",
            "metricool_brand_id": "7937614", "timezone": "Europe/Vienna",
            "publishing_paused": False, "monthly_publication_cap": 20})
        self.save("automation/publisher-status.json", {
            "updated_at": "2026-11-16T09:20:00+01:00"})
        releases = {}
        for ep in ("TT-101", "TT-102"):
            self.save("episodes/" + ep.lower() + ".json",
                      {"id": ep, "doi": "10.1111/" + ep,
                       "evidence_file": "evidence/" + ep.lower() + ".md",
                       "production": {"renderer": "nature-branded-9"}})
            file = self.root / "evidence" / (ep.lower() + ".md")
            file.parent.mkdir(exist_ok=True)
            file.write_text("Full original paper record", encoding="utf-8")
            releases[ep] = {
                "decision": "release", "fingerprint": "fp-" + ep,
                "files": {"media/" + ep + ".mp4": "sha-" + ep},
                "final_editorial_review": {"decision": "pass"},
                "branding_review": {"decision": "pass"}}
        self.save("quality/releases.json", releases)
        self.save("automation/published.json", {"posts": [
            self.post("TT-101-REEL", "TT-101", "REEL", DATES[0]),
            self.post("TT-102-REEL", "TT-102", "REEL", DATES[1])]})

    def save(self, rel, value):
        file = self.root / rel
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(value), encoding="utf-8")

    def post(self, pid, ep, fmt, date):
        return {"post_id": pid, "episode_id": ep, "doi": "10.1111/" + ep,
                "format": fmt, "publication_date": date, "status": "scheduled",
                "provider_status": "PENDING", "metricool_id": pid,
                "metricool_uuid": "uuid-" + pid,
                "planner_url": "https://app.metricool.com/planner?id=" + pid,
                "auto_publish": True, "draft": False,
                "release_fingerprint": "fp-" + ep,
                "source_files_sha256": {"media/" + ep + ".mp4": "sha-" + ep}}

    def readposts(self):
        return json.loads((self.root / "automation/published.json").read_text())["posts"]

    def check(self, instant="2026-11-16T11:00:00+01:00"):
        return audit(self.root, datetime.fromisoformat(instant))

    def test_complete_monday_passes(self):
        self.assertTrue(self.check()["ok"], self.check()["errors"])
        self.assertEqual(len(self.check()["slots"]), 2)

    def test_missing_friday_fails(self):
        self.save("automation/published.json", {"posts": self.readposts()[:1]})
        self.assertFalse(self.check()["ok"])
        self.assertIn("friday", " ".join(self.check()["errors"]))

    def test_prior_week_pending_post_stays_overdue(self):
        posts = self.readposts()
        posts[0]["publication_date"] = "2026-11-10T10:00:00+01:00"
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("overdue after 3h", " ".join(self.check()["errors"]))

    def test_overdue_requires_real_publication_receipt(self):
        self.assertFalse(self.check("2026-11-17T14:15:00+01:00")["ok"])
        p = self.readposts()
        p[0].update(status="published", provider_status="PUBLISHED",
                    public_url="https://www.instagram.com/reel/verified/")
        self.save("automation/published.json", {"posts": p})
        self.assertTrue(self.check("2026-11-17T14:15:00+01:00")["ok"])

    def test_duplicate_doi_and_time_fail(self):
        p = self.readposts()
        p.append({**p[0], "post_id": "TT-101-REEL-B", "metricool_uuid": "fresh-uuid"})
        self.save("automation/published.json", {"posts": p})
        self.assertFalse(self.check()["ok"])

    def test_revoked_access_blocks_even_with_all_reservations(self):
        path = "automation/publisher-status.json"
        status = json.loads((self.root / path).read_text())
        self.assertTrue(self.check()["ok"])
        status["provider_access"] = {"instagram": {"state": "reconnect_required"}}
        self.save(path, status)
        self.assertIn("instagram publishing access revoked", " ".join(self.check()["errors"]))
        status["provider_access"]["instagram"]["state"] = "reconnected"
        self.save(path, status)
        self.assertTrue(self.check()["ok"])
        self.assertFalse(self.check("2026-11-17T14:15:00+01:00")["ok"])

    def test_stale_publisher_fails(self):
        self.save("automation/publisher-status.json",
                  {"updated_at": "2026-11-12T10:00:00+01:00"})
        self.assertFalse(self.check()["ok"])

    def test_media_mismatch_fails(self):
        p = self.readposts()
        p[0]["source_files_sha256"]["media/TT-101.mp4"] = "wrong"
        self.save("automation/published.json", {"posts": p})
        self.assertFalse(self.check()["ok"])

    def test_sunday_preproduction_suppressed(self):
        t = datetime.fromisoformat("2026-11-15T12:00:00+01:00")
        self.assertIsNone(target_week(t))
        self.save("automation/publisher-status.json",
                  {"updated_at": "2026-11-15T10:15:00+01:00"})
        self.assertTrue(audit(self.root, t)["ok"])


class YouTubeReadinessTests(ReadinessTests):
    def setUp(self):
        super().setUp()
        config = json.loads((self.root / "automation/config.json").read_text())
        config["youtube"] = {"enabled": True, "channel_id": YOUTUBE_CHANNEL,
                             "weekly_shorts": 2, "source_slots": ["tuesday", "friday"],
                             "made_for_kids": False, "privacy": "PUBLIC"}
        self.save("automation/config.json", config)
        self.save("automation/publisher-status.json", {
            "updated_at": "2026-11-16T09:20:00+01:00",
            "quota": {"observed_at": "2026-11-16T09:20:00+01:00",
                      "observed_used": 3, "month": "2026-11",
                      "observed_published_post_ids": [],
                      "observation_basis": "Metricool planner counter"}})
        posts = self.readposts()
        short = self.post("TT-101-YOUTUBE-SHORT", "TT-101", "SHORT", DATES[0])
        short.update(platform="youtube", source_post_id="TT-101-REEL",
                     youtube_channel_id=YOUTUBE_CHANNEL,
                     youtube={"title": "A scientific story | Toxic Tales",
                              "description": "Research: 10.1111/TT-101\n"
                              "https://akshaymohan16.github.io/toxic-tales-library/sources/tt-101.html",
                              "made_for_kids": False, "privacy": "PUBLIC",
                              "is_ai_generated": True,
                              "review_decision": "pass", "rights_review_decision": "pass",
                              "reviewed_release_fingerprint": "fp-TT-101",
                              "source_video_sha256": "sha-TT-101"})
        short["youtube"]["metadata_sha256"] = metadata_digest(short)
        short["metricool_media_urls"] = ["https://static.metricool.com/planner/tt-101.mp4"]
        short["metricool_media_sha256"] = {short["metricool_media_urls"][0]: "sha-TT-101"}
        short["schedule_readback_verified"] = True
        short["provider_readback_checked_at"] = "2026-11-16T09:20:00+01:00"
        short["provider_readback"] = {
            "id": short["metricool_id"], "uuid": short["metricool_uuid"],
            "text": short["youtube"]["description"], "media": short["metricool_media_urls"],
            "providers": [{"network": "youtube", "status": "PENDING"}],
            "autoPublish": True, "draft": False,
            "publicationDate": {"dateTime": "2026-11-17T10:00:00", "timezone": "Europe/Vienna"},
            "youtubeData": {"title": short["youtube"]["title"], "type": "short",
                            "privacy": "public", "madeForKids": False,
                            "isAiGeneratedContent": True}}
        posts.append(short)
        friday = json.loads(json.dumps(short).replace("TT-101", "TT-102")
                            .replace("tt-101", "tt-102").replace("2026-11-17", "2026-11-20"))
        friday["youtube"]["metadata_sha256"] = metadata_digest(friday)
        posts.append(friday)
        self.save("automation/published.json", {"posts": posts})

    def test_complete_monday_passes(self):
        report = self.check()
        self.assertTrue(report["ok"], report["errors"])
        self.assertEqual(len(report["slots"]), 4)
        self.assertEqual(report["monthly_budgets"][0]["published_used"], 3)
        self.assertEqual(report["monthly_budgets"][0]["unfilled_instagram_reservations"], 2)

    def test_overdue_requires_real_publication_receipt(self):
        posts = self.readposts()
        posts[0].update(status="published", provider_status="PUBLISHED",
                        public_url="https://www.instagram.com/reel/verified/")
        posts[2].update(status="published", provider_status="PUBLISHED",
                        public_url="https://www.youtube.com/shorts/abcdefghijk")
        posts[2]["provider_readback"]["providers"] = [{
            "network": "youtube", "status": "PUBLISHED", "publicUrl": posts[2]["public_url"]}]
        self.save("automation/published.json", {"posts": posts})
        report = self.check("2026-11-17T14:15:00+01:00")
        self.assertFalse(report["ok"])
        self.assertIn("live video/channel verification missing", " ".join(report["errors"]))
        posts[2]["live_verification"] = {
            "checked_at": "2026-11-17T10:15:00+01:00", "decision": "pass",
            "channel_id": YOUTUBE_CHANNEL, "url": posts[2]["public_url"]}
        self.save("automation/published.json", {"posts": posts})
        report = self.check("2026-11-17T14:15:00+01:00")
        self.assertTrue(report["ok"], report["errors"])

    def test_missing_youtube_fails_without_hiding_instagram(self):
        self.save("automation/published.json", {"posts": self.readposts()[:2]})
        report = self.check()
        self.assertFalse(report["ok"])
        self.assertIn("tuesday_youtube", " ".join(report["errors"]))
        self.assertEqual([r["post_id"] for r in report["slots"][:2]],
                         ["TT-101-REEL", "TT-102-REEL"])

    def test_provider_utc_z_timestamp_is_valid(self):
        posts = self.readposts()
        posts[2]["provider_readback_checked_at"] = "2026-11-16T08:20:00Z"
        self.save("automation/published.json", {"posts": posts})
        self.assertTrue(self.check()["ok"], self.check()["errors"])

    def test_same_video_on_two_networks_is_allowed_but_duplicate_youtube_is_not(self):
        self.assertTrue(self.check()["ok"])
        posts = self.readposts()
        posts.append({**posts[2], "post_id": "DUPLICATE", "metricool_uuid": "different"})
        self.save("automation/published.json", {"posts": posts})
        errors = " ".join(self.check()["errors"])
        self.assertIn("Duplicate DOI+video within youtube", errors)
        self.assertIn("Duplicate video bytes within youtube", errors)

    def test_wrong_channel_or_source_cannot_release_short(self):
        for key, value in (("youtube_channel_id", "different-channel"),
                           ("source_post_id", "TT-102-REEL")):
            with self.subTest(key=key):
                posts = self.readposts()
                original = posts[2][key]
                posts[2][key] = value
                self.save("automation/published.json", {"posts": posts})
                self.assertFalse(self.check()["ok"])
                posts[2][key] = original
                self.save("automation/published.json", {"posts": posts})

    def test_wrong_audience_privacy_or_stale_rights_review_blocks(self):
        for key, value in (("made_for_kids", True), ("privacy", "PRIVATE"),
                           ("rights_review_decision", "pending"),
                           ("reviewed_release_fingerprint", "stale"),
                           ("source_video_sha256", "stale"),
                           ("title", ""), ("description", "No citation")):
            with self.subTest(key=key):
                posts = self.readposts()
                original = posts[2]["youtube"][key]
                posts[2]["youtube"][key] = value
                self.save("automation/published.json", {"posts": posts})
                self.assertFalse(self.check()["ok"])
                posts[2]["youtube"][key] = original
                self.save("automation/published.json", {"posts": posts})

    def test_saturday_youtube_is_not_an_extra_slot(self):
        posts = self.readposts()
        posts[2]["publication_date"] = "2026-11-21T10:00:00+01:00"
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("Tuesday/Friday 10:00 slot", " ".join(self.check()["errors"]))

    def test_changed_description_invalidates_metadata_review(self):
        posts = self.readposts()
        posts[2]["youtube"]["description"] += " New claim."
        posts[2]["provider_readback"]["text"] = posts[2]["youtube"]["description"]
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("metadata changed since its review", " ".join(self.check()["errors"]))

    def test_synthetic_disclosure_removal_or_provider_mismatch_blocks(self):
        for value in (None, False):
            with self.subTest(value=value):
                posts = self.readposts()
                if value is None:
                    posts[2]["youtube"].pop("is_ai_generated")
                else:
                    posts[2]["youtube"]["is_ai_generated"] = value
                self.save("automation/published.json", {"posts": posts})
                errors = " ".join(self.check()["errors"])
                self.assertIn("synthetic-media disclosure missing", errors)
                self.assertIn("metadata changed since its review", errors)
                posts[2]["youtube"]["is_ai_generated"] = True
                self.save("automation/published.json", {"posts": posts})
        posts = self.readposts()
        posts[2]["provider_readback"]["youtubeData"]["isAiGeneratedContent"] = False
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("provider readback does not match", " ".join(self.check()["errors"]))
        del posts[2]["provider_readback"]["youtubeData"]["isAiGeneratedContent"]
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("provider readback does not match", " ".join(self.check()["errors"]))

    def test_youtube_item_cannot_include_instagram_destination(self):
        posts = self.readposts()
        posts[2]["provider_readback"]["providers"].append({"network": "instagram", "status": "PENDING"})
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("provider readback does not match", " ".join(self.check()["errors"]))

    def test_readback_settings_or_hosted_bytes_mismatch_fails(self):
        for key, value in (("madeForKids", True), ("title", "Different"), ("privacy", "private")):
            with self.subTest(key=key):
                posts = self.readposts()
                original = posts[2]["provider_readback"]["youtubeData"][key]
                posts[2]["provider_readback"]["youtubeData"][key] = value
                self.save("automation/published.json", {"posts": posts})
                self.assertIn("provider readback does not match", " ".join(self.check()["errors"]))
                posts[2]["provider_readback"]["youtubeData"][key] = original
                self.save("automation/published.json", {"posts": posts})
        posts = self.readposts()
        posts[2]["metricool_media_sha256"] = {}
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("hosted YouTube media hash verification missing", " ".join(self.check()["errors"]))

    def test_future_week_duplicate_is_caught_on_sunday(self):
        posts = self.readposts()
        posts.append({**posts[2], "post_id": "UNCERTAIN-SECOND",
                      "status": "submission_uncertain", "publication_date": "2026-11-24T10:00:00+01:00"})
        posts.append({**posts[2], "post_id": "UNCERTAIN-THIRD",
                      "status": "submission_uncertain", "publication_date": "2026-11-24T10:00:00+01:00"})
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("More than one YouTube destination reserved", " ".join(self.check()["errors"]))

    def test_bad_source_date_or_files_reports_failure_without_crashing(self):
        for key, value in (("publication_date", "nonsense"), ("source_files_sha256", None)):
            with self.subTest(key=key):
                posts = self.readposts()
                original = posts[0][key]
                posts[0][key] = value
                self.save("automation/published.json", {"posts": posts})
                self.assertFalse(self.check()["ok"])
                posts[0][key] = original
                self.save("automation/published.json", {"posts": posts})

    def test_published_without_a_real_video_url_fails(self):
        posts = self.readposts()
        posts[2].update(status="published", provider_status="PUBLISHED",
                        public_url="https://www.youtube.com/channel/" + YOUTUBE_CHANNEL)
        posts[2]["provider_readback"]["providers"] = [{
            "network": "youtube", "status": "PUBLISHED", "publicUrl": posts[2]["public_url"]}]
        posts[2]["live_verification"] = {
            "checked_at": "2026-11-17T10:15:00+01:00", "decision": "pass",
            "channel_id": YOUTUBE_CHANNEL, "url": posts[2]["public_url"]}
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("missing PUBLISHED status/live URL", " ".join(self.check()["errors"]))

    def test_counter_missing_stale_or_wrong_month_fails(self):
        for observed_at, month in (("2026-11-12T10:00:00+01:00", "2026-11"),
                                    ("2026-11-16T09:20:00+01:00", "2026-10")):
            self.save("automation/publisher-status.json", {
                "updated_at": "2026-11-16T09:20:00+01:00",
                "quota": {"observed_used": 3, "observed_at": observed_at,
                          "observed_published_post_ids": [],
                          "month": month, "observation_basis": "Metricool planner counter"}})
            self.assertIn("planner counter observation required", " ".join(self.check()["errors"]))

    def test_cap_includes_remaining_unscheduled_instagram_dates(self):
        state = json.loads((self.root / "automation/publisher-status.json").read_text())
        state["quota"]["observed_used"] = 14
        self.save("automation/publisher-status.json", state)
        report = self.check()
        self.assertEqual(report["monthly_budgets"][0]["projected"], 22)
        self.assertFalse(report["ok"])
        self.assertIn("protected remaining Instagram", " ".join(report["errors"]))

    def test_rejected_episode_cannot_be_revived_on_youtube(self):
        posts = self.readposts()
        posts[2]["episode_id"] = "TT-003"
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("Rejected TT-003", " ".join(self.check()["errors"]))

    def test_sunday_preproduction_suppressed(self):
        # Sunday can be missing next week's Short, but actual existing receipts
        # and today's provider counter must still pass their safety checks.
        self.save("automation/published.json", {"posts": self.readposts()[:2]})
        self.save("automation/publisher-status.json", {
            "updated_at": "2026-11-15T10:15:00+01:00",
            "quota": {"observed_used": 3, "observed_at": "2026-11-15T10:15:00+01:00",
                      "observed_published_post_ids": [],
                      "month": "2026-11", "observation_basis": "Metricool planner counter"}})
        self.assertTrue(self.check("2026-11-15T12:00:00+01:00")["ok"])


class MotionReadinessTests(ReadinessTests):
    def setUp(self):
        super().setUp()
        # Use the same canonical hash helpers as the rendering pipeline; the
        # watchdog itself intentionally requires only Python's standard library.
        from scripts.editorial_gate import editorial_source_sha256
        from scripts.motion_spec import motion_spec_sha256
        episode = json.loads((self.root / "episodes/tt-101.json").read_text())
        evidence = self.root / episode["evidence_file"]
        evidence_sha = hashlib.sha256(evidence.read_bytes()).hexdigest()
        episode["script_author"] = "test script author"
        episode["production"].update(renderer="nature-motion-10",
            editorial_style="science-journalism", editorial_standard="story-first-v1",
            motion={"schema_version": 1, "evidence_sha256": evidence_sha})
        self.save("episodes/tt-101.json", episode)
        self.save("assets/branding/toxic-tales-logo.json", {"sha256": "approved-logo-sha"})
        releases = json.loads((self.root / "quality/releases.json").read_text())
        release = releases["TT-101"]
        release["evidence_sha256"] = evidence_sha
        source_sha = editorial_source_sha256(episode, evidence.read_text(encoding="utf-8"))
        identity = {key: copy.deepcopy(release[key]) for key in
                    ("fingerprint", "files", "evidence_sha256")}
        for key, standard in (("final_editorial_review", "story-first-v1"),
                               ("branding_review", "toxic-tales-branding-v1"),
                               ("motion_review", "toxic-tales-motion-v1")):
            release[key] = {**identity, "standard": standard, "decision": "pass",
                            "reviewer": "independent final export reviewer",
                            "reviewed_at": "2026-11-16T09:00:00+01:00",
                            "independent_from_script_author": True,
                            "reviewed_encoded_frames": True}
        release["final_editorial_review"]["source_sha256"] = source_sha
        release["branding_review"].update(logo_sha256="approved-logo-sha",
            **{key: True for key in ("reviewed_opening_frames", "reviewed_every_shot_and_transition",
                    "reviewed_final_frame", "reviewed_cover", "reviewed_phone_scale")})
        release["motion_review"].update(source_sha256=source_sha,
            motion_spec_sha256=motion_spec_sha256(episode),
            reviewed_every_shot_and_transition=True, reviewed_phone_scale=True,
            checks={key: {"decision": "pass", "finding": "Specific rendered observation",
                           "basis": "Exact encoded frame and original evidence record"}
                    for key in ("kinetic_text", "transitions", "ecological_motion",
                                "camera_motion", "evidence_bound_data", "caption_sync")})
        self.save("quality/releases.json", releases)

    def test_motion_receipts_pass_for_both_reel_and_short(self):
        self.assertTrue(self.check()["ok"], self.check()["errors"])
        releases = json.loads((self.root / "quality/releases.json").read_text())
        receipt = self.readposts()[0]
        for fmt in ("REEL", "SHORT"):
            errors = []
            release_check(self.root, {**receipt, "format": fmt}, releases, errors)
            self.assertEqual(errors, [])

    def test_motion_missing_stale_and_nonindependent_reviews_fail(self):
        releases = json.loads((self.root / "quality/releases.json").read_text())
        for review in ("final_editorial_review", "branding_review", "motion_review"):
            for key, value in (("decision", "hold"), ("files", {}),
                               ("fingerprint", "stale"), ("evidence_sha256", "stale"),
                               ("independent_from_script_author", False),
                               ("reviewer", "test script author")):
                altered = copy.deepcopy(releases)
                altered["TT-101"][review][key] = value
                self.save("quality/releases.json", altered)
                with self.subTest(review=review, field=key):
                    self.assertIn("motion film lacks current", " ".join(self.check()["errors"]))
        for key in ("source_sha256", "motion_spec_sha256"):
            altered = copy.deepcopy(releases)
            altered["TT-101"]["motion_review"][key] = "stale"
            self.save("quality/releases.json", altered)
            with self.subTest(motion_identity=key):
                self.assertFalse(self.check()["ok"])

    def test_motion_changed_source_evidence_logo_or_missing_observations_fail(self):
        source = self.root / "episodes/tt-101.json"
        episode = json.loads(source.read_text())
        changed = copy.deepcopy(episode)
        changed["production"]["new_claim"] = "Unreviewed source edit"
        self.save("episodes/tt-101.json", changed)
        self.assertFalse(self.check()["ok"])
        self.save("episodes/tt-101.json", episode)
        evidence = self.root / episode["evidence_file"]
        original = evidence.read_bytes()
        evidence.write_bytes(original + b"changed evidence")
        self.assertFalse(self.check()["ok"])
        evidence.write_bytes(original)
        self.save("assets/branding/toxic-tales-logo.json", {"sha256": "different-logo"})
        self.assertFalse(self.check()["ok"])
        self.save("assets/branding/toxic-tales-logo.json", {"sha256": "approved-logo-sha"})
        releases = json.loads((self.root / "quality/releases.json").read_text())
        releases["TT-101"]["motion_review"]["checks"]["evidence_bound_data"]["finding"] = "pass"
        self.save("quality/releases.json", releases)
        self.assertFalse(self.check()["ok"])


class MonthlyBudgetTests(unittest.TestCase):
    def test_publications_after_counter_snapshot_add_to_external_usage(self):
        now = datetime.fromisoformat("2026-11-30T11:00:00+01:00")
        posts = [{"post_id": "post-" + str(i), "platform": "instagram",
                  "publication_date": "2026-11-07T10:00:00+01:00", "status": "published"}
                 for i in range(5)]
        baseline = ["instagram:post-" + str(i) for i in range(3)]
        report = month_budget(posts, now, 2026, 11, observed_used=5,
                              observed_published_keys=baseline)
        self.assertEqual(report["projected"], 7)

    def test_provider_counter_does_not_double_count_published_receipts(self):
        now = datetime.fromisoformat("2026-11-16T11:00:00+01:00")
        posts = [{"publication_date": "2026-11-07T10:00:00+01:00",
                  "status": "published", "platform": "instagram", "format": "REEL"}]
        report = month_budget(posts, now, 2026, 11, observed_used=3)
        self.assertEqual(report["published_used"], 3)
        self.assertEqual(report["unfilled_instagram_reservations"], 4)
        self.assertEqual(report["projected"], 11)

    def test_two_destinations_and_uncertain_writes_each_reserve_capacity(self):
        now = datetime.fromisoformat("2026-11-30T11:00:00+01:00")
        posts = [{"publication_date": "2026-11-24T10:00:00+01:00", "status": status,
                  "platform": network, "format": fmt}
                 for status, network, fmt in (("published", "instagram", "REEL"),
                                              ("published", "youtube", "SHORT"),
                                              ("submission_uncertain", "youtube", "SHORT"))]
        report = month_budget(posts, now, 2026, 11, observed_used=2)
        self.assertEqual(report["projected"], 3)

    def test_future_month_protects_all_instagram_slots(self):
        now = datetime.fromisoformat("2026-11-30T11:00:00+01:00")
        report = month_budget([], now, 2026, 12)
        self.assertEqual(report["unfilled_instagram_reservations"], 9)
        self.assertEqual(report["projected"], 18)

    def test_dst_month_uses_vienna_wall_clock(self):
        now = datetime.fromisoformat("2027-03-01T08:00:00+01:00")
        due = datetime(2027, 3, 30, 10, tzinfo=ZONE).isoformat()
        posts = [{"publication_date": due, "status": "scheduled", "format": "REEL"}]
        report = month_budget(posts, now, 2027, 3)
        self.assertEqual(report["unfilled_instagram_reservations"], 8)
        self.assertEqual(report["projected"], 18)



class ReconciledQuotaTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.fromisoformat("2026-11-16T11:00:00+01:00")
        self.quota = {
            "month": "2026-11", "observed_at": "2026-11-16T10:30:00+01:00",
            "calendar_checked_at": "2026-11-16T10:30:00+01:00",
            "full_month_calendar_verified": True,
            "observation_basis": "Metricool calendar reconciled to persisted usage baseline",
            "usage_baseline": {"month": "2026-11", "used": 3,
                              "published_destination_keys": ["instagram:old"]},
            "published_destination_keys": ["instagram:old", "youtube:new"],
            "observed_used": 4}
        self.posts = [{"post_id": "YT", "metricool_uuid": "new", "platform": "youtube",
                       "status": "published", "publication_date": "2026-11-10T10:00:00+01:00"}]

    def test_baseline_deleted_publication_preserved_without_double_count(self):
        used, keys = quota_observation(self.quota, self.posts, self.now, 20)
        self.assertEqual(used, 4)
        self.assertEqual(keys, {"instagram:old", "youtube:new"})
        report = month_budget(self.posts, self.now, 2026, 11, used, keys)
        self.assertEqual(report["published_used"], 4)

    def test_known_publication_may_not_disappear(self):
        self.quota["published_destination_keys"] = ["instagram:old"]
        self.quota["observed_used"] = 3
        with self.assertRaises(ValueError):
            quota_observation(self.quota, self.posts, self.now, 20)

    def test_incomplete_stale_or_false_arithmetic_block(self):
        for key, value in (("full_month_calendar_verified", False),
                           ("calendar_checked_at", "2026-11-12T10:30:00+01:00"),
                           ("observed_used", 3), ("month", "2026-10")):
            with self.subTest(key=key):
                q = copy.deepcopy(self.quota)
                q[key] = value
                with self.assertRaises(ValueError):
                    quota_observation(q, self.posts, self.now, 20)

    def test_baseline_keys_cannot_be_dropped(self):
        self.quota["published_destination_keys"] = ["youtube:new"]
        with self.assertRaises(ValueError):
            quota_observation(self.quota, self.posts, self.now, 20)

    def test_new_month_requires_its_own_reset_baseline(self):
        self.now = datetime.fromisoformat("2026-12-01T11:00:00+01:00")
        self.quota.update(month="2026-12", observed_at=self.now.isoformat(),
                          calendar_checked_at=self.now.isoformat(),
                          observed_used=0, published_destination_keys=[])
        with self.assertRaises(ValueError):
            quota_observation(self.quota, [], self.now, 20)
        self.quota["usage_baseline"] = {"month": "2026-12", "used": 0,
                                       "published_destination_keys": []}
        self.assertEqual(quota_observation(self.quota, [], self.now, 20), (0, set()))

    def test_provider_numeric_id_change_does_not_count_twice(self):
        self.posts[0]["metricool_id"] = "12345"
        used, keys = quota_observation(self.quota, self.posts, self.now, 20)
        self.posts[0]["metricool_id"] = "98765"
        report = month_budget(self.posts, self.now, 2026, 11, used, keys)
        self.assertEqual(report["published_used"], 4)


class ReelsOnlyCadenceTests(YouTubeReadinessTests):
    def test_unconfirmed_youtube_receipt_is_not_misreported_as_missing(self):
        posts = self.readposts()
        posts[3].update(status="pending_confirmation", provider_status="ERROR",
                        public_url="https://www.youtube.com/shorts/Y0CF32fpJC4")
        self.save("automation/published.json", {"posts": posts})
        report = self.check("2026-11-20T14:00:00+01:00")
        self.assertFalse(report["ok"])
        row = next(r for r in report["slots"] if r["slot"] == "friday_youtube")
        self.assertEqual(row["post_id"], "TT-102-YOUTUBE-SHORT")
        self.assertEqual(row["status"], "pending_confirmation")
        self.assertIn("friday_youtube: existing TT-102-YOUTUBE-SHORT", " ".join(report["errors"]))
        self.assertNotIn("friday_youtube: expected exactly one active", " ".join(report["errors"]))

    def test_prior_week_unconfirmed_youtube_remains_blocking_after_rollover(self):
        posts = self.readposts()
        posts[3].update(status="pending_confirmation", provider_status="ERROR",
                        public_url="https://www.youtube.com/shorts/Y0CF32fpJC4")
        self.save("automation/published.json", {"posts": posts})
        state = json.loads((self.root / "automation/publisher-status.json").read_text())
        state["updated_at"] = "2026-11-23T09:30:00+01:00"
        state["quota"]["observed_at"] = "2026-11-23T09:30:00+01:00"
        self.save("automation/publisher-status.json", state)
        report = self.check("2026-11-23T11:00:00+01:00")
        self.assertFalse(report["ok"])
        self.assertIn("TT-102-YOUTUBE-SHORT: prior-week youtube publication remains unconfirmed",
                      " ".join(report["errors"]))


    def test_thumbnail_only_public_verified_but_provider_error_can_be_warning(self):
        posts = self.readposts()
        post = posts[3]
        url = "https://www.youtube.com/shorts/Y0CF32fpJC4"
        post.update(status="pending_confirmation", provider_status="ERROR",
                    provider_detailed_status=(
                        "The YouTube post was published with some warnings: "
                        "Could not upload video thumbnail."),
                    reported_public_url=url, public_url=url,
                    public_metadata_verified=True,
                    public_metadata_verification_run=12345,
                    public_metadata_verification_url=(
                        "https://github.com/akshaymohan16/toxic-tales-library/actions/runs/12345"),
                    metricool_hosted_bytes_verified=True)
        self.save("automation/published.json", {"posts": posts})
        self.save("automation/youtube-public-verification-request.json", {
            "repository": "akshaymohan16/toxic-tales-library",
            "episode_id": post["episode_id"], "post_id": post["post_id"],
            "metricool_uuid": post["metricool_uuid"], "video_id": "Y0CF32fpJC4",
            "public_url": url, "channel_id": YOUTUBE_CHANNEL,
            "title": post["youtube"]["title"], "doi": post["doi"],
            "release_fingerprint": post["release_fingerprint"]})
        now = datetime.fromisoformat("2026-11-20T14:00:00+01:00")
        check = {"decision": "pass", "url": url,
                 "title": post["youtube"]["title"], "channel_id": YOUTUBE_CHANNEL,
                 "checked_at": "2026-11-20T13:59:00+01:00"}
        self.assertTrue(thumbnail_warning_publicly_verified(
            self.root, post, {post["post_id"]: check}, now))
        report = audit(self.root, now, verified_public_checks={post["post_id"]: check})
        row = next(x for x in report["slots"] if x["slot"] == "friday_youtube")
        self.assertEqual(row["status"], "public_verified_provider_thumbnail_warning")
        self.assertFalse(any("friday_youtube: existing" in e for e in report["errors"]))
        self.assertTrue(any("thumbnail upload remains ERROR" in w
                            for w in report["warnings"]))
        # Updating the mutable request for a future upload must not invalidate
        # this originally verified Short.
        historic = json.loads(
            (self.root / "automation/youtube-public-verification-request.json").read_text())
        self.save("automation/youtube/public-verification-" + post["post_id"] + ".json",
                  historic)
        self.save("automation/youtube-public-verification-request.json",
                  {**historic, "post_id": "TT-010-YOUTUBE-SHORT"})
        self.assertTrue(thumbnail_warning_publicly_verified(
            self.root, post, {post["post_id"]: check}, now))
        after_rotation = audit(self.root, now, verified_public_checks={post["post_id"]: check})
        self.assertFalse(any("friday_youtube: existing" in e for e in
                             after_rotation["errors"]))
        # No proof, a mismatched title or a genuine upload error must still fail.
        self.assertFalse(thumbnail_warning_publicly_verified(self.root, post, {}, now))
        self.assertFalse(thumbnail_warning_publicly_verified(
            self.root, post, {post["post_id"]: {**check, "title": "Another video"}}, now))
        post["provider_detailed_status"] = "Video upload failed"
        self.assertFalse(thumbnail_warning_publicly_verified(
            self.root, post, {post["post_id"]: check}, now))


    def test_public_video_check_retries_transient_failure(self):
        post = self.readposts()[2]
        post["public_url"] = "https://www.youtube.com/shorts/Y0CF32fpJC4"
        calls, backoffs = [], []
        def fake_open(request, timeout):
            calls.append(request.full_url)
            if len(calls) == 1:
                raise urllib.error.URLError("temporary transport failure")
            if len(calls) == 2:
                return io.BytesIO(json.dumps({
                    "type": "video", "title": post["youtube"]["title"],
                    "author_url": "https://www.youtube.com/@toxic_tales_eco"
                }).encode("utf-8"))
            return io.BytesIO(("owner channel: " + YOUTUBE_CHANNEL).encode("utf-8"))
        found = check_short_public_metadata(post, opener=fake_open,
                                            sleeper=backoffs.append)
        self.assertEqual(found["decision"], "pass")
        self.assertEqual(found["url"], post["public_url"])
        self.assertEqual(len(calls), 3)
        self.assertEqual(backoffs, [1])


    def test_public_video_default_retry_dependency_is_valid(self):
        post = self.readposts()[2]
        post["public_url"] = "https://www.youtube.com/shorts/Y0CF32fpJC4"
        calls = []
        def wrong_title(request, timeout):
            calls.append(request.full_url)
            return io.BytesIO(json.dumps({"type":"video", "title":"wrong",
                            "author_url":"https://www.youtube.com/channel/" +
                            YOUTUBE_CHANNEL}).encode("utf-8"))
        # Uses the default sleeper, catching shadowing of datetime.time.
        self.assertIsNone(check_short_public_metadata(post, opener=wrong_title))
        self.assertEqual(len(calls), 1)

    def test_public_video_wrong_title_or_not_found_never_passes(self):
        post = self.readposts()[2]
        post["public_url"] = "https://www.youtube.com/shorts/Y0CF32fpJC4"
        def wrong_title(request, timeout):
            return io.BytesIO(json.dumps({
                "type": "video", "title": "Different video",
                "author_url": "https://www.youtube.com/channel/" + YOUTUBE_CHANNEL
            }).encode("utf-8"))
        self.assertIsNone(check_short_public_metadata(
            post, opener=wrong_title, sleeper=lambda _: None))
        calls = []
        def removed(request, timeout):
            calls.append(1)
            raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)
        self.assertIsNone(check_short_public_metadata(
            post, opener=removed, sleeper=lambda _: None))
        self.assertEqual(len(calls), 1)  # Do not retry a missing video.

    def test_missing_friday_youtube_is_incomplete(self):
        self.save("automation/published.json", {"posts": self.readposts()[:3]})
        errors = " ".join(self.check()["errors"])
        self.assertIn("friday_youtube", errors)

    def test_no_thursday_or_saturday_required(self):
        report = self.check()
        self.assertTrue(report["ok"], report["errors"])
        self.assertEqual([x["slot"] for x in report["slots"]],
                         ["tuesday", "friday", "tuesday_youtube", "friday_youtube"])

    def test_future_carousel_is_forbidden(self):
        posts = self.readposts()
        extra = self.post("TT-101-CAROUSEL", "TT-101", "CAROUSEL",
                          "2026-11-19T10:00:00+01:00")
        posts.append(extra)
        self.save("automation/published.json", {"posts": posts})
        self.assertIn("reels-only", " ".join(self.check()["errors"]))

    def test_cross_platform_identical_video_allowed(self):
        report = self.check()
        self.assertTrue(report["ok"], report["errors"])


class OwnerOneOffReadinessTests(unittest.TestCase):
    """The additional Friday slot must retain the same receipt and QA gates."""
    def setUp(self):
        fixture = YouTubeReadinessTests("test_complete_monday_passes")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.root, self.save, self.readposts = fixture.root, fixture.save, fixture.readposts
        self.due = "2026-11-13T18:00:00+01:00"
        self.now = datetime.fromisoformat("2026-11-13T14:00:00+01:00")
        config = self.read("automation/config.json")
        config["first_reels_only_publication"] = DATES[0]
        config["owner_authorized_one_off_slots"] = [
            {"episode_id": "TT-008", "post_id": "TT-008" + suffix, "platform": network,
             "format": fmt, "publication_date": self.due,
             "authorized_at": "2026-11-13T13:20:50+01:00", "reason": "Owner requested today's new video"}
            for network, fmt, suffix in (("instagram", "REEL", "-REEL"),
                                         ("youtube", "SHORT", "-YOUTUBE-SHORT"))]
        self.save("automation/config.json", config)
        publisher = self.read("automation/publisher-status.json")
        publisher["updated_at"] = publisher["quota"]["observed_at"] = self.now.isoformat()
        self.save("automation/publisher-status.json", publisher)
        posts = self.readposts()
        for post in posts:
            if "provider_readback_checked_at" in post:
                post["provider_readback_checked_at"] = self.now.isoformat()
        self.save("automation/published.json", {"posts": posts})

    def read(self, name):
        return json.loads((self.root / name).read_text())

    def check(self, now=None):
        return audit(self.root, now or self.now)

    def add_receipts(self):
        def convert(value):
            return json.loads(json.dumps(value).replace("TT-101", "TT-008")
                              .replace("tt-101", "tt-008")
                              .replace("2026-11-17T10:00:00", "2026-11-13T18:00:00"))
        source = convert(self.read("episodes/tt-101.json"))
        self.save("episodes/tt-008.json", source)
        (self.root / source["evidence_file"]).write_text("Original paper record", encoding="utf-8")
        releases = self.read("quality/releases.json")
        releases["TT-008"] = convert(releases["TT-101"])
        self.save("quality/releases.json", releases)
        posts = self.readposts()
        reel, short = convert(posts[0]), convert(posts[2])
        short["youtube"]["metadata_sha256"] = metadata_digest(short)
        posts.extend([reel, short])
        self.save("automation/published.json", {"posts": posts})

    def test_extra_destinations_reserved_before_creation_and_not_counted_twice(self):
        pending = self.check()
        self.assertTrue(pending["ok"], pending["errors"])
        budget = pending["monthly_budgets"][0]
        self.assertEqual(budget["unfilled_one_off_reservations"], 2)
        self.assertEqual([row["status"] for row in pending["slots"]], ["missing", "missing"])
        self.add_receipts()
        ready = self.check()
        self.assertTrue(ready["ok"], ready["errors"])
        self.assertEqual(ready["monthly_budgets"][0]["unfilled_one_off_reservations"], 0)
        self.assertEqual(ready["monthly_budgets"][0]["projected"], budget["projected"])
        self.assertEqual([row["status"] for row in ready["slots"]], ["scheduled", "scheduled"])

    def test_no_authorization_or_wrong_identity_and_time_never_waive_cadence(self):
        self.add_receipts()
        original = self.readposts()
        for changed in ({"post_id": "TT-009-YOUTUBE-SHORT"}, {"episode_id": "TT-009"},
                        {"publication_date": "2026-11-13T18:01:00+01:00"}):
            with self.subTest(changed=changed):
                posts = copy.deepcopy(original)
                posts[-1].update(changed)
                self.save("automation/published.json", {"posts": posts})
                self.assertIn("Tuesday/Friday 10:00", " ".join(self.check()["errors"]))
        self.save("automation/published.json", {"posts": original})
        config = self.read("automation/config.json")
        del config["owner_authorized_one_off_slots"]
        self.save("automation/config.json", config)
        self.assertIn("Tuesday/Friday 10:00", " ".join(self.check()["errors"]))

    def test_malformed_authorization_fails_audit_without_crashing(self):
        config = self.read("automation/config.json")
        config["owner_authorized_one_off_slots"][0]["publication_date"] = "bad"
        self.save("automation/config.json", config)
        report = self.check()
        self.assertFalse(report["ok"])
        self.assertIn("Invalid owner-authorized one-off configuration", " ".join(report["errors"]))

    def test_due_missing_and_overdue_pending_receipts_are_errors(self):
        report = self.check(datetime.fromisoformat(self.due))
        self.assertIn("one-off has no unique active receipt", " ".join(report["errors"]))
        self.add_receipts()
        report = self.check(datetime.fromisoformat("2026-11-13T21:01:00+01:00"))
        self.assertIn("overdue after 3h", " ".join(report["errors"]))

    def test_exact_exception_still_requires_quality_and_provider_readback(self):
        self.add_receipts()
        original = self.readposts()
        posts = copy.deepcopy(original)
        posts[-1]["provider_readback"]["publicationDate"]["dateTime"] = "2026-11-13T18:01:00"
        self.save("automation/published.json", {"posts": posts})
        self.assertFalse(self.check()["ok"])
        self.save("automation/published.json", {"posts": original})
        releases = self.read("quality/releases.json")
        releases["TT-008"]["decision"] = "hold"
        self.save("quality/releases.json", releases)
        self.assertFalse(self.check()["ok"])

    def test_published_one_off_instagram_still_requires_positive_receipt(self):
        self.add_receipts()
        posts = self.readposts()
        posts[-2]["status"] = "published"
        self.save("automation/published.json", {"posts": posts})
        self.assertFalse(self.check()["ok"])


class AuthenticatedReelTests(unittest.TestCase):
    """Two reads are provider evidence only. They never substitute for a missing receipt."""

    def setUp(self):
        from automation.verify_readiness import reel_observation, confirmed_reel_receipt
        self.check = confirmed_reel_receipt
        self.now = datetime.fromisoformat("2027-01-01T21:00:00+01:00")
        self.url = "https://www.instagram.com/reel/RealLink123/"
        due = "2027-01-01T10:00:00+01:00"
        handle = "toxic_tales_eco"
        item = dict(id=45, uuid="321", media=["video.mp4"], videoThumbnailUrl="cover.jpg",
                    publicationDate=dict(dateTime=due[:19], timezone="Europe/Vienna"),
                    autoPublish=True, draft=False, text="Trial 10.1/test", instagramData=dict(type="REEL"),
                    providers=[dict(network="instagram", status="PUBLISHED", publicUrl=self.url)])
        self.item = item
        self.live = dict(url=self.url, instagram_handle=handle, checked_at="2027-01-01T12:00:00Z",
                         calendar_readbacks=[reel_observation(item, 7937614, handle, stamp) for stamp in
                                             ("2027-01-01T10:00:00Z", "2027-01-01T12:00:00Z")])
        ids = dict(episode_id="TT-999", release_fingerprint="fp")
        report = dict(**ids, brand_id=7937614, passed=True, files={
            name: dict(role=role, decision="pass", sha256=value, expected_sha256=value)
            for name, role, value in (("video.mp4", "provider_video", "v"), ("cover.jpg", "provider_cover", "c"))})
        ids.update(metricool_id="45", metricool_uuid="321")
        self.intent = dict(**ids, brand_id=7937614, scheduled_for=due, reviewed_caption=item["text"],
                           source_video_sha256="v", source_cover_sha256="c", provider_media_url="video.mp4",
                           provider_cover_url="cover.jpg", provider_byte_verification=dict(report=report))
        self.post = dict(**ids, platform="instagram", format="REEL", status="published",
                         publication_date=due, provider_readback=item, provider_status="PUBLISHED",
                         public_url=self.url, reported_public_url=self.url, doi="10.1/test",
                         live_verification=self.live, schedule_readback_verified=True,
                         metricool_hosted_bytes_verified=True, metricool_media_urls=["video.mp4"],
                         metricool_cover_url="cover.jpg", metricool_cover_sha256="c",
                         metricool_media_sha256={"video.mp4": "v"},
                         source_files_sha256={"source.mp4": "v", "source.jpg": "c"})

    def test_matched_reel_without_analytics(self):
        self.assertTrue(self.check(self.post, self.intent, self.now))

    def test_simultaneous_or_early_observations_do_not_confirm(self):
        for stamp in ("2027-01-01T08:59:59Z", self.live["checked_at"]):
            self.live["calendar_readbacks"][0]["checked_at"] = stamp
            self.assertFalse(self.check(self.post, self.intent, self.now))

    def test_wrong_account_changed_or_missing_readback_fails(self):
        for key, value in (("instagram_handle", "wrong"), ("calendar_readbacks", [])):
            post = copy.deepcopy(self.post)
            post["live_verification"][key] = value
            self.assertFalse(self.check(post, self.intent, self.now))
        self.live["calendar_readbacks"][0]["receipt_sha256"] = "different"
        self.assertFalse(self.check(self.post, self.intent, self.now))

    def test_no_inference_from_url_or_status_alone(self):
        for key, value in (("public_url", "https://www.instagram.com/reel/Other/"),
                           ("provider_status", "ERROR"), ("status", "pending_confirmation"),
                           ("metricool_uuid", "322"), ("metricool_hosted_bytes_verified", False)):
            self.assertFalse(self.check(dict(self.post, **{key: value}), self.intent, self.now))
        for key, value in (("reviewed_caption", "wrong"), ("source_video_sha256", "x"),
                           ("source_cover_sha256", "x"), ("brand_id", 0), ("provider_byte_verification", {})):
            self.assertFalse(self.check(self.post, dict(self.intent, **{key: value}), self.now))

    def test_even_two_identical_invalid_items_fail(self):
        from automation.verify_readiness import reel_observation
        for changes in (dict(draft=True), dict(autoPublish=False), dict(text="different"),
                        dict(providers=[dict(network="instagram", status="PENDING", publicUrl=self.url)]),
                        dict(media=["other.mp4"]), dict(instagramData=dict(type="POST"))):
            item = dict(self.item, **changes)
            self.live["calendar_readbacks"] = [
                reel_observation(item, 7937614, "toxic_tales_eco", obs["checked_at"])
                for obs in self.live["calendar_readbacks"]]
            self.assertFalse(self.check(dict(self.post, provider_readback=item), self.intent, self.now))


if __name__ == "__main__":
    unittest.main()
