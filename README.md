# Commons Voting Dataset

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25581401.svg)](https://doi.org/10.5281/zenodo.25581400)

How every MP voted in House of Commons divisions since March 2016, in one SQLite database. Each vote is linked to the MP's party, constituency and majority at the time, and each division to the kind of motion it decided. The notebook that built it is included, so you can update the data or collect a different period.

It is structured for studying party cohesion, rebellion and co-voting networks. It includes the text of motions where available, but not debates.

## Release figures

| | |
|---|---|
| Period | 2016-03-09 to 2026-12-16 |
| Divisions | 2,475, of which 185 deferred |
| MPs | 1,269 |
| Vote records | 1,597,922 (600,523 Aye, 571,993 No, 425,406 no vote recorded) |
| Votes linked to a constituency and majority | 99.99% |
| MPs recorded under more than one party label | 131 |
| Divisions where official totals differ from the names listed | 1,558 (largest gap 32) |
| Divisions linked to their motion text | 2,123 |
| Basis for motion type | 1,860 title and text agree, 333 title only, 240 text only, 9 checked by hand, 33 unclear |

| Parliament | Session | Divisions | First | Last |
|---|---|---|---|---|
| 56 | 2015-16 | 57 | 2016-03-09 | 2016-05-11 |
| 56 | 2016-17 | 198 | 2016-05-25 | 2017-04-19 |
| 57 | 2017-19 | 446 | 2017-06-28 | 2019-09-26 |
| 57 | 2019 | 17 | 2019-10-15 | 2019-10-31 |
| 58 | 2019-21 | 283 | 2019-12-20 | 2021-04-28 |
| 58 | 2021-22 | 270 | 2021-05-18 | 2022-04-27 |
| 58 | 2022-23 | 355 | 2022-05-17 | 2023-10-25 |
| 58 | 2023-24 | 160 | 2023-11-14 | 2024-05-24 |
| 59 | 2024-26 | 515 | 2024-07-22 | 2026-04-28 |
| 59 | 2026-27 | 174 | 2026-05-19 | 2026-12-16 |

The data starts on 9 March 2016, the earliest division in Parliament's API, so the 2015–16 session is incomplete. Division numbers 212 and 213 of that session are also missing.

## Quick start

You don't need to run the collector to use the data. Download [`commons_votes.db`](https://github.com/Littled2/commons-voting-dataset/raw/main/commons_votes.db) and open it with any SQLite client, or with Python:

```python
import sqlite3
import pandas as pd

conn = sqlite3.connect("commons_votes.db")

votes = pd.read_sql("SELECT * FROM VotesFull WHERE Parliament = 59", conn)
```

`VotesFull` is a ready-joined view with one row per MP per division: the vote, type of motion, party, constituency, majority, gender and whether the MP held a post.

## What's in the database

| Table | One row per | Main columns |
|---|---|---|
| `Divisions` | Division | `DivisionId`, `Parliament`, `Session`, `Date`, `Number`, `Title`, `AyeCount`, `NoCount`, `IsDeferred` |
| `Motions` | Division | `DivisionId`, `Context`, `Stage`, `MotionType`, `TypeSource`, `MotionText`, `MotionMatch`, `HansardUrl` |
| `Votes` | MP per division | `DivisionId`, `MemberId`, `PartyId`, `ElectionId`, `Vote`, `SubParty`, `ProxyName` |
| `Tellers` | Teller per division | `DivisionId`, `MemberId`, `PartyId`, `TellerType` (`Aye` or `No`) |
| `Members` | MP | `MemberId`, `Name`, `ListAs` (sort name), `Gender`, `FirstElected`, `MemberFrom` (latest constituency) |
| `Elections` | Time an MP was elected | `ElectionId`, `MemberId`, `PollingDate`, `Type`, `Constituency`, `ConstituencyCode` (ONS), `Region`, `Majority`, `ValidVotes`, `Electorate`, `VoteShare` |
| `Posts` | Government or opposition post | `MemberId`, `Type`, `Name`, `Department`, `StartDate`, `EndDate` |
| `Parties` | Party | `PartyId`, `Name`, `Abbreviation`, `Colour` |

`Vote` is `Aye`, `No` or `NoVoteRecorded`. `SubParty` marks Labour and Co-operative MPs as `Co-op`. `ProxyName` is filled in when a proxy cast the vote. The full definitions are in [`commons_votes_schema.sql`](commons_votes_schema.sql).

`MemberId` is Parliament's own identifier, so you can join the data to the [Members API](https://members-api.parliament.uk).

## Motion types

Parliament's API doesn't say what kind of vote a division was. The notebook works it out twice, from the division's title and from the text of the motion, and compares the answers.

`TypeSource` shows the basis for each type, so you can keep only the ones you trust:

| `TypeSource` | Meaning |
|---|---|
| `checked` | Looked up in Hansard. The basis for each is in `motion_type_corrections.csv` |
| `both` | Title and motion text agree, or the title is a more specific version of the text |
| `title` | Title only: there was no linked text, or its wording was inconclusive |
| `text` | Motion text only: the title doesn't say, as with most Opposition days |
| `conflict` | They disagree. The title's answer is used until someone checks it |
| `unclear` | Neither gives an answer |

`MotionType` is one of:

| `MotionType` | What the House was voting on |
|---|---|
| `Second reading`, `Third reading` | Whether a bill should pass that stage |
| `Reasoned amendment` | An amendment refusing a bill its second or third reading, with reasons |
| `Amendment` | Any other change to a bill or motion, including an amendment to a new clause |
| `New clause or schedule` | Adding a new clause or schedule to a bill |
| `Clause stand part` | Keeping an existing clause or schedule in a bill |
| `Response to Lords` | Agreeing or disagreeing with Lords amendments, insisting, or offering alternatives |
| `Original words stand part` | Keeping the original wording of a motion, usually the Opposition's, against a proposed amendment |
| `Main motion` | Any other motion voted on in its own right, such as an Opposition day motion |
| `Approval of legislation or report`, `Annulment of legislation` | Secondary legislation, codes and statutory reports |
| `Budget or financial resolution` | Budget, money, ways and means, and estimates resolutions |
| `Leave to bring in a bill` | Ten minute rule motions |
| `Programme or timetable` | How long a bill or other business gets |
| `Carry-over or revival` | Continuing a bill in a later session |
| `Closure`, `Sit in private`, `Adjournment` | Procedural motions |

When two could apply, the more specific one is used: a reasoned amendment is not also counted as an amendment. `Context` gives the setting (such as `Bill`, `Opposition day` or `Budget`). `Stage` gives the bill stage, and is empty if the title and motion don't state it.

- **Motion text isn't available for every division.** The source has full years from 2019 and only selected votes before that. It can also lag by a few days.
- **Some links are left out on purpose.** Where the source links a division to a motion that contradicts its title, such as a different clause number or a different kind of vote, no text is stored.
- **`MotionMatch` shows how sure the link is.** `confirmed` means the title's numbers or wording match the motion. `order` means it was matched only by its place in that day's votes.

To correct a type, add it to `motion_type_corrections.csv` and open a pull request. Section 4 of the notebook explains how.

## Before you analyse it

- **Party is recorded for each vote.** `Votes.PartyId` is the MP's party at the time, so defections and suspensions are preserved. MPs who became Deputy Speakers also change label.
- **Constituency and majority are also as they were at the time.** `Votes.ElectionId` points to the election the MP was sitting from, so seat changes, by-elections and the 2024 boundary changes are handled. It is empty for MPs whose by-election isn't yet in the Commons Library's results.
- **Constituency codes change with boundaries.** The same constituency name can have a different `ConstituencyCode` before and after the 2024 election.
- **Posts are as listed by Parliament's Members API.** `HasGovernmentPost` and `HasOppositionPost` in `VotesFull` show whether the MP held one on the day of the division. A post is not counted on the day it ended.
- **"Independent" is not a party.** Exclude it from measures of cohesion or rebellion. `Speaker` and `Deputy Speaker` also appear as parties.
- **No vote recorded does not mean abstained.** The MP may have been absent, paired or choosing not to vote. Sinn Féin MPs and the Speaker are included but have no Aye or No votes.
- **Tellers are not in `Votes`.** They count the votes instead of casting one, so add them from `Tellers` if you treat telling as taking a side.
- **Official totals can differ from the names listed.** `AyeCount` and `NoCount` are the official result. They often differ by one or two from the number of matching rows in `Votes`, and occasionally by more. The release figures show how many divisions are affected. Counting the names changes the outcome of only one: division 1814, on 13 May 2024, was 170 to 169 officially but 169 to 169 by name. Parliament [gives two usual reasons](https://www.parliament.uk/about/how/business/divisions/): tellers miscounting, or MPs' names not being recorded.
- **Division numbers repeat.** `Number` restarts each parliamentary session, so use `DivisionId` as the key.
- **Deferred divisions have no time or tellers.** Rows with `IsDeferred = 1` are timed at midnight.

### Quality checks

Section 5 of the notebook looks for missing or repeated division numbers, votes not linked to an election, seats that disagree between sources, and divisions where counting names would change the result.

## Example queries

These cover every Parliament in the database. To study one, add a condition on `Divisions.Parliament`.

**MPs who changed party label**

```sql
SELECT m.Name, p.Name AS Party, MIN(d.Date) AS FirstSeen, MAX(d.Date) AS LastSeen
FROM Votes v
JOIN Members m USING (MemberId)
JOIN Parties p USING (PartyId)
JOIN Divisions d USING (DivisionId)
WHERE v.MemberId IN (
    SELECT MemberId FROM Votes
    GROUP BY MemberId
    HAVING COUNT(DISTINCT PartyId) > 1
)
GROUP BY v.MemberId, v.PartyId
ORDER BY m.Name, FirstSeen;
```

An MP who lost and later regained the whip has overlapping date ranges.

**Votes against the majority of an MP's own party**

```sql
WITH counts AS (
    SELECT DivisionId, PartyId,
           SUM(Vote = 'Aye') AS Ayes,
           SUM(Vote = 'No') AS Noes
    FROM Votes
    GROUP BY DivisionId, PartyId
)
SELECT m.Name, COUNT(*) AS Rebellions
FROM Votes v
JOIN counts c USING (DivisionId, PartyId)
JOIN Parties p USING (PartyId)
JOIN Members m USING (MemberId)
WHERE p.Name <> 'Independent'
  AND ((v.Vote = 'Aye' AND c.Noes > c.Ayes)
    OR (v.Vote = 'No' AND c.Ayes > c.Noes))
GROUP BY v.MemberId
ORDER BY Rebellions DESC;
```

The data doesn't include whip instructions, so this also counts dissent in free votes. Divisions where a party split evenly are ignored.

**Second readings only, with the type agreed by both sources or checked**

```sql
SELECT Date, Title, Party, Vote, COUNT(*) AS n
FROM VotesFull
WHERE MotionType = 'Second reading'
  AND TypeSource IN ('both', 'checked')
GROUP BY DivisionId, Party, Vote
ORDER BY Date;
```

**Rebellion by majority, for MPs without a government post**

```sql
WITH counts AS (
    SELECT DivisionId, PartyId,
           SUM(Vote = 'Aye') AS Ayes,
           SUM(Vote = 'No') AS Noes
    FROM Votes
    GROUP BY DivisionId, PartyId
)
SELECT f.Name, f.Party, f.Constituency, f.Majority, COUNT(*) AS VotesCast,
       AVG((f.Vote = 'Aye' AND c.Noes > c.Ayes)
        OR (f.Vote = 'No' AND c.Ayes > c.Noes)) AS RebellionRate
FROM VotesFull f
JOIN Parties p ON p.Name = f.Party
JOIN counts c ON c.DivisionId = f.DivisionId AND c.PartyId = p.PartyId
WHERE f.Parliament = 59
  AND f.Vote IN ('Aye', 'No')
  AND f.Party <> 'Independent'
  AND f.HasGovernmentPost = 0
GROUP BY f.MemberId, f.Party, f.ElectedOn
ORDER BY f.Majority;
```

**Edge list for a co-voting network**

```sql
SELECT a.MemberId AS Source, b.MemberId AS Target,
       COUNT(*) AS SharedDivisions,
       AVG(a.Vote = b.Vote) AS Agreement
FROM Votes a
JOIN Votes b
  ON a.DivisionId = b.DivisionId
 AND a.MemberId < b.MemberId
JOIN Divisions d
  ON d.DivisionId = a.DivisionId
WHERE d.Parliament = 59
  AND a.Vote IN ('Aye', 'No')
  AND b.Vote IN ('Aye', 'No')
GROUP BY a.MemberId, b.MemberId
HAVING SharedDivisions >= 50;
```

`Agreement` is the share of divisions in which both MPs voted and voted the same way. Unlike a raw count, it isn't inflated by attendance. The query compares every pair of MPs, so allow a minute or two.

## Updating or extending the data

### Set up

With [conda](https://conda-forge.org/download/) (recommended):

```bash
git clone https://github.com/Littled2/commons-voting-dataset.git
cd commons-voting-dataset
conda env create -f environment.yml
conda activate commons-votes
jupyter notebook voting_data.ipynb
```

Next time, you only need the last two commands, run from the project folder. If `environment.yml` changes, update your environment with:

```bash
conda env update -f environment.yml --prune
```

Without conda, use Python 3.11 or later and replace the two `conda` lines with:

```bash
pip install requests pandas pyarrow notebook
```

### Run

Choose what to collect in the settings cell, then run every cell in order:

| Setting | Meaning | Default |
|---|---|---|
| `START_DATE` | First date to collect (`YYYY-MM-DD`) | `"2016-03-01"` |
| `END_DATE` | Last date to collect, or `None` for the latest division | `None` |
| `REFRESH_MEMBERS` | `True` refetches every MP's details, so that posts are up to date | `False` |
| `DB_PATH` | Database file to write to | `"commons_votes.db"` |

Divisions and MPs already in the database are skipped. You can therefore rerun the notebook to add new divisions, or resume after an interruption. It won't pick up corrections Parliament makes to a division you've already stored. For those, build a new database by changing `DB_PATH`.

When a new parliamentary session begins, add it to `SESSIONS` in the notebook.

`motion_types.py` holds the matching and classification rules. Run `python -m unittest` after changing them.

The last section exports each table as CSV, for R or Stata, and `VotesFull` as Parquet.

## Sources

| Source | Used for |
|---|---|
| [Commons Votes API](https://commonsvotes-api.parliament.uk) | Divisions, votes, party at the time, tellers |
| [House of Commons Library election results](https://electionresults.parliament.uk) | Constituencies, ONS codes, regions and majorities |
| [Members API](https://members-api.parliament.uk) | Gender, first elected date and posts |
| [mySociety Parliamentary Motions](https://github.com/mysociety/parl-motion-detector) | Motion text and links to debates |

## Related resources

[TheyWorkForYou Votes](https://votes.theyworkforyou.com/data) from mySociety publishes division and vote tables as Parquet files, along with party breakdowns and vote classifications. This project combines votes with constituency, majority and post data in a single SQLite file, with the code to rebuild it.

## Citing this dataset

> Blewitt, E. (2026). *Commons Voting Dataset* (Version 1.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25581400

If you use a later release, cite its version and DOI instead. Please also include the date of the last division in your copy, because the data may be updated.

## Licence and attribution

Contains Parliamentary information licensed under the [Open Parliament Licence v3.0](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/).

Motion titles, text and links in the `Motions` table are from [mySociety's Parliamentary Motions dataset](https://github.com/mysociety/parl-motion-detector), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Please credit both if you reuse them.

This is an independent project and is not endorsed by the UK Parliament or mySociety.

## Questions and corrections

Found an error or have a question? Please [open an issue](https://github.com/Littled2/commons-voting-dataset/issues).
