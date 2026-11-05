PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Parties (
    PartyId INTEGER PRIMARY KEY,
    Name TEXT NOT NULL UNIQUE,
    Colour TEXT,
    Abbreviation TEXT
);

CREATE TABLE IF NOT EXISTS Members (
    MemberId INTEGER PRIMARY KEY,
    Name TEXT NOT NULL,
    ListAs TEXT,
    MemberFrom TEXT
);

CREATE TABLE IF NOT EXISTS Divisions (
    DivisionId INTEGER PRIMARY KEY,
    Date TEXT NOT NULL,
    PublicationUpdated TEXT,
    Number INTEGER,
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

CREATE TABLE IF NOT EXISTS Votes (
    DivisionId INTEGER NOT NULL REFERENCES Divisions(DivisionId),
    MemberId INTEGER NOT NULL REFERENCES Members(MemberId),
    PartyId INTEGER REFERENCES Parties(PartyId),  -- party at time of vote
    SubParty TEXT,
    ProxyName TEXT,
    Vote TEXT NOT NULL CHECK(Vote IN ('Aye', 'No', 'NoVoteRecorded')),
    PRIMARY KEY (DivisionId, MemberId)
);

CREATE TABLE IF NOT EXISTS Tellers (
    DivisionId INTEGER NOT NULL REFERENCES Divisions(DivisionId),
    MemberId INTEGER NOT NULL REFERENCES Members(MemberId),
    TellerType TEXT NOT NULL CHECK(TellerType IN ('Aye', 'No')),
    PRIMARY KEY (DivisionId, MemberId)
);

CREATE INDEX IF NOT EXISTS idx_votes_member ON Votes(MemberId);
CREATE INDEX IF NOT EXISTS idx_tellers_member ON Tellers(MemberId);
CREATE INDEX IF NOT EXISTS idx_divisions_date ON Divisions(Date);