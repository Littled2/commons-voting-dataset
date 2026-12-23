"""
Links divisions to the text of the motion voted on, and works out what kind of vote each was.

Motion text comes from mySociety's Parliamentary Motions dataset (CC BY 4.0),
https://github.com/mysociety/parl-motion-detector

Every division is classified twice, from its title and from its motion text, and
the two answers are compared. The definitions are in the README.
"""

import re
from collections import defaultdict
from datetime import date

# The most days a deferred or late-published division can appear in Hansard after it was held.
MAX_DAYS_LATE = 14


def clean(text):
    text = (text or "").replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text).strip()


def first_match(rules, text):
    for label, pattern in rules:
        if re.search(pattern, text, re.IGNORECASE):
            return label
    return None


# ---------------------------------------------------------------- classification
# In each list the first matching rule wins, so the order matters.

TITLE_TYPES = [
    ("Sit in private", r"\bsit in private\b|private sitting"),
    ("Closure", r"closure motion|^closure\b|: closure$"),
    # Amendments named after their proposer or lettered, except those covered by a more specific type.
    ("Amendment", r"^(?!.*\b(lords|LAs?|reasoned|second reading|third reading|new clause)\b)"
                  r".*('s (amdt|amendment)\b(?! \d)|\bamendment to (business of|money resolution)"
                  r"|\bamendment \([a-z]\) to (the|proceedings)\b|\bamendment( \([a-z]\))?$)"),
    ("Main motion", r"\bmain (motion|question)\b|\bmotion,? as amended|\(no\. ?\d+\) \(as amended\)$"
                    r"|early parliamentary general election( motion)?$|'s motion [a-z]\b|^emergency debate"
                    r"|motion to nominate|^nomination of members"),
    ("Adjournment", r"\badjourn"),
    ("Leave to bring in a bill", r"(ten|10)[ -]minute rule"),
    ("Carry-over or revival", r"carry[ -]?over|\brevival\b"),
    ("Programme or timetable", r"programme( \(?no\. ?\d+\)?)? motion|\(programme\)|allocation of time|business of the house|timetable motion"),
    ("Response to Lords", r"\blords (amendment|amdt|reason|message)|\bLAs? ?\d|in lieu of|\bCCLM\b|insist on (commons )?(amendment|amdt)"
                          r"|lords in the\w* amendment|motion to (disagree|insist)"),
    ("Reasoned amendment", r"reasoned amendment|\bsecond reading\b.*\b(amdt|amendment)$"),
    ("Second reading", r"\b(second reading|2nd reading|2R)\b"),
    ("Third reading", r"\b(third reading|3rd reading|3R)\b"),
    ("Clause stand part", r"\bstand part\b(?<!original words stand part)"),
    ("Original words stand part", r"original words"),
    ("Amendment", r"\b(amendments?|amdts?) \(?[a-z]{1,3}\)?,? (to|and) (amendment|new clause|\()"),
    ("New clause or schedule", r"\bnew (clause|schedule)|\b(NC|NS) ?\d"),
    ("Clause stand part", r"\bcommittee\b.*\b(clause|schedule)s? \d+$"),
    ("Budget or financial resolution", r"budget resolution|money resolution|ways and means|\bestimates?\b|future taxation"),
    ("Annulment of legislation", r"motions? to annul|\bannul|\brevoke|^humble address:.*\b(order|regulations|rules) (19|20)\d\d"),
    ("Approval of legislation or report", r"\b(regulations|order|rules|report|code of practice) ?\(?(no\. ?\d+\)? ?)?((19|20)\d\d)|^(the )?draft\b|\(SI,? |\breport \(.*\) 20\d\d|code of practice"),
    ("Amendment", r"\b(amendments?|amdts?) (no\.? ?)?([a-z]{0,3}\d+|\(?[a-z]\)?(?=$|[ ,:;.)]))|(government|prime minister's|govt) amendment|\bamdts?\b"),
]

TEXT_TYPES = [
    ("Sit in private", r"that the house (do )?sit in private|^question put forthwith \(standing order no\. ?163\)|motions to sit in private"),
    ("Closure", r"that the question (be now|now be) put\b|^claimed to move the closure"),
    ("Reasoned amendment", r"declines to give (a |the |this )?.{0,120}?(second|third) reading|reasoned amendment"),
    ("Original words stand part", r"that the original words stand part"),
    ("Amendment", r"^(question put[^,]{0,60}, that the amendment be made|i beg to move,? (an )?amendment|amendments? (proposed|made)\b"
                  r"|amendment \d+[a-z]?, (in )?(page|clause)|amendment \([a-z]\))(?!.{0,80}\blords amendment)"),
    ("Programme or timetable", r"following provisions (shall|will) (apply|have effect)|\(programme\)|allocation of time|that the order of .{0,250}\bbe varied"
                               r"|precedence shall be given|that,? at (this day's|today's) sitting"),
    ("Carry-over or revival", r"proceedings on .{0,200}\b(resumed|lapse)|carry-over|that the promoter of the .{0,200}\bbill"),
    ("Leave to bring in a bill", r"that leave be given to bring in a bill"),
    ("Response to Lords", r"\blords\b.{0,40}\bamendments?\b.{0,20}\d|with the lords in their|lords reason|in lieu of|reasons to be assigned to the lords"),
    ("Amendment", r"that the proposed words be there added|that the amendment be made|(i beg to move|amendment proposed:?|beg to move) ?(an )?amendment|^to leave out from"),
    ("New clause or schedule", r"^new (clause|schedule)|that the (clause|schedule) be (now )?(read )?a second ?time|clause text:|(clause|schedule)[^.]{0,40} be added to the bill|^[^\w(]\(1\)"),
    ("Clause stand part", r"(clause|schedule)s?\b.{0,40} stand part of the bill"),
    ("Second reading", r"that the bill (be now|now be|be) read a second ?time"),
    ("Third reading", r"that the bill (be now|now be|be) read (the|a) third time"),
    ("Annulment of legislation", r"be annulled|be revoked"),
    ("Approval of legislation or report", r"(regulations|order|rules|code|report|scheme|principles|statement|reductions)\b.{0,400}\b(laid before this house|be approved)"),
    ("Budget or financial resolution", r"^(motion made, and )?question put( forthwith)?[^.]{0,40}, that,? ?(—|\(|provision|for the year|income tax|\(?notwithstanding)|it is expedient to (authorise|amend the law)|for the year ending|money provided by parliament|income tax is charged"),
    ("Adjournment", r"that (the debate|this house|the house) (be now adjourned|do now adjourn)|\bdo adjourn (until|from)"),
    ("Main motion", r"that this house|an humble address|^main question put|^motion \([a-z]\)|^ordered, that (?!the debate|a bill|a committee)"
                    r"|^(i beg to move|motion made, and question (put|proposed)[^,]{0,60}|resolved),? (\(1\) )?that\b"),
]

# Pairs where the title is a more specific version of what the text says, so they agree.
MORE_SPECIFIC = {("Reasoned amendment", "Amendment"), ("Response to Lords", "Amendment")}

CONTEXTS = [
    ("Opposition day", r"\bopposition (day|motion)\b"),
    ("King's or Queen's Speech", r"(king|queen)'?s speech|address in reply"),
    ("Budget", r"budget resolution"),
    ("Proposed bill", r"(ten|10)[ -]minute rule"),
    ("Bill", r"\bbills?\b|\blords amendment|(report|committee|remaining) stages?\b|\b(second|third) reading\b"),
    ("Secondary legislation", r"\b(regulations|order|rules) ?(\(no\. ?\d+\) ?)?(19|20)\d\d|^(the )?draft\b|\(SI,? |code of practice"),
    ("Estimates or finance", r"\bestimates?\b|money resolution|ways and means|finance report|council tax"),
    ("House business", r"\bsit in private\b|closure|adjourn|business of the house|standing order|privilege|restoration and renewal"),
]

STAGES = [
    ("Lords amendments", r"\blords (amendment|amdt|reason|message)|\bLAs? ?\d|\bCCLM\b|in lieu of|insist on (commons )?(amendment|amdt)|lords in the\w* amendment|motion to (disagree|insist)"),
    ("Second reading", r"\b(second reading|2nd reading|2R)\b"),
    ("Third reading", r"\b(third reading|3rd reading|3R)\b"),
    ("Committee", r"\bcommittee\b"),
    ("Report", r"\breport\b|remaining stages"),
]


ALL_TYPES = {label for label, _ in TITLE_TYPES + TEXT_TYPES} | {"Unclear"}


def classify(title, motion_text=None):
    """
    Return (context, stage, motion type, type from title, type from text, source).

    Source is one of:
        both       title and text agree
        title      only the title gave an answer
        text       only the text gave an answer
        conflict   they disagree; the title's answer is used, and it needs checking
        unclear    neither gave an answer
    """
    title, motion_text = clean(title), clean(motion_text)

    context = first_match(CONTEXTS, title) or "Other"
    from_title = first_match(TITLE_TYPES, title)
    from_text = first_match(TEXT_TYPES, motion_text) if motion_text else None
    if from_text == "Closure" and from_title is None:
        # The closure is often agreed without a recorded vote, and the division that
        # follows is on the main question. Only trust it when the title says so too.
        from_text = None

    # Where a bill's title doesn't give the stage, the motion sometimes does.
    stage = None
    if context == "Bill":
        stage = first_match(STAGES, title)
        if stage is None and from_text in ("Second reading", "Third reading"):
            stage = from_text
        if stage is None and "Reasoned amendment" in (from_title, from_text):
            refused = re.search(r"declines to give .{0,120}?(second|third) reading", motion_text, re.IGNORECASE)
            stage = f"{refused[1].capitalize()} reading" if refused else None

    if from_title and from_text:
        agree = from_title == from_text or (from_title, from_text) in MORE_SPECIFIC
        source = "both" if agree else "conflict"
    elif from_title:
        source = "title"
    elif from_text:
        source = "text"
    else:
        source = "unclear"
    return context, stage, from_title or from_text or "Unclear", from_title, from_text, source


# ---------------------------------------------------------------- matching

REFERENCES = {
    "lords": r"(?:lords (?:amendments?|amdts?|reasons?)|lords in their amendments?|\bLAs?)((?:,? ?(?:and|to|no\.)? ?\d+[a-z]*)+)",
    "new clause": r"(?:new clauses?|\bNC)((?:,? ?(?:and|to)? ?\d+[a-z]*)+)",
    "new schedule": r"(?:new schedules?|\bNS)((?:,? ?(?:and|to)? ?\d+[a-z]*)+)",
    "clause": r"(?<!new )\bclauses?((?:,? ?(?:and|to)? ?\d+[a-z]*)+)",
    "amendment": r"(?<!lords )(?<!their )(?<!commons )\b(?:amendments?|amdts?)(?: proposed:| made:)?(?: ?no\.)?((?:,? ?(?:and|to)? ?\d+[a-z]*)+)",
}
COMMON_WORDS = set("""
    that this house bill motion question lords amendment amendments clause reading second third
    draft which were laid before with from order regulations opposition committee report stage
    stages government disagree proposed made insert leave page line england approved
""".split())


def references(text):
    """Return the numbered items mentioned, such as {'new clause': {'39'}}."""
    found = {}
    for kind, pattern in REFERENCES.items():
        numbers = {n.lower() for group in re.findall(pattern, text, re.IGNORECASE)
                   for n in re.findall(r"\d+[a-z]*", group, re.IGNORECASE)}
        if numbers:
            found[kind] = numbers
    return found


def words(text):
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in COMMON_WORDS}


# The kind of item a type of vote is about. A vote on amendment 291 to clause 52
# mentions both numbers, but only the amendment's identifies it.
SUBJECT = {
    "Response to Lords": ["lords"],
    "New clause or schedule": ["new clause", "new schedule"],
    "Clause stand part": ["clause"],
    "Amendment": ["amendment"],
}


def compare(division, motion):
    """
    Score how well a division's title fits a motion, from 0 to 1.
    None means they contradict each other: a different kind of vote, or different item numbers.
    """
    title = clean(division["Title"])
    text = clean(f"{motion['motion_title']} {motion['motion_text'][:1500]}")
    title_type = first_match(TITLE_TYPES, title)
    text_type = first_match(TEXT_TYPES, clean(motion["motion_text"]))

    if title_type and text_type and title_type != text_type and (title_type, text_type) not in MORE_SPECIFIC:
        return None
    if text_type == "Closure" and title_type is None:
        return None  # see classify

    ours, theirs = references(title), references(text)
    for kind in SUBJECT.get(title_type, []):
        if kind in ours and kind in theirs:
            return 1.0 if ours[kind] & theirs[kind] else None

    title_words = words(title)
    overlap = len(title_words & words(text)) / len(title_words) if title_words else 0.0
    if title_type and title_type == text_type:
        return 0.4 + 0.6 * overlap
    return 0.8 * overlap


def match_motions(divisions, motions):
    """
    Pair divisions with motions. Returns {DivisionId: (motion, how)}, where how is:
        confirmed  numbers or wording in the title match the motion
        order      matched by position in the day's votes, with nothing to contradict it

    divisions: dicts with DivisionId, Date, Title and IsDeferred, in the order they took place
    motions:   dicts with division_gid, date, motion_gid, motion_title and motion_text
    """
    def position(motion):
        column, item = motion["division_gid"].rsplit(".", 2)[1:]
        return int(column), int(item)

    def is_deferred(motion):
        return "deferred division" in motion["motion_title"].lower()

    motions = sorted(motions, key=lambda m: (m["date"], position(m)))
    our_days, their_days = defaultdict(list), defaultdict(list)
    for d in divisions:
        if not d["IsDeferred"]:
            our_days[d["Date"][:10]].append(d)
    for m in motions:
        if not is_deferred(m):
            their_days[m["date"]].append(m)

    matched, used = {}, set()

    def accept(d, m, score):
        matched[d["DivisionId"]] = (m, "confirmed" if score >= 0.4 else "order")
        used.add(m["division_gid"])

    # 1. Days where both sources have the same number of votes: pair them in order,
    #    unless any pair contradicts.
    for day, ours in our_days.items():
        theirs = their_days.get(day, [])
        if len(ours) != len(theirs):
            continue
        table = [[compare(d, m) for m in theirs] for d in ours]
        scores = [row[i] for i, row in enumerate(table)]
        # Two similar votes on one day can be listed in a different order.
        if None not in scores and all(
            score >= max(s for s in row if s is not None) - 0.1 for score, row in zip(scores, table)
        ):
            for d, m, score in zip(ours, theirs, scores):
                accept(d, m, score)

    # 2. Everything else, including deferred and late-published divisions: take the
    #    best-fitting pairs first, and only where the wording supports it.
    by_day = defaultdict(list)
    for m in motions:
        if m["division_gid"] not in used:
            by_day[date.fromisoformat(m["date"]).toordinal()].append(m)

    candidates = []
    for d in divisions:
        if d["DivisionId"] in matched:
            continue
        held = date.fromisoformat(d["Date"][:10]).toordinal()
        # A vote after midnight is recorded in Hansard under the previous day.
        for late in range(-1, MAX_DAYS_LATE + 1):
            for m in by_day.get(held + late, []):
                if bool(d["IsDeferred"]) != is_deferred(m) and not d["IsDeferred"]:
                    continue
                score = compare(d, m)
                if score is not None and score >= 0.4:
                    candidates.append((-round(score, 2), abs(late), d["Date"], position(m), d, m))
    for _, _, _, _, d, m in sorted(candidates, key=lambda c: (c[:4], c[4]["DivisionId"])):
        if d["DivisionId"] not in matched and m["division_gid"] not in used:
            accept(d, m, 1.0)

    return matched


def hansard_url(division_gid):
    """TheyWorkForYou's page for the division, which links on to Hansard."""
    return "https://www.theyworkforyou.com/debates/?id=" + division_gid.rsplit("/", 1)[1]
