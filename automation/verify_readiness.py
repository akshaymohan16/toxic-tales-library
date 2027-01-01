#!/usr/bin/env python3
"""Toxic Tales fail-closed repository readiness watchdog.

No Metricool credentials are stored in GitHub. This checks the ledger's
authenticated-provider receipts, not the real-time provider state. The existing
ChatGPT daily publisher must independently fetch Metricool and update records.
"""
import argparse
import copy
import hashlib
import json
import re
import os
import sys
import urllib.request
import urllib.parse
import urllib.error
import time as sleep_time
from calendar import monthrange
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from zoneinfo import ZoneInfo

try:
    from .enforce_reels_only import authorized_one_off_slot, validate_one_off_slots
except ImportError:  # Direct script execution: python automation/verify_readiness.py
    from enforce_reels_only import authorized_one_off_slot, validate_one_off_slots

ZONE = ZoneInfo("Europe/Vienna")
SLOTS = (("tuesday", 1, "REEL"), ("friday", 4, "REEL"))
FINAL = {"scheduled", "published"}
UNCERTAIN = {"submission_uncertain", "pending_confirmation", "failed_retry_pending"}
RESERVED = FINAL | UNCERTAIN | {"draft_held_for_quality_review"}
GRACE = timedelta(hours=3)
HEARTBEAT_MAX_AGE = timedelta(hours=42)
YOUTUBE_CHANNEL = "UCDvftxMMdtGSntm-ezcPfCg"


def read(root, rel, default=None):
    file = root / rel
    return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else default


def local_date(value):
    # Provider timestamps use ISO 8601 Z; Python before 3.11 needs +00:00.
    dt = datetime.fromisoformat(value[:-1] + "+00:00" if isinstance(value, str)
                                and value.endswith("Z") else value)
    if dt.tzinfo is None:
        raise ValueError("Missing timestamp timezone: " + value)
    return dt.astimezone(ZONE)


def target_week(now):
    local = now.astimezone(ZONE)
    if local.weekday() == 6:
        return None  # Sunday production in progress: Monday is the hard deadline
    return local.date() - timedelta(days=local.weekday())


def platform(post):
    """Historical receipts predate the platform field and are Instagram only."""
    return post.get("platform", "instagram")


def video_files(post):
    files = post.get("source_files_sha256", {})
    if not isinstance(files, dict):
        return {}
    return {name: digest for name, digest in
            files.items() if isinstance(name, str) and
            name.lower().endswith((".mp4", ".mov"))}


def destination_key(post):
    return platform(post) + ":" + str(post.get("metricool_uuid") or post.get("post_id", ""))


def metadata_digest(post):
    meta = post.get("youtube", {})
    canonical = {key: meta.get(key) for key in
                 ("title", "description", "made_for_kids", "privacy", "is_ai_generated",
                  "source_video_sha256")}
    canonical["channel_id"] = post.get("youtube_channel_id")
    return hashlib.sha256(json.dumps(canonical, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def valid_public_url(url, network):
    try:
        parsed = urlparse(url)
        if parsed.scheme != "https":
            return False
        if network == "instagram":
            return parsed.hostname in {"instagram.com", "www.instagram.com"} and (
                parsed.path.startswith("/reel/") or parsed.path.startswith("/p/"))
        if parsed.hostname == "youtu.be":
            return len(parsed.path.strip("/")) == 11
        if parsed.hostname in {"youtube.com", "www.youtube.com"}:
            return ((parsed.path.startswith("/shorts/") and
                     len(parsed.path.removeprefix("/shorts/").strip("/")) == 11)
                    or (parsed.path == "/watch" and
                        len(parse_qs(parsed.query).get("v", [""])[0]) == 11))
    except (TypeError, ValueError, AttributeError):
        pass
    return False


def month_budget(posts, now, year, month, observed_used=0, observed_published_keys=None,
                 one_off_slots=None):
    """Count each destination and reserve all remaining Tue/Fri IG and YT slots.

    Persisted usage includes the saved baseline. Never forget deleted published
    items; add only new ledger publications. Uncertain writes reserve capacity.
    """
    published = pending = 0
    published_keys = set()
    occupied, occupied_one_off = set(), set()
    for post in posts:
        if post.get("status") not in RESERVED:
            continue
        try:
            due = local_date(post["publication_date"])
        except (KeyError, TypeError, ValueError):
            continue
        if (due.year, due.month) != (year, month):
            continue
        if post.get("status") == "published":
            published += 1
            published_keys.add(destination_key(post))
        else:
            pending += 1
        if post.get("status") in FINAL:
            occupied.add((platform(post), due, post.get("format")))
        occupied_one_off.add((post.get("episode_id"), post.get("post_id"),
                              platform(post), due, post.get("format")))
    unfilled = {"instagram": 0, "youtube": 0}
    for day in range(1, monthrange(year, month)[1] + 1):
        due = datetime(year, month, day, 10, tzinfo=ZONE)
        if due.weekday() in {1, 4} and due > now:
            for network, fmt in (("instagram", "REEL"), ("youtube", "SHORT")):
                if (network, due, fmt) not in occupied:
                    unfilled[network] += 1
    since_observation = (len(published_keys - set(observed_published_keys))
                         if observed_published_keys is not None else 0)
    used = max(observed_used + since_observation, published)
    extra = 0
    for slot in one_off_slots or []:
        due = slot["due"]
        identity = (slot["episode_id"], slot["post_id"], slot["platform"], due, slot["format"])
        if ((due.year, due.month) == (year, month) and due > now
                and identity not in occupied_one_off):
            extra += 1
    return {"month": f"{year:04d}-{month:02d}", "published_used": used,
            "pending_destination_reservations": pending,
            "unfilled_instagram_reservations": unfilled["instagram"],
            "unfilled_youtube_reservations": unfilled["youtube"],
            "unfilled_one_off_reservations": extra,
            "projected": used + pending + sum(unfilled.values()) + extra}


def quota_observation(quota, posts, now, limit):
    """Validate meter or complete calendar plus preserved monthly baseline.

    Publisher independently fetches the full month. This read-only verifier
    checks arithmetic, freshness, identities and known-publication retention.
    """
    observed = local_date(quota["observed_at"])
    used = quota["observed_used"]
    month = now.strftime("%Y-%m")
    def count(value):
        return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= limit
    def keys(value):
        if (not isinstance(value, list) or
                any(not isinstance(k, str) or ":" not in k or not k.split(":", 1)[1]
                    or k.split(":", 1)[0] not in {"instagram", "youtube"} for k in value) or
                len(set(value)) != len(value)):
            raise ValueError("Invalid published destination keys")
        return set(value)
    def fresh(stamp):
        return -timedelta(minutes=15) <= now - stamp <= HEARTBEAT_MAX_AGE
    if quota.get("month") != month or not count(used) or not fresh(observed):
        raise ValueError("Invalid current-month quota observation")
    if quota.get("observation_basis") == "Metricool planner counter":
        saved = keys(quota["observed_published_post_ids"])
        id_map = {platform(p) + ":" + str(p.get("post_id", "")): destination_key(p)
                  for p in posts}
        saved = {id_map.get(k, k) for k in saved}
        if len(saved) > used:
            raise ValueError("Meter below known publications")
        return used, saved
    if quota.get("observation_basis") != "Metricool calendar reconciled to persisted usage baseline":
        raise ValueError("Unsupported quota basis")
    if quota.get("full_month_calendar_verified") is not True or not fresh(local_date(quota["calendar_checked_at"])):
        raise ValueError("Complete fresh provider calendar required")
    baseline = quota["usage_baseline"]
    baseline_used = baseline["used"]
    baseline_keys = keys(baseline["published_destination_keys"])
    saved = keys(quota["published_destination_keys"])
    if (baseline.get("month") != month or not count(baseline_used) or
            len(baseline_keys) > baseline_used or not baseline_keys <= saved):
        raise ValueError("Invalid or reduced monthly baseline")
    known = set()
    for post in posts:
        if post.get("status") == "published":
            due = local_date(post["publication_date"])
            if due.strftime("%Y-%m") == month:
                if not post.get("metricool_uuid"):
                    raise ValueError("Published provider UUID missing")
                known.add(destination_key(post))
    if not known <= saved:
        raise ValueError("Calendar omitted known published destinations")
    expected = max(baseline_used + len(saved - baseline_keys), len(saved))
    if used != expected:
        raise ValueError("Reconciled usage arithmetic mismatch")
    return used, saved



THUMBNAIL_ONLY_WARNING = (
    "The YouTube post was published with some warnings: "
    "Could not upload video thumbnail."
)


def thumbnail_warning_publicly_verified(root, post, evidence, now):
    """A verified public video with only a thumbnail warning is not a failed upload."""
    if (platform(post) != "youtube" or post.get("status") != "pending_confirmation"
            or post.get("provider_status") != "ERROR"
            or post.get("provider_detailed_status") != THUMBNAIL_ONLY_WARNING
            or post.get("public_metadata_verified") is not True
            or post.get("schedule_readback_verified") is not True
            or post.get("metricool_hosted_bytes_verified") is not True
            or post.get("youtube_channel_id") != YOUTUBE_CHANNEL):
        return False
    url = post.get("public_url")
    if (not isinstance(url, str) or not valid_public_url(url, "youtube")
            or not url.startswith("https://www.youtube.com/shorts/")
            or post.get("reported_public_url") != url):
        return False
    video_id = url.removeprefix("https://www.youtube.com/shorts/").strip("/")
    run_id = post.get("public_metadata_verification_run")
    if (type(run_id) is not int or run_id <= 0 or
            post.get("public_metadata_verification_url") !=
            "https://github.com/akshaymohan16/toxic-tales-library/actions/runs/" + str(run_id)):
        return False
    # The mutable request points to the MOST RECENT Short. Keep historic
    # thumbnail-warning evidence bound to each original post ID as new videos
    # replace the global request; do not allow a later upload to break TT-009.
    pid = str(post.get("post_id", ""))
    archived = ("automation/youtube/public-verification-" + pid + ".json"
                if re.fullmatch(r"TT-[0-9]{3,}-YOUTUBE-SHORT", pid) else None)
    request = read(root, archived, None) if archived else None
    if request is None:
        request = read(root, "automation/youtube-public-verification-request.json", {})
    meta = post.get("youtube", {})
    expected = {
        "repository": "akshaymohan16/toxic-tales-library",
        "episode_id": post.get("episode_id"), "post_id": post.get("post_id"),
        "metricool_uuid": str(post.get("metricool_uuid")),
        "video_id": video_id, "public_url": url,
        "channel_id": YOUTUBE_CHANNEL, "title": meta.get("title"),
        "doi": post.get("doi"),
        "release_fingerprint": post.get("release_fingerprint")
    }
    if not isinstance(request, dict) or any(request.get(k) != v
                                             for k, v in expected.items()):
        return False
    check = evidence.get(post.get("post_id"), {}) if isinstance(evidence, dict) else {}
    if (check.get("decision") != "pass" or check.get("url") != url or
            check.get("title") != meta.get("title") or
            check.get("channel_id") != YOUTUBE_CHANNEL):
        return False
    try:
        checked = local_date(check["checked_at"])
        due = local_date(post["publication_date"])
        if checked < due or checked > now + timedelta(minutes=15) or (
                now - checked > timedelta(hours=6)):
            return False
    except (KeyError, ValueError, TypeError):
        return False
    return True


def check_short_public_metadata(post, opener=None, sleeper=None):
    """Verify the exact public YouTube Short, retrying only transient transport errors.

    Returns fresh evidence or None. Never interprets Metricool ERROR as PUBLISHED.
    Every validation attempt checks both the title and creator channel identity.
    """
    opener = opener or urllib.request.urlopen
    sleeper = sleeper or sleep_time.sleep
    url = post.get("public_url")
    if not isinstance(url, str) or not valid_public_url(url, "youtube"):
        return None
    expected_title = post.get("youtube", {}).get("title")
    if not isinstance(expected_title, str) or not expected_title:
        return None
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ToxicTalesReadiness/1.0)"}
    endpoint = ("https://www.youtube.com/oembed?url=" +
                urllib.parse.quote(url, safe="") + "&format=json")
    for attempt in range(3):
        try:
            with opener(urllib.request.Request(endpoint, headers=headers),
                        timeout=12) as response:
                metadata = json.load(response)
            if (metadata.get("type") != "video" or
                    metadata.get("title") != expected_title):
                return None  # A mismatched video is NOT a network error.
            author = str(metadata.get("author_url", ""))
            parts = urlparse(author)
            channel_ok = YOUTUBE_CHANNEL in author
            if (not channel_ok and parts.scheme == "https" and
                    parts.hostname in {"www.youtube.com", "youtube.com"}):
                with opener(urllib.request.Request(author, headers=headers),
                            timeout=12) as response:
                    page = response.read(1500000).decode("utf-8", "replace")
                channel_ok = YOUTUBE_CHANNEL in page
            if not channel_ok:
                return None
            return {"decision": "pass", "url": url,
                    "title": metadata["title"], "channel_id": YOUTUBE_CHANNEL,
                    "checked_at": datetime.now(timezone.utc).isoformat()}
        except urllib.error.HTTPError as exc:
            # Not found/forbidden is never treated as an assumed live video.
            if exc.code not in {408, 429, 500, 502, 503, 504} or attempt == 2:
                print("YouTube public verification HTTP error: " + str(exc),
                      file=sys.stderr)
                return None
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            if attempt == 2:
                print("YouTube public verification transport error: " + str(exc)[:250],
                      file=sys.stderr)
                return None
        sleeper(attempt + 1)
    return None


def probe_public_thumbnail_warnings(root):
    """Read-only online verification; one provider warning cannot hide a missing video."""
    posts = read(root, "automation/published.json", {"posts": []}).get("posts", [])
    evidence = {}
    for post in posts:
        if (platform(post) != "youtube" or
                post.get("status") != "pending_confirmation" or
                post.get("provider_status") != "ERROR" or
                post.get("provider_detailed_status") != THUMBNAIL_ONLY_WARNING):
            continue
        check = check_short_public_metadata(post)
        if check:
            evidence[post["post_id"]] = check
            print("Public YouTube Short verified; Metricool thumbnail-only warning: "
                  + check["url"], file=sys.stderr)
        else:
            print("Public YouTube evidence unavailable; failing closed for " +
                  str(post.get("post_id")), file=sys.stderr)
    return evidence


def reel_observation(item, brand_id, handle, checked_at):
    """Fingerprint one authenticated calendar read without retaining account data."""
    data = {k: item[k] for k in ("id", "uuid", "publicationDate", "text", "media",
                                "videoThumbnailUrl", "autoPublish", "draft", "instagramData")}
    provider, = item["providers"]
    data["provider"] = {k: provider[k] for k in ("network", "status", "publicUrl")}
    data.update(brand=str(brand_id), instagram=handle)
    encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {"checked_at": checked_at, "receipt_sha256": hashlib.sha256(encoded.encode()).hexdigest()}


def confirmed_reel_receipt(post, intent, now):
    """Require two matching post-due reads for provider-only evidence, never playback."""
    try:
        live = post["live_verification"]
        first, second = live["calendar_readbacks"]
        item = post["provider_readback"]
        provider, = item["providers"]
        url = provider["publicUrl"]
        due = local_date(post["publication_date"])
        video, = item["media"]
        cover = item["videoThumbnailUrl"]
        stamp = item["publicationDate"]
        report = intent["provider_byte_verification"]["report"]
        if not (post["platform"] == "instagram" and post["format"] == "REEL"
                and post["status"] == "published" and post["provider_status"] == "PUBLISHED"
                and provider["network"] == "instagram" and provider["status"] == "PUBLISHED"
                and re.fullmatch(r"https://(?:www\.)?instagram\.com/reel/[A-Za-z0-9_-]+/?", url)
                and url == live["url"] == post["public_url"] == post["reported_public_url"]
                and live["instagram_handle"] == "toxic_tales_eco"
                and str(intent["brand_id"]) == str(report["brand_id"]) == "7937614"
                and str(item["id"]) == str(post["metricool_id"]) == str(intent["metricool_id"])
                and str(item["uuid"]) == str(post["metricool_uuid"]) == str(intent["metricool_uuid"])
                and item["autoPublish"] is True and item["draft"] is False
                and item["instagramData"]["type"] == "REEL"
                and item["text"] == intent["reviewed_caption"] and post["doi"] in item["text"]
                and stamp["timezone"] == "Europe/Vienna"
                and datetime.fromisoformat(stamp["dateTime"]) == due.replace(tzinfo=None)
                and local_date(intent["scheduled_for"]) == due
                and due <= local_date(first["checked_at"]) < local_date(second["checked_at"])
                <= now + timedelta(minutes=15)
                and live["checked_at"] == second["checked_at"]
                and post["schedule_readback_verified"] is True
                and post["metricool_hosted_bytes_verified"] is True and report["passed"] is True
                and post["episode_id"] == intent["episode_id"] == report["episode_id"]
                and post["release_fingerprint"] == intent["release_fingerprint"] == report["release_fingerprint"]
                and [video] == post["metricool_media_urls"] and video == intent["provider_media_url"]
                and cover == post["metricool_cover_url"] == intent["provider_cover_url"]
                and post["metricool_media_sha256"][video] == intent["source_video_sha256"]
                and post["metricool_cover_sha256"] == intent["source_cover_sha256"]):
            return False
        for obs in (first, second):
            if obs != reel_observation(item, intent["brand_id"], live["instagram_handle"], obs["checked_at"]):
                return False
        for role, media in (("video", video), ("cover", cover)):
            check = report["files"][media]
            digest = intent["source_" + role + "_sha256"]
            if not (check["role"] == "provider_" + role and check["decision"] == "pass"
                    and check["sha256"] == check["expected_sha256"] == digest
                    and digest in post["source_files_sha256"].values()):
                return False
        return True
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def publication_check(post, due, now, errors):
    pid = post.get("post_id", "unknown")
    network = platform(post)
    if post.get("auto_publish") is not True or post.get("draft") is not False:
        errors.append(pid + ": not autoPublish non-draft")
    if not all(post.get(key) for key in ("metricool_id", "metricool_uuid", "planner_url")):
        errors.append(pid + ": provider reservation receipt missing")
    if post["status"] == "scheduled":
        if post.get("provider_status") not in {"PENDING", "PUBLISHING", "PROCESSING"}:
            errors.append(pid + ": scheduled receipt has invalid provider status")
        if now - due >= GRACE:
            errors.append(pid + ": overdue after 3h; positive " + network +
                          " publication receipt still missing")
    if post["status"] == "published":
        if (post.get("provider_status") != "PUBLISHED" or
                not valid_public_url(post.get("public_url"), network)):
            errors.append(pid + ": missing PUBLISHED status/live URL")
        if network == "youtube":
            live = post.get("live_verification", {})
            if (live.get("decision") != "pass" or
                    live.get("url") != post.get("public_url") or
                    live.get("channel_id") != YOUTUBE_CHANNEL):
                errors.append(pid + ": YouTube live video/channel verification missing")
            try:
                checked = local_date(live["checked_at"])
                if checked < due or checked > now + timedelta(minutes=15):
                    raise ValueError("Invalid live verification date")
            except (KeyError, ValueError, TypeError):
                errors.append(pid + ": invalid YouTube live verification timestamp")


def youtube_check(root, post, posts, releases, now, errors, config=None,
                  allow_historical_public_warning=False):
    pid = post.get("post_id", "unknown")
    if post.get("format") != "SHORT" or post.get("youtube_channel_id") != YOUTUBE_CHANNEL:
        errors.append(pid + ": incorrect YouTube format/channel")
    try:
        due = local_date(post["publication_date"])
        if config is None:
            config = read(root, "automation/config.json", {})
        exception = authorized_one_off_slot(post, config)
        if (exception is None and (due.weekday() not in {1, 4}
                or (due.hour, due.minute, due.second, due.microsecond) != (10, 0, 0, 0))):
            errors.append(pid + ": YouTube must use a Tuesday/Friday 10:00 slot")
        publication_check(post, due, now, errors)
    except (KeyError, ValueError, TypeError):
        errors.append(pid + ": invalid YouTube publication date")
        return
    sources = [p for p in posts if platform(p) == "instagram" and
               p.get("post_id") == post.get("source_post_id") and
               p.get("status") in FINAL and p.get("format") == "REEL"]
    if len(sources) != 1:
        errors.append(pid + ": one approved source Instagram Reel is required")
    else:
        source = sources[0]
        try:
            same_date = local_date(source["publication_date"]) == due
        except (KeyError, ValueError, TypeError):
            same_date = False
        if (source.get("episode_id") != post.get("episode_id") or
                source.get("doi") != post.get("doi") or
                source.get("release_fingerprint") != post.get("release_fingerprint") or
                video_files(source) != video_files(post) or not video_files(post) or
                not same_date):
            errors.append(pid + ": YouTube source Reel/date/media identity mismatch")
    meta = post.get("youtube", {})
    title, description = meta.get("title", ""), meta.get("description", "")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100:
        errors.append(pid + ": invalid YouTube title")
    if (not isinstance(description, str) or not 1 <= len(description.strip()) <= 5000 or
            not post.get("doi") or post.get("doi") not in description or
            "https://akshaymohan16.github.io/toxic-tales-library/sources/" not in description):
        errors.append(pid + ": YouTube description/citation/research link missing")
    if meta.get("made_for_kids") is not False or meta.get("privacy") != "PUBLIC":
        errors.append(pid + ": YouTube audience/privacy incorrect")
    if meta.get("is_ai_generated") is not True:
        errors.append(pid + ": YouTube synthetic-media disclosure missing")
    if (meta.get("review_decision") != "pass" or
            meta.get("rights_review_decision") != "pass" or
            meta.get("reviewed_release_fingerprint") != post.get("release_fingerprint") or
            meta.get("source_video_sha256") not in video_files(post).values()):
        errors.append(pid + ": exact-media YouTube metadata/rights review missing")
    if meta.get("metadata_sha256") != metadata_digest(post):
        errors.append(pid + ": YouTube metadata changed since its review")

    provider = post.get("provider_readback", {})
    settings = provider.get("youtubeData", {})
    destinations = provider.get("providers", [])
    youtube_receipts = [p for p in destinations if p.get("network") == "youtube"]
    media = post.get("metricool_media_urls", [])
    hashes = post.get("metricool_media_sha256", {})
    if (post.get("schedule_readback_verified") is not True or
            str(provider.get("id")) != str(post.get("metricool_id")) or
            str(provider.get("uuid")) != str(post.get("metricool_uuid")) or
            provider.get("text") != description or settings.get("title") != title or
            settings.get("madeForKids") is not False or
            settings.get("isAiGeneratedContent") is not True or
            str(settings.get("privacy", "")).upper() != "PUBLIC" or
            str(settings.get("type", "")).upper() not in {"SHORT", "SHORTS"} or
            provider.get("autoPublish") is not True or provider.get("draft") is not False or
            len(destinations) != 1 or len(youtube_receipts) != 1 or
            youtube_receipts[0].get("status") not in
             ({"PENDING", "ERROR"} if allow_historical_public_warning
              else {post.get("provider_status")}) or
            not isinstance(media, list) or len(media) != 1 or provider.get("media") != media):
        errors.append(pid + ": YouTube provider readback does not match reviewed schedule/settings/media")
    if (post.get("status") == "published" and len(youtube_receipts) == 1 and
            youtube_receipts[0].get("publicUrl") != post.get("public_url")):
        errors.append(pid + ": published YouTube URL differs from provider receipt")
    if (not isinstance(hashes, dict) or not media or
            any(hashes.get(url) != meta.get("source_video_sha256") for url in media)):
        errors.append(pid + ": hosted YouTube media hash verification missing")
    try:
        stamp = provider["publicationDate"]
        provider_due = datetime.fromisoformat(stamp["dateTime"])
        if provider_due.tzinfo is None:
            provider_due = provider_due.replace(tzinfo=ZoneInfo(stamp["timezone"]))
        checked = local_date(post["provider_readback_checked_at"])
        if provider_due.astimezone(ZONE) != due or checked > now + timedelta(minutes=15):
            raise ValueError("Readback timestamp/date mismatch")
    except (KeyError, ValueError, TypeError):
        errors.append(pid + ": invalid YouTube provider readback date/timestamp")
    release_check(root, post, releases, errors)


def release_check(root, receipt, releases, errors):
    pid = receipt["post_id"]
    episode_id = receipt.get("episode_id", "")
    file = root / "episodes" / (episode_id.lower() + ".json")
    if not file.is_file():
        errors.append(pid + ": missing source episode")
        return
    ep = json.loads(file.read_text(encoding="utf-8"))
    if ep.get("id") != episode_id or ep.get("doi") != receipt.get("doi"):
        errors.append(pid + ": episode DOI mismatch")
    evidence = ep.get("evidence_file", "")
    if not evidence or not (root / evidence).is_file():
        errors.append(pid + ": original-paper evidence file missing")
    release = releases.get(episode_id, {})
    if release.get("decision") != "release":
        errors.append(pid + ": no final quality release")
        return
    if receipt.get("release_fingerprint") != release.get("fingerprint"):
        errors.append(pid + ": final media fingerprint does not match release")
    files = receipt.get("source_files_sha256")
    if not isinstance(files, dict) or not files:
        errors.append(pid + ": media SHA-256 receipt missing")
    else:
        signed = release.get("files", {})
        for name, digest in files.items():
            if signed.get(name) != digest:
                errors.append(pid + ": exact media hash mismatch: " + name)
    if (receipt.get("format") in {"REEL", "SHORT"} and
            ep.get("production", {}).get("renderer") in {"nature-branded-9", "nature-motion-10"}):
        if (release.get("final_editorial_review", {}).get("decision") != "pass"
                or release.get("branding_review", {}).get("decision") != "pass"):
            errors.append(pid + ": future film lacks final editorial/brand review")
        if ep["production"]["renderer"] == "nature-motion-10":
            if not motion_release_identity_ok(root, ep, release):
                errors.append(pid + ": motion film lacks current independent exact-file reviews")


def motion_release_identity_ok(root, episode, release):
    """Read-only, stdlib-only receipt check; the build remains the render gate.

    Match the canonical source and motion identities used by editorial_gate and
    motion_spec without importing image, neural voice or rendering dependencies
    into the lightweight watchdog. These records do not prove visual quality.
    """
    def digest(value):
        return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                            separators=(",", ":"), allow_nan=False).encode()).hexdigest()

    placeholders = {"", "pass", "passed", "checked", "ok", "okay", "yes", "tbd",
                    "todo", "n/a", "none", "placeholder"}
    def text(value):
        return isinstance(value, str) and value.strip().lower() not in placeholders

    try:
        evidence_path = (root / episode["evidence_file"]).resolve()
        if not evidence_path.is_relative_to((root / "evidence").resolve()):
            return False
        evidence_sha = hashlib.sha256(evidence_path.read_bytes()).hexdigest()
        if release.get("evidence_sha256") != evidence_sha:
            return False
        production = episode["production"]
        if production.get("motion", {}).get("evidence_sha256") != evidence_sha:
            return False
        source = copy.deepcopy(episode)
        source.pop("editorial_review", None)
        source_sha = digest({"standard": "story-first-v1", "episode": source,
                             "evidence_text": evidence_path.read_text(encoding="utf-8")})
        spec_sha = digest({"standard": "toxic-tales-motion-v1", "doi": episode["doi"],
                           "production": production})
        author = episode.get("script_author", production.get("script_author", "Toxic Tales production editor"))
        for field, standard in (("final_editorial_review", "story-first-v1"),
                                ("branding_review", "toxic-tales-branding-v1"),
                                ("motion_review", "toxic-tales-motion-v1")):
            review = release.get(field, {})
            if (review.get("decision") != "pass" or review.get("standard") != standard
                    or review.get("independent_from_script_author") is not True
                    or review.get("reviewer") == author
                    or not all(text(review.get(k)) for k in ("reviewer", "reviewed_at"))
                    or review.get("reviewed_encoded_frames") is not True):
                return False
            if any(not release.get(k) or review.get(k) != release[k]
                   for k in ("fingerprint", "files", "evidence_sha256")):
                return False
        if release["final_editorial_review"].get("source_sha256") != source_sha:
            return False
        branding = release["branding_review"]
        logo = read(root, "assets/branding/toxic-tales-logo.json", {})
        if not logo.get("sha256") or branding.get("logo_sha256") != logo["sha256"]:
            return False
        if not all(branding.get(k) is True for k in ("reviewed_opening_frames",
                "reviewed_every_shot_and_transition", "reviewed_final_frame",
                "reviewed_cover", "reviewed_phone_scale")):
            return False
        motion = release["motion_review"]
        if (motion.get("source_sha256") != source_sha or motion.get("motion_spec_sha256") != spec_sha
                or motion.get("reviewed_every_shot_and_transition") is not True
                or motion.get("reviewed_phone_scale") is not True):
            return False
        for key in ("kinetic_text", "transitions", "ecological_motion", "camera_motion",
                    "evidence_bound_data", "caption_sync"):
            check = motion.get("checks", {}).get(key, {})
            if (check.get("decision") != "pass" or not text(check.get("finding"))
                    or not text(check.get("basis"))):
                return False
        return True
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def audit(root, now, verified_public_checks=None):
    if now.tzinfo is None:
        raise ValueError("Watchdog time must have timezone")
    now = now.astimezone(ZONE)
    errors, warnings, rows = [], [], []
    verified_public_checks = verified_public_checks or {}
    verified_warning_posts = set()
    config = read(root, "automation/config.json", {})
    try:
        one_off_slots = validate_one_off_slots(config)
        exception_config = config
    except (ValueError, TypeError) as error:
        errors.append("Invalid owner-authorized one-off configuration: " + str(error))
        one_off_slots, exception_config = [], {}
    ledger = read(root, "automation/published.json", {"posts": []})
    releases = read(root, "quality/releases.json", {})
    publisher = read(root, "automation/publisher-status.json", {})
    # A reservation and a listed handle can both survive revoked publishing access.
    access = publisher.get("provider_access", {})
    if not isinstance(access, dict):
        errors.append("Invalid provider access record")
    else:
        for network in ("instagram", "youtube"):
            record = access.get(network, {})
            if not isinstance(record, dict):
                errors.append(network + " has an invalid provider access record")
            elif record.get("state") == "reconnect_required":
                errors.append(network + " publishing access revoked. Reconnect in Metricool "
                              "Connections and verify access before retrying any failed post.")
    if config.get("allowed_repository") != "akshaymohan16/toxic-tales-library":
        errors.append("Repository boundary mismatch")
    if config.get("metricool_brand_id") != "7937614":
        errors.append("Unexpected Metricool brand")
    if config.get("timezone") != "Europe/Vienna":
        errors.append("Incorrect time zone")
    if config.get("publishing_paused") is not False:
        errors.append("Publishing is paused")
    posts = ledger.get("posts", [])
    if not isinstance(posts, list):
        posts = []
        errors.append("Publication ledger is not a list")
    youtube = config.get("youtube", {})
    youtube_enabled = youtube.get("enabled") is True
    if youtube_enabled and (youtube.get("channel_id") != YOUTUBE_CHANNEL or
                            youtube.get("weekly_shorts") != 2 or
                            youtube.get("source_slots") != ["tuesday", "friday"] or
                            youtube.get("made_for_kids") is not False or
                            youtube.get("privacy") != "PUBLIC"):
        errors.append("YouTube routing, channel, audience or privacy configuration mismatch")
    ids, uuids, reel_dois, video_hashes, youtube_slots = set(), set(), set(), set(), set()
    count = 0
    for p in posts:
        pid = p.get("post_id")
        if not pid or pid in ids:
            errors.append("Duplicate or missing post ID: " + str(pid))
        ids.add(pid)
        network = platform(p)
        if network not in {"instagram", "youtube"}:
            errors.append("Unsupported publication platform: " + str(network))
        status = p.get("status")
        if status in RESERVED and network == "youtube":
            try:
                slot = local_date(p["publication_date"])
                if slot in youtube_slots:
                    errors.append("More than one YouTube destination reserved for " + slot.isoformat())
                youtube_slots.add(slot)
            except (KeyError, ValueError, TypeError):
                errors.append(str(pid) + ": invalid reserved YouTube date")
        if status in FINAL:
            if p.get("episode_id") == "TT-003":
                errors.append("Rejected TT-003 must never be an active publication")
            uuid = p.get("metricool_uuid")
            if not uuid or (network, uuid) in uuids:
                errors.append("Duplicate or missing active provider UUID: " + str(uuid))
            uuids.add((network, uuid))
            if p.get("format") in {"REEL", "SHORT"}:
                doi = p.get("doi")
                if not doi or (network, doi) in reel_dois:
                    errors.append("Duplicate DOI+video within " + network + ": " + str(doi))
                reel_dois.add((network, doi))
                for digest in video_files(p).values():
                    if (network, digest) in video_hashes:
                        errors.append("Duplicate video bytes within " + network + ": " + str(pid))
                    video_hashes.add((network, digest))
            if network == "youtube":
                if not youtube_enabled:
                    errors.append(str(pid) + ": YouTube receipt exists while destination disabled")
                youtube_check(root, p, posts, releases, now, errors, exception_config)
            elif (status == "published" and network == "instagram"
                  and p.get("live_verification", {}).get("decision") == "provider_public_permalink_confirmed"
                  and str(p.get("publication_date", ""))[:10] >= "2027-01-01"):
                # Older confirmed receipts predate the two-read evidence format.
                episode = p.get("episode_id", "")
                intent = (read(root, "automation/instagram/" + episode + "-intent.json", {})
                          if re.fullmatch(r"TT-[0-9]+", episode) else {})
                if not confirmed_reel_receipt(p, intent, now):
                    errors.append(str(pid) + ": inconsistent authenticated Instagram publication evidence")
                else:
                    warnings.append(str(pid) + ": Instagram published by provider receipt. "
                                    "Independent analytics pending. Preserve UUID and recheck without posting.")
                release_check(root, p, releases, errors)
            elif status == "scheduled":
                # A missed previous-week post remains overdue after rollover.
                try:
                    publication_check(p, local_date(p["publication_date"]), now, errors)
                    release_check(root, p, releases, errors)
                except (KeyError, ValueError, TypeError):
                    errors.append(str(pid) + ": invalid scheduled Instagram receipt")
        if status in UNCERTAIN:
            if thumbnail_warning_publicly_verified(root, p, verified_public_checks, now):
                youtube_check(root, p, posts, releases, now, errors, exception_config,
                              allow_historical_public_warning=True)
                verified_warning_posts.add(pid)
                warnings.append(str(pid) + ": public YouTube Short independently "
                                "verified; Metricool thumbnail upload remains ERROR. "
                                "Do not duplicate or mislabel provider status PUBLISHED.")
            else:
                # Genuine unverified publications remain blocking after rollover.
                try:
                    due = local_date(p["publication_date"])
                    week = target_week(now)
                    if now - due >= GRACE and (week is None or due.date() < week):
                        errors.append(str(pid) + ": prior-week " + network +
                                      " publication remains unconfirmed (" +
                                      str(status) + "; Metricool " +
                                      str(p.get("provider_status", "unknown")) +
                                      "); require PUBLISHED/live verification, preserve UUID")
                except (KeyError, ValueError, TypeError):
                    errors.append(str(pid) + ": invalid uncertain publication date")
        if status in RESERVED:
            try:
                date = local_date(p["publication_date"])
                if date.year == now.year and date.month == now.month:
                    count += 1
                if status != "published" and date > now and status in FINAL:
                    expected_format = "SHORT" if network == "youtube" else "REEL"
                    exception = authorized_one_off_slot(p, exception_config)
                    if (p.get("format") != expected_format or (exception is None and
                            (date.weekday() not in {1, 4} or
                             (date.hour, date.minute, date.second, date.microsecond) != (10, 0, 0, 0)))):
                        errors.append(str(pid) + ": future publication violates reels-only Tue/Fri cadence")
            except (KeyError, ValueError, TypeError):
                errors.append("Missing or invalid publication date: " + str(pid))
    limit = config.get("monthly_publication_cap", 20)
    if not isinstance(limit, int) or isinstance(limit, bool) or not 0 < limit <= 20:
        errors.append("Monthly cap must be an integer no larger than 20")
        limit = 20
    if count > limit:
        errors.append("Monthly conservative post reservations exceed free plan cap")
    if count > 18:
        warnings.append("Only two or fewer calendar reservations remain")

    observed_used = 0
    observed_published_keys = None
    if youtube_enabled:
        try:
            observed_used, observed_published_keys = quota_observation(
                publisher.get("quota", {}), posts, now, limit)
        except (KeyError, ValueError, TypeError):
            errors.append("Fresh monthly Metricool planner counter observation required "
                          "or complete calendar reconciled to persisted usage baseline")
            observed_used = 0
    months = {(now.year, now.month)}
    months.update((slot["due"].year, slot["due"].month) for slot in one_off_slots
                  if slot["due"] > now)
    for p in posts:
        if p.get("status") in RESERVED:
            try:
                due = local_date(p["publication_date"])
                if (due.year, due.month) >= (now.year, now.month):
                    months.add((due.year, due.month))
            except (KeyError, ValueError, TypeError):
                pass
    budgets = [month_budget(posts, now, year, month,
                           observed_used if (year, month) == (now.year, now.month) else 0,
                           observed_published_keys if (year, month) == (now.year, now.month) else None,
                           one_off_slots)
               for year, month in sorted(months)]
    for budget in budgets:
        budget["unreserved_capacity"] = max(0, limit - budget["projected"])
        if budget["projected"] > limit:
            errors.append(budget["month"] + ": destination reservations plus protected "
                          "remaining Instagram and YouTube slots exceed free plan cap")

    heartbeat = publisher.get("updated_at")
    if not heartbeat:
        errors.append("Daily publisher heartbeat missing")
    else:
        try:
            age = now - local_date(heartbeat)
            if age > HEARTBEAT_MAX_AGE:
                errors.append("Publisher heartbeat stale by " +
                              str(round(age.total_seconds() / 3600, 1)) + "h")
            if age < -timedelta(minutes=15):
                errors.append("Publisher heartbeat timestamp in future")
        except (ValueError, TypeError):
            errors.append("Invalid publisher heartbeat timestamp")

    try:
        first_publication = local_date(config.get("first_reels_only_publication",
                                                  "2026-11-17T10:00:00+01:00"))
    except (TypeError, ValueError):
        errors.append("Invalid first reels-only publication timestamp")
        first_publication = datetime(2026, 11, 17, 10, tzinfo=ZONE)
    monday = target_week(now)
    for slot in one_off_slots:
        matches = [p for p in posts if p.get("status") in FINAL | UNCERTAIN and
                   authorized_one_off_slot(p, exception_config) == slot["due"] and
                   p.get("post_id") == slot["post_id"] and platform(p) == slot["platform"]]
        rows.append({"slot": "owner_one_off_" + slot["platform"],
                     "due": slot["due"].isoformat(), "expected_post_id": slot["post_id"],
                     "post_id": matches[0].get("post_id") if len(matches) == 1 else None,
                     "status": matches[0].get("status") if len(matches) == 1 else "missing"})
        if len(matches) != 1:
            detail = slot["post_id"] + ": owner-authorized one-off has no unique active receipt"
            if now >= slot["due"]:
                errors.append(detail)
            else:
                warnings.append(detail + "; production/reservation still pending")
        elif (matches[0].get("status") in UNCERTAIN and
              matches[0].get("post_id") not in verified_warning_posts):
            errors.append(slot["post_id"] +
                          ": existing one-off receipt remains unconfirmed (" +
                          str(matches[0].get("status")) + "; Metricool " +
                          str(matches[0].get("provider_status", "unknown")) +
                          "); preserve UUID; no retry after due time")
        elif slot["platform"] == "instagram" and matches[0].get("status") == "published":
            # Published one-offs before the regular first slot still retain all
            # positive-publication and exact-release checks.
            publication_check(matches[0], slot["due"], now, errors)
            release_check(root, matches[0], releases, errors)
    if monday is None:
        warnings.append("Sunday producer window; Monday check is the readiness deadline")
    else:
        for label, day_offset, fmt in SLOTS:
            due = datetime.combine(monday + timedelta(days=day_offset),
                                   time(10), tzinfo=ZONE)
            if due < first_publication:
                continue
            matching = []
            for p in posts:
                if (platform(p) != "instagram" or p.get("status") not in FINAL | UNCERTAIN or
                        p.get("format") != fmt):
                    continue
                try:
                    if local_date(p["publication_date"]) == due:
                        matching.append(p)
                except (KeyError, ValueError, TypeError):
                    continue
            row = {"slot": label, "due": due.isoformat(),
                   "post_id": matching[0].get("post_id") if len(matching) == 1 else None}
            rows.append(row)
            if len(matching) != 1:
                errors.append(label + ": expected exactly one active " + fmt +
                              " at " + due.isoformat() + ", found " + str(len(matching)))
                continue
            p = matching[0]
            row["status"] = p["status"]
            if p["status"] in UNCERTAIN:
                errors.append(label + ": existing " + str(p.get("post_id")) +
                              " UUID " + str(p.get("metricool_uuid") or "unconfirmed") +
                              " is " + str(p["status"]) + " (Metricool " +
                              str(p.get("provider_status", "unknown")) +
                              "); not PUBLISHED/live verified; preserve existing destination")
                continue
            publication_check(p, due, now, errors)
            release_check(root, p, releases, errors)

        if youtube_enabled:
            for label, day_offset, _ in SLOTS:
                due = datetime.combine(monday + timedelta(days=day_offset), time(10), tzinfo=ZONE)
                if due < first_publication:
                    continue
                matches = []
                for p in posts:
                    if platform(p) == "youtube" and p.get("status") in FINAL | UNCERTAIN:
                        try:
                            if local_date(p["publication_date"]) == due:
                                matches.append(p)
                        except (KeyError, ValueError, TypeError):
                            continue
                slot_label = label + "_youtube"
                rows.append({"slot": slot_label, "due": due.isoformat(),
                             "post_id": matches[0].get("post_id") if len(matches) == 1 else None,
                             "status": (("public_verified_provider_thumbnail_warning"
                                          if matches[0].get("post_id") in verified_warning_posts
                                          else matches[0].get("status"))
                                         if len(matches) == 1 else "missing")})
                if len(matches) != 1:
                    errors.append(slot_label + ": expected exactly one active SHORT at " +
                                  due.isoformat() + ", found " + str(len(matches)))
                elif (matches[0].get("status") in UNCERTAIN and
                      matches[0].get("post_id") not in verified_warning_posts):
                    p = matches[0]
                    errors.append(slot_label + ": existing " + str(p.get("post_id")) +
                                  " UUID " + str(p.get("metricool_uuid") or "unconfirmed") +
                                  " is " + str(p["status"]) + " (Metricool " +
                                  str(p.get("provider_status", "unknown")) +
                                  "); not PUBLISHED/live verified; preserve existing destination")

    report = {"ok": not errors, "checked_at": now.isoformat(),
              "week_start": monday.isoformat() if monday else None,
              "basis": "committed ledger plus fresh independent YouTube evidence; NOT live Metricool",
              "reserved_month": count, "limit": limit,
              "monthly_budgets": budgets,
              "slots": rows, "errors": errors, "warnings": warnings}
    return report


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("--root", default=".")
    arg.add_argument("--now", default=None)
    # Live verification is the default for both CI and the daily publisher.
    # Offline callers must explicitly opt out; an offline check cannot claim PASS
    # for TT-009's historic thumbnail-only provider warning.
    arg.add_argument("--verify-public-thumbnail-warnings", action="store_true",
                     default=True)
    arg.add_argument("--offline-public-verification",
                     dest="verify_public_thumbnail_warnings", action="store_false")
    args = arg.parse_args()
    now = datetime.fromisoformat(args.now) if args.now else datetime.now(timezone.utc)
    root = Path(args.root)
    evidence = probe_public_thumbnail_warnings(root) if args.verify_public_thumbnail_warnings else {}
    report = audit(root, now, verified_public_checks=evidence)
    print(json.dumps(report, indent=2))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as file:
            file.write("## Toxic Tales readiness watchdog\n\n")
            file.write("**" + ("PASS" if report["ok"] else "FAIL") + "** " +
                       report["checked_at"] + " (Europe/Vienna)\n\n")
            file.write("Repository receipts only; existing daily publisher must "
                       "verify the actual Metricool calendar.\n\n")
            for row in report["slots"]:
                file.write("- " + row["slot"] + ": " + str(row["post_id"]) + "\n")
            for error in report["errors"]:
                file.write("- **FAIL:** " + error + "\n")
            for warning in report["warnings"]:
                file.write("- **WARNING:** " + warning + "\n")
    if not report["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

