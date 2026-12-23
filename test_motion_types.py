"""Run with: python -m unittest"""

import unittest

from motion_types import classify, match_motions


def division(id, date, title, deferred=0):
    return {"DivisionId": id, "Date": date, "Title": title, "IsDeferred": deferred}


def motion(gid, title, text):
    return {"division_gid": f"uk.org.publicwhip/debate/{gid}", "motion_gid": gid,
            "date": gid[:10], "motion_title": title, "motion_text": text}


class ClassifyTests(unittest.TestCase):
    def check(self, expected_type, expected_source, title, text=None):
        _, _, motion_type, _, _, source = classify(title, text)
        self.assertEqual((motion_type, source), (expected_type, expected_source))

    def test_reasoned_amendment_is_not_a_second_reading(self):
        self.check("Reasoned amendment", "both", "Finance Bill: Reasoned Amendment to Second Reading",
                   "I beg to move an amendment, to leave out from “That” to the end of the Question and add: "
                   "“this House declines to give a Second Reading to the Finance Bill”")

    def test_opposition_day_depends_on_the_question_put(self):
        self.check("Original words stand part", "text", "Opposition Day: Immigration",
                   "Question put (Standing Order No. 31(2)), That the original words stand part of the Question.")
        self.check("Main motion", "text", "Opposition Day: Family businesses",
                   "I beg to move, That this House regrets that the Government has not supported businesses.")

    def test_programme_in_a_name_is_not_a_programme_motion(self):
        self.check("Unclear", "unclear", "Restoration and Renewal of the Palace of Westminster Programme (Motion)")

    def test_named_amendments(self):
        self.check("Reasoned amendment", "title", "Parliamentary Constituencies Bill: Second Reading: Keir Starmer's Amdt")
        self.check("Amendment", "title", "Overseas Electors Bill: amendment to Money Resolution")
        self.check("Amendment", "title", "Agriculture Bill: Report Stage: Amendment  39 (Deidre Brock)")
        self.check("Main motion", "title", "Main motion, as amended by amendment (a), on UK's withdrawal from the European Union")

    def test_lords_amendments_can_be_abbreviated(self):
        self.check("Response to Lords", "title", "Immigration Bill Lords Amdt 87: Motion to disagree")

    def test_closure_needs_the_title_to_agree(self):
        text = "claimed to move the closure (Standing Order No. 36). Question put forthwith, That the Question be now put."
        self.check("Unclear", "unclear", "Opposition Day: Repeal of the Public Order Act 2023", text)
        self.check("Closure", "both", "Copyright Bill: Second Reading: Closure", text)

    def test_disagreement_is_flagged(self):
        self.check("New clause or schedule", "conflict", "Employment Rights Bill Report Stage: New Schedule 2",
                   "Amendments made: 246, page 155, line 2, at end insert")

    def test_stage_and_context(self):
        self.assertEqual(classify("Finance Bill: committee: Clause 72 stand part ")[:3],
                         ("Bill", "Committee", "Clause stand part"))


class MatchTests(unittest.TestCase):
    def test_contradictory_numbers_are_not_linked(self):
        result = match_motions(
            [division(1, "2025-03-17T20:22:00", "Schools Bill Report Stage: New Clause 36")],
            [motion("2025-03-17c.115.2", "Schools Bill: New Clause 18", "That the clause be read a Second time.")])
        self.assertEqual(result, {})

    def test_a_different_kind_of_vote_is_not_linked(self):
        result = match_motions(
            [division(1, "2019-01-08T20:08:00", "Finance (No.3) Bill report stage: New Clause 18")],
            [motion("2019-01-08b.282.0", "Finance (No. 3) Bill", "Amendment 7, page 67, line 19, at end insert")])
        self.assertEqual(result, {})

    def test_deferred_division_published_later(self):
        result = match_motions(
            [division(1, "2026-11-04T00:00:00", "Draft Housing (Tenancy Deposit Schemes) Order 2026", 1),
             division(2, "2026-11-04T00:00:00", "Draft Private Rented Sector Database Regulations 2026", 1)],
            [motion("2026-11-10c.142.4", "Deferred Divisions: Housing",
                    "That the draft Housing (Tenancy Deposit Schemes) Order 2026, which was laid before this House, be approved."),
             motion("2026-11-10c.146.0", "Deferred Divisions: Housing",
                    "That the draft Private Rented Sector Database Regulations 2026, which were laid before this House, be approved.")])
        self.assertEqual({k: m["motion_gid"] for k, (m, _) in result.items()},
                         {1: "2026-11-10c.142.4", 2: "2026-11-10c.146.0"})


if __name__ == "__main__":
    unittest.main()
