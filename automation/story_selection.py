"""Pre-render paper competition for new Toxic Tales episodes.

Keep story_contest inside the episode, before signing its editorial source.
Each candidate records doi, pmcid, topic (organism + phenomenon), hook,
finding, limit, visual, viewer (why watch), scientist (evidence and insight),
story, science and discovery. The contest also records two independent
reviews of the winning script, comparison (why this wins over
the alternative) and novelty (how it differs from prior coverage). Append
future story_leads.json entries with from_episode set to the next unused ID.

This checks the decision record and source identity. It cannot verify the
paper, licensing, semantic originality, a score's accuracy or audience appeal.
"""
import hashlib
import re
from urllib.parse import urlsplit

if __package__:
    from .fetch_open_papers import DOI, PMCID
else:
    from fetch_open_papers import DOI, PMCID


def serial(value):
    if not isinstance(value, str) or not re.fullmatch(r"TT-[0-9]{3,}", value):
        raise ValueError(f"Invalid story identity: {value!r}")
    n = int(value[3:])
    if n < 1 or value != f"TT-{n:03}":
        raise ValueError(f"Noncanonical story identity: {value!r}")
    return n


def _identity(row):
    if not isinstance(row, dict):
        raise ValueError("Expected a candidate record")
    doi, pmcid = row.get("doi"), row.get("pmcid")
    if not (isinstance(doi, str) and DOI.fullmatch(doi)
            and isinstance(pmcid, str) and PMCID.fullmatch(pmcid)):
        raise ValueError("Each lead needs its original DOI and PMCID")
    return doi.casefold(), pmcid


def _pmcid(ep):
    url = (ep.get("evidence") or {}).get("full_text_url") if isinstance(ep.get("evidence"), dict) else ""
    parsed = urlsplit(url or "")
    host, path = parsed.netloc.lower(), parsed.path.rstrip("/")
    if host in {"pmc.ncbi.nlm.nih.gov", "europepmc.org", "www.europepmc.org"} and parsed.scheme == "https":
        match = re.fullmatch(r"/articles/(PMC[1-9][0-9]*)", path)
        if not match and host.endswith("europepmc.org"):
            match = re.fullmatch(r"/article/PMC/(?:PMC)?([1-9][0-9]*)", path)
            return "PMC" + match[1] if match else ""
        return match[1] if match else ""
    return ""


def _words(text):
    return re.findall(r"[^\W_]+", text.casefold()) if isinstance(text, str) else []


def _topic(text):
    # Catch changes of case, punctuation, word order and straightforward plurals.
    return frozenset(w.removesuffix("s") for w in _words(text)
                     if w not in {"a", "an", "the", "of", "on", "and", "in", "to", "with"})


# Frozen episodes predate contest records. Include the known alternative spider paper.
PAST_TOPICS = (
    "trout methamphetamine", "fish personality pollution", "freshwater predator recovery",
    "fish eggs duck gut", "wood frog freezing", "diving bell spider oxygen",
    "bumblebee ball rolling", "bumblebee play", "archerfish human faces", "ant rescue",
    "crow water displacement", "spider sleep", "jumping spider sleep", "octopus chemical trails",
    "frog foot flagging", "flashlight fish feeding", "hermit crab microplastics",
    "insect artificial light", "snail predator odour wall", "water bug clothianidin",
    "guppy jumping", "guppy backwards takeoff", "toad ant seed removal",
)


def _require_text(row, schema, used):
    for field, minimum in schema.items():
        words = _words(row.get(field))
        key = tuple(words)
        if (len(set(words)) < minimum or key in used or
                set(words) & {"todo", "tbd", "placeholder", "lorem"}):
            raise ValueError(f"Missing, placeholder or repeated {field} rationale")
        used.add(key)


def rank_key(row):
    """Sort ascending. Integer hundredths avoid float-dependent tie results."""
    return -(55 * row["story"] + 45 * row["science"]), -row["science"], row["doi"].casefold()


QUALIFYING = {"tested_consequence", "tested_explanation", "unexpected_interaction"}
EXCLUDED = {"description_only", "predictable", "speculation_only", "vetoed"}
FACTORS = ("surprise", "stakes", "evidence", "clarity", "retell")


def _discovery_passes(row, used):
    """Keep the reasons for rejecting a lead. Never promote it on total score."""
    d = row.get("discovery")
    if (not isinstance(d, dict) or not isinstance(d.get("kind"), str)
            or d["kind"] not in QUALIFYING | EXCLUDED):
        raise ValueError("Missing or unknown discovery kind")
    _require_text(d, {"expectation": 5, "comparison": 6, "consequence": 5}, used)
    if d["kind"] in EXCLUDED:
        _require_text(d, {"reason": 6}, used)
    scores = d.get("scores")
    if (not isinstance(scores, dict) or set(scores) != set(FACTORS)
            or any(type(v) is not int or v not in (0, 1, 2) for v in scores.values())
            or row["story"] != max(1, sum(scores.values()))):
        raise ValueError("Story must match five discovery scores of 0, 1 or 2")
    return (d["kind"] in QUALIFYING and row["story"] >= 9 and row["science"] >= 8
            and all(scores[key] == 2 for key in ("surprise", "stakes", "evidence")))


def _narration(ep):
    production = ep.get("production")
    segments = production.get("segments") if isinstance(production, dict) else None
    if not isinstance(segments, list) or not all(isinstance(s, dict) for s in segments):
        raise ValueError("Missing spoken script for discovery review")
    lines = [s.get("speech", "") for s in segments]
    if not all(isinstance(line, str) for line in lines) or not any(lines):
        raise ValueError("Invalid spoken script for discovery review")
    return "\n".join(lines)


def narration_sha256(ep):
    return hashlib.sha256(_narration(ep).encode("utf-8")).hexdigest()


def _check_reviews(ep, contest, winner, used):
    """Both reviewers may veto. Check their observations against the actual narration."""
    reviews = contest.get("reviews")
    if not isinstance(reviews, dict) or str(reviews.get("doi")).casefold() != winner["doi"].casefold():
        raise ValueError("Independent reviews must identify the winning DOI")
    if reviews.get("narration_sha256") != narration_sha256(ep):
        raise ValueError("Missing or stale independent reviews of this narration")
    authors = {tuple(_words(source.get("script_author"))) for source in (ep, ep["production"])}
    authors.discard(())
    if not authors:
        raise ValueError("Missing script author for independent reviews")
    reviewers = set(authors)
    for role, fields in (("scientist", {"objection": 5, "support": 6, "boundary": 5}),
                         ("viewer", {"takeaway": 5, "why_share": 5})):
        review = reviews.get(role)
        if not isinstance(review, dict) or review.get("decision") != "pass":
            raise ValueError(f"{role} veto or missing independent review")
        reviewer = tuple(_words(review.get("reviewer")))
        if (not reviewer or reviewer in reviewers or review.get("independent_from_script_author") is not True or
                set(reviewer) & {"todo", "tbd", "placeholder", "none", "unknown", "pass"}):
            raise ValueError("Require two distinct independent reviewers")
        reviewers.add(reviewer)
        _require_text(review, fields, used)
    viewer = reviews["viewer"]
    if len(_words(viewer["takeaway"])) > 25:
        raise ValueError("Cold viewer takeaway must fit in 25 words")
    speech = _words(_narration(ep))
    # Word budgets are a pre-render proxy. Time the actual export separately.
    previous_end = 0
    for field, end in (("stakes_quote", 22), ("result_quote", (len(speech) + 1) // 2)):
        quote = _words(viewer.get(field))
        start = next((i for i in range(previous_end, min(end, len(speech)) - len(quote) + 1)
                      if speech[i:i + len(quote)] == quote), None)
        if (len(set(quote)) < 4 or start is None or
                (field == "result_quote" and quote == _words(viewer["stakes_quote"]))):
            raise ValueError(f"Missing, late or repeated spoken {field}")
        previous_end = start + len(quote)


def validate_contests(episodes, slate, posts):
    """Check in production-ID order. Never compare a decision against future choices."""
    if not isinstance(slate, list) or not slate:
        raise ValueError("Missing or invalid story_leads.json")
    sorted_eps = sorted(episodes, key=lambda e: serial(e["id"]))
    topics = {_topic(t) for t in PAST_TOPICS}
    published_dois, published_pmcs = set(), {"PMC9388130"}
    # A previous losing candidate may compete again but no longer counts as fresh.
    known_dois, known_pmcs = {}, {}
    decisions = {}
    seen_ids = set()
    for ep in sorted_eps:
        name = ep["id"]
        number = serial(name)
        if name in seen_ids:
            raise ValueError(f"Duplicated source {name}")
        seen_ids.add(name)
        if number > 21:
            for post in posts:
                if post.get("doi") and (not post.get("episode_id") or serial(post["episode_id"]) < number):
                    published_dois.add(post["doi"].casefold())
            for lead in slate:
                if serial(lead.get("from_episode", "TT-022")) <= number:
                    doi, pmcid = _identity(lead)
                    known_dois[doi], known_pmcs[pmcid] = pmcid, doi
            contest = ep.get("story_contest")
            rows = contest.get("candidates") if isinstance(contest, dict) else None
            if not isinstance(rows, list) or len(rows) < 6:
                raise ValueError(f"{name}: screen at least six different papers")
            used = set()
            _require_text(contest, {"comparison": 7, "novelty": 7}, used)
            found_dois, found_pmcs, found_topics = set(), set(), set()
            eligible, fresh = [], 0
            for row in rows:
                doi, pmcid = _identity(row)
                topic = _topic(row.get("topic"))
                if (doi in published_dois or pmcid in published_pmcs or topic in topics
                        or doi in found_dois or pmcid in found_pmcs or topic in found_topics):
                    raise ValueError(f"{name}: duplicate or already covered paper/topic: {doi}")
                if len(topic) < 2:
                    raise ValueError(f"{name}: describe both organism and phenomenon in topic")
                if known_dois.get(doi, pmcid) != pmcid or known_pmcs.get(pmcid, doi) != doi:
                    raise ValueError(f"{name}: DOI/PMCID pair conflicts with existing lead")
                fresh += doi not in known_dois and pmcid not in known_pmcs
                known_dois[doi], known_pmcs[pmcid] = pmcid, doi
                found_dois.add(doi)
                found_pmcs.add(pmcid)
                found_topics.add(topic)
                _require_text(row, {"hook": 3, "finding": 5, "limit": 5, "visual": 5,
                                    "viewer": 5, "scientist": 5}, used)
                if any(type(row.get(k)) is not int or not 1 <= row[k] <= 10 for k in ("story", "science")):
                    raise ValueError(f"{name}: story and science must be integers from 1 to 10")
                if _discovery_passes(row, used):
                    eligible.append(row)
            if fresh < 2:
                raise ValueError(f"{name}: need two fresh leads beyond slate and earlier contests")
            if not eligible:
                raise ValueError(f"{name}: no discovery clears the quality floors, seek new studies")
            winner = min(eligible, key=rank_key)
            if _identity(winner) != (str(ep.get("doi")).casefold(), _pmcid(ep)):
                raise ValueError(f"{name}: DOI and full-text URL must match best eligible paper {winner['doi']}")
            _check_reviews(ep, contest, winner, used)
            story = ep.get("editorial_story")
            if not isinstance(story, dict):
                raise ValueError(f"{name}: missing editorial story")
            _require_text(story, {"question": 3, "narrative_arc": 7, "closing_payoff": 5}, set())
            topics.add(_topic(winner["topic"]))
            decisions[name] = {"doi": winner["doi"], "weighted_score": -rank_key(winner)[0] / 100,
                               "screened": len(rows), "fresh": fresh}
        if ep.get("doi"):
            published_dois.add(ep["doi"].casefold())
        published_pmcs.add(_pmcid(ep))
        topics.update(_topic(ep.get(k)) for k in ("title", "paper_title", "hook"))
    return decisions
