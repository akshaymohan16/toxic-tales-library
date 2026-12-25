"""Pre-render paper competition for new Toxic Tales episodes.

Keep story_contest inside the episode, before signing its editorial source.
Each candidate records doi, pmcid, topic (organism + phenomenon), hook,
finding, limit, visual, viewer (why watch), scientist (evidence and insight),
story and science. The contest also records comparison (why this wins over
the alternative) and novelty (how it differs from prior coverage). Append
future story_leads.json entries with from_episode set to the next unused ID.

This checks the decision record and source identity. It cannot verify the
paper, licensing, semantic originality, a score's accuracy or audience appeal.
"""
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
                if row["story"] >= 8 and row["science"] >= 7:
                    eligible.append(row)
            if fresh < 2:
                raise ValueError(f"{name}: need two fresh leads beyond slate and earlier contests")
            if not eligible:
                raise ValueError(f"{name}: no story clears both quality floors")
            winner = min(eligible, key=rank_key)
            # Keep the commissioned preview separate pending the owner's format decision.
            if _identity(winner)[0] == "10.1371/journal.pone.0038951" or _identity(winner)[1] == "PMC3374759":
                raise ValueError(f"{name}: Pilot held for format review. Select a different eligible paper.")
            if _identity(winner) != (str(ep.get("doi")).casefold(), _pmcid(ep)):
                raise ValueError(f"{name}: DOI and full-text URL must match best eligible paper {winner['doi']}")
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
