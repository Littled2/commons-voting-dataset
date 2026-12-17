# UK House of Commons Voting Records

A collector for House of Commons division (voting) records over any date range, using the official UK Parliament Commons Votes API, stored in a relational SQLite database for social network analysis.

## At a glance

| | |
|---|---|
| Source | [Commons Votes API](https://commonsvotes-api.parliament.uk) |
| Coverage | Any date range the API holds, set by `START_DATE` and `END_DATE` |
| Format | SQLite (`hansard.db` by default) |
| Licence | Open Parliament Licence v3.0 (see [Licence and attribution](#licence-and-attribution)) |

The default settings collect the 2024 Parliament, from the date it first met (17 July 2024) to the most recent division. To see what a given database covers, run the last cell of the notebook or:

```sql
SELECT COUNT(*) AS divisions, MIN(Date) AS first, MAX(Date) AS last
FROM Divisions;
```

## Repository contents

| File | Purpose |
|---|---|
| `voting_data.ipynb` | Collects divisions from the API and loads them into the database |
| `hansard_schema.sql` | Database schema, applied automatically when the database is opened |
| `hansard.db` | The collected dataset (generated, not committed) |

## Schema

```
Parties ──┐
          │
Members ──┼──< Votes >── Divisions
          │                 │
          └──< Tellers >────┘
```

| Table | Primary key | Description |
|---|---|---|
| `Divisions` | `DivisionId` | One row per division: date, title, number, Aye/No counts, deferred and EVEL flags, and remote-voting window |
| `Members` | `MemberId` | One row per MP who voted or told, with name, sort name (`ListAs`) and constituency (`MemberFrom`) |
| `Parties` | `PartyId` | One row per party, with name, colour and abbreviation |
| `Votes` | `(DivisionId, MemberId)` | How each MP voted in each division: `Aye`, `No` or `NoVoteRecorded` |
| `Tellers` | `(DivisionId, MemberId)` | MPs who acted as tellers, and for which side (`Aye` or `No`) |

### Design notes

- **Party is stored per vote, not per member.** `Votes.PartyId` records the MP's party *at the time of the vote*, so changes of party (defections, losing the whip, becoming independent) are kept rather than overwritten. Use `Votes` to find an MP's party on any given date.
- **Tellers are kept separate from votes.** Tellers count the votes and don't vote themselves, so they appear in `Tellers` but usually not in `Votes`. Include them explicitly if your analysis treats telling as taking a side.
- **`NoVoteRecorded` is not an abstention.** The Commons has no formal abstention; an MP without a recorded vote may have been absent, paired, or chosen not to vote.
- **`MemberId` matches the Parliament Members API**, so the data can be joined to [members-api.parliament.uk](https://members-api.parliament.uk) for further detail about each MP.

## Running the collector

Requirements: Python 3.11+ and `requests`.

```bash
pip install requests
jupyter notebook voting_data.ipynb
```

Run the cells in order. The collector:

1. Opens (or creates) `hansard.db` and applies `hansard_schema.sql`.
2. Pages through `/divisions.json/search` between `START_DATE` and `END_DATE`, 25 divisions at a time.
3. Fetches the full record for each division from `/division/{id}.json`.
4. Stores each division with its votes, members, parties and tellers in a single transaction.
5. Prints how many new divisions were stored, and a summary of everything in the database.

Collection is **incremental**: divisions already in the database are skipped, so re-running the notebook only fetches new divisions. Because each division is written in its own transaction, an interrupted run leaves the database consistent and can be resumed.

### Choosing what to collect

Set these in the notebook's settings cell:

| Setting | Meaning | Default |
|---|---|---|
| `START_DATE` | First date to collect (inclusive, `YYYY-MM-DD`) | `"2024-07-17"` |
| `END_DATE` | Last date to collect (inclusive), or `None` for up to the most recent division | `None` |
| `DB_PATH` | Database file to write to | `"hansard.db"` |

For example, to collect a single Parliament, set `START_DATE` to the day it first met and `END_DATE` to the day it was dissolved. Runs over different ranges can share one database, since divisions already stored are skipped; use a separate `DB_PATH` per range if you want each dataset kept apart. Filter on `Divisions.Date` in your queries to analyse one period.

## Example queries

Votes cast by each party:

```sql
SELECT p.Name, v.Vote, COUNT(*) AS n
FROM Votes v
JOIN Parties p USING (PartyId)
GROUP BY p.Name, v.Vote
ORDER BY p.Name, n DESC;
```

Rebellions, where an MP voted against the majority of their own party in a division:

```sql
WITH party_line AS (
    SELECT DivisionId, PartyId, Vote,
           RANK() OVER (PARTITION BY DivisionId, PartyId ORDER BY COUNT(*) DESC) AS r
    FROM Votes
    WHERE Vote IN ('Aye', 'No')
    GROUP BY DivisionId, PartyId, Vote
)
SELECT m.Name, COUNT(*) AS rebellions
FROM Votes v
JOIN party_line pl
  ON pl.DivisionId = v.DivisionId AND pl.PartyId = v.PartyId AND pl.r = 1
JOIN Members m USING (MemberId)
WHERE v.Vote IN ('Aye', 'No') AND v.Vote <> pl.Vote
GROUP BY m.MemberId
ORDER BY rebellions DESC;
```

Edge list for a co-voting network, counting how often each pair of MPs voted the same way:

```sql
SELECT a.MemberId AS source, b.MemberId AS target, COUNT(*) AS weight
FROM Votes a
JOIN Votes b
  ON a.DivisionId = b.DivisionId
 AND a.MemberId < b.MemberId
 AND a.Vote = b.Vote
WHERE a.Vote IN ('Aye', 'No')
GROUP BY a.MemberId, b.MemberId;
```

## Licence and attribution

The data is derived from the UK Parliament Commons Votes API and is redistributed under the terms of the [Open Parliament Licence v3.0](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/).

> Contains Parliamentary information licensed under the Open Parliament Licence v3.0.

## Acknowledgements

Data provided by UK Parliament via the [Commons Votes API](https://commonsvotes-api.parliament.uk).
