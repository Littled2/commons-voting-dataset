PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Parties (
    PartyId INTEGER PRIMARY KEY,
    Name TEXT NOT NULL UNIQUE,
    Colour TEXT,
    Abbreviation TEXT
);

CREATE TABLE IF NOT EXISTS Members (
    MemberId INTEGER PRIMARY KEY,   -- Parliament's own member ID
    Name TEXT NOT NULL,
    ListAs TEXT,
    MemberFrom TEXT,                -- constituency at LastSeen; use Elections for earlier dates
    LastSeen TEXT NOT NULL,         -- latest division the MP appears in
    Gender TEXT,                    -- as recorded by the Members API
    FirstElected TEXT,              -- first day as an MP, including earlier spells
    DetailsFetched TEXT             -- when Gender, FirstElected and Posts were last collected
);

-- Each time an MP was elected, from the Commons Library's election results.
CREATE TABLE IF NOT EXISTS Elections (
    ElectionId INTEGER PRIMARY KEY,
    MemberId INTEGER NOT NULL REFERENCES Members(MemberId),
    PollingDate TEXT NOT NULL,
    Type TEXT NOT NULL CHECK(Type IN ('General election', 'By-election')),
    Constituency TEXT NOT NULL,
    ConstituencyCode TEXT,          -- ONS code
    Region TEXT,                    -- English region, or the nation outside England
    Country TEXT,
    Majority INTEGER,
    ValidVotes INTEGER,
    Electorate INTEGER,
    VoteShare REAL,                 -- the MP's share of valid votes, 0 to 1
    UNIQUE (MemberId, PollingDate)
);

-- Government and opposition posts held by MPs, from the Members API.
CREATE TABLE IF NOT EXISTS Posts (
    PostId INTEGER PRIMARY KEY,
    MemberId INTEGER NOT NULL REFERENCES Members(MemberId),
    Type TEXT NOT NULL CHECK(Type IN ('Government', 'Opposition')),
    Name TEXT NOT NULL,
    Department TEXT,
    StartDate TEXT NOT NULL,
    EndDate TEXT                    -- NULL if still held
);

CREATE TABLE IF NOT EXISTS Divisions (
    DivisionId INTEGER PRIMARY KEY,
    Parliament INTEGER NOT NULL,    -- e.g. 59 for the Parliament elected in 2024
    Session TEXT NOT NULL,          -- e.g. '2024-26'
    Date TEXT NOT NULL,
    PublicationUpdated TEXT,
    Number INTEGER,                 -- restarts each session
    IsDeferred INTEGER CHECK(IsDeferred IN (0, 1)),
    EVELType TEXT,
    EVELCountry TEXT,
    Title TEXT,
    AyeCount INTEGER,
    NoCount INTEGER,
    DoubleMajorityAyeCount INTEGER,
    DoubleMajorityNoCount INTEGER,
    FriendlyDescription TEXT,
    FriendlyTitle TEXT,
    RemoteVotingStart TEXT,
    RemoteVotingEnd TEXT
);

-- What each division was about. Rebuilt every time section 4 of the notebook runs.
CREATE TABLE IF NOT EXISTS Motions (
    DivisionId INTEGER PRIMARY KEY REFERENCES Divisions(DivisionId),
    Context TEXT NOT NULL,          -- e.g. 'Bill', 'Opposition day', 'Secondary legislation'
    Stage TEXT,                     -- bills only; NULL if not stated
    MotionType TEXT NOT NULL,       -- e.g. 'Second reading', 'Amendment', 'Reasoned amendment'
    TypeFromTitle TEXT,             -- type according to the division's title
    TypeFromText TEXT,              -- type according to the motion text
    TypeSource TEXT NOT NULL CHECK(TypeSource IN ('both', 'title', 'text', 'conflict', 'unclear', 'checked')),
    MotionTitle TEXT,               -- this and the columns below are from mySociety (CC BY 4.0)
    MotionText TEXT,
    MotionMatch TEXT CHECK(MotionMatch IN ('confirmed', 'order')),
    HansardUrl TEXT
);

CREATE TABLE IF NOT EXISTS Votes (
    DivisionId INTEGER NOT NULL REFERENCES Divisions(DivisionId),
    MemberId INTEGER NOT NULL REFERENCES Members(MemberId),
    PartyId INTEGER REFERENCES Parties(PartyId),        -- party at time of vote
    ElectionId INTEGER REFERENCES Elections(ElectionId), -- election the MP was sitting from at time of vote
    SubParty TEXT,
    ProxyName TEXT,
    Vote TEXT NOT NULL CHECK(Vote IN ('Aye', 'No', 'NoVoteRecorded')),
    PRIMARY KEY (DivisionId, MemberId)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS Tellers (
    DivisionId INTEGER NOT NULL REFERENCES Divisions(DivisionId),
    MemberId INTEGER NOT NULL REFERENCES Members(MemberId),
    PartyId INTEGER REFERENCES Parties(PartyId),        -- party at time of division
    TellerType TEXT NOT NULL CHECK(TellerType IN ('Aye', 'No')),
    PRIMARY KEY (DivisionId, MemberId)
);

CREATE INDEX IF NOT EXISTS idx_votes_member ON Votes(MemberId);
CREATE INDEX IF NOT EXISTS idx_tellers_member ON Tellers(MemberId);
CREATE INDEX IF NOT EXISTS idx_divisions_date ON Divisions(Date);
CREATE INDEX IF NOT EXISTS idx_posts_member ON Posts(MemberId, Type);

-- One row per MP per division with everything joined, for use in R, Stata or pandas.
DROP VIEW IF EXISTS VotesFull;
CREATE VIEW VotesFull AS
SELECT
    d.DivisionId, d.Parliament, d.Session, d.Date, d.Number, d.Title, d.IsDeferred,
    t.Context, t.Stage, t.MotionType, t.TypeSource,
    m.MemberId, m.Name, m.Gender, m.FirstElected,
    p.Name AS Party, v.SubParty,
    v.Vote, v.ProxyName,
    -- 1 or 0, or NULL if the MP's details have not been collected.
    -- A post is not counted on the day it ended.
    CASE WHEN m.DetailsFetched IS NOT NULL THEN EXISTS (
        SELECT 1 FROM Posts x WHERE x.MemberId = v.MemberId AND x.Type = 'Government'
          AND x.StartDate <= substr(d.Date, 1, 10)
          AND (x.EndDate IS NULL OR x.EndDate > substr(d.Date, 1, 10))
    ) END AS HasGovernmentPost,
    CASE WHEN m.DetailsFetched IS NOT NULL THEN EXISTS (
        SELECT 1 FROM Posts x WHERE x.MemberId = v.MemberId AND x.Type = 'Opposition'
          AND x.StartDate <= substr(d.Date, 1, 10)
          AND (x.EndDate IS NULL OR x.EndDate > substr(d.Date, 1, 10))
    ) END AS HasOppositionPost,
    e.Constituency, e.ConstituencyCode, e.Region, e.Country,
    e.PollingDate AS ElectedOn, e.Type AS ElectedAt,
    e.Majority, e.ValidVotes, e.Electorate, e.VoteShare
FROM Votes v
JOIN Divisions d ON d.DivisionId = v.DivisionId
JOIN Members m ON m.MemberId = v.MemberId
LEFT JOIN Motions t ON t.DivisionId = v.DivisionId
LEFT JOIN Parties p ON p.PartyId = v.PartyId
LEFT JOIN Elections e ON e.ElectionId = v.ElectionId;

PRAGMA user_version = 3;
