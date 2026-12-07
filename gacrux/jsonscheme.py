# -*- coding: utf-8 -*-
"""
Created on Thu Jun 27 07:51:15 2024
@author: Otto Milvang, sjakk@milvang.no

The structure of a chess JSON file as gacrux reads and writes it.

Each entry is a type. An object type lists its properties as name: type, where
type is a basic type (string, int, bool, object, points), the name of another
entry, "object:<entry>" or "array:<entry>". "object" alone is an object with
free content.

Where a parameter is stored is decided by chessjson.get_parameter_dict():
- event level (event / event.regulations): fullName, tournamentHandler, site,
  federation, startDate, endDate, arbiters
- tournament level: fullName, currentRound
- tournament.format: tournamentType, teamTournament, numRounds, teamSize,
  rankOrder, topColor, teamSequence, pairingSystem, acceleration, maxMeets,
  ratingUsed
- tournament.schedule[n] (n = 0 the whole tournament, n > 0 round n): roundNo,
  numRounds, site, fideList, scoreSystem, timeControl, startDate, endDate,
  arbiters
"""

json_scheme = {
    "profileId": {"type": "int"},
    "teamId": {"type": "int"},
    "gameId": {"type": "int"},
    "points": {"type": "Decimal"},
    "date": {"type": "string", "format": "YYYY-MM-DD"},
    # The file. "event" holds the event, a tiebreakchecker result has
    # "tiebreakResult" in its place.
    "chessFile": {
        "type": "object",
        "properties": {
            "filetype": "string",
            "version": "string",
            "origin": "string",
            "published": "string",
            "revision": "string",
            "description": "string",
            "status": "object:status",
            "options": "object",                    # the program parameters used
            "event": "object:event",
            "tiebreakResult": "object:tiebreakResult",
        },
        "required": ["filetype", "version", "origin", "published"],
    },
    "status": {
        "type": "object",
        "properties": {
            "code": "int",
            "info": "array:string",
            "error": "array:string",
            "warning": "array:string",
        },
        "required": ["code"],
    },
    "event": {
        "type": "object",
        "properties": {
            "name": "string",
            "fullName": "string",
            "tournamentHandler": "string",
            "regulations": "object:regulations",
            "ratingLists": "array:ratingList",
            "scoreLists": "array:scoreList",
            "profiles": "array:profile",
            "teams": "array:team",
            "organization": "array:organization",
            "tournaments": "array:tournament",
        },
        "required": ["name", "tournaments"],
    },
    "regulations": {
        "type": "object",
        "properties": {
            "site": "string",
            "federation": "string",
            "startDate": "date",
            "endDate": "date",
            "organizers": "object:organizer",
            "arbiters": "object:arbiter",
            "website": "string",
            "logo": "string",
            "other": "object",
        },
    },
    "organizer": {
        "type": "object",
        "properties": {
            "chiefOrganizer": "profileId",
            "chiefSecretariat": "profileId",
            "organizers": "array:profileId",
            "secretaries": "array:profileId",
        },
    },
    "arbiter": {
        "type": "object",
        "properties": {
            "chiefArbiter": "profileId",
            "deputyChiefArbiters": "array:profileId",
            "ratingOfficer": "profileId",
            "arbiters": "array:profileId",
        },
    },
    "ratingList": {
        "type": "object",
        "properties": {"listName": "string", "description": "string"},
        "required": ["listName"],
    },
    "scoreList": {
        "type": "object",
        "properties": {"listName": "string", "scoreSystem": "scoreSystem"},
        "required": ["listName", "scoreSystem"],
    },
    "profile": {
        "type": "object",
        "properties": {
            "id": "profileId",
            "lastName": "string",
            "firstName": "string",
            "sex": "string",
            "yearBirth": "int",
            "birth": "date",
            "federation": "string",                 # fixed, from TRF record 001
            "fideId": "int",
            "fideName": "string",
            "rating": "array:rating",
            "fideTitle": "string",
            "fideWTitle": "string",
            "fideOTitle": "string",
            "localId": "int",                       # national id, TRF NRS
            "category": "array:string",
            "ageCategory": "string",
            "clubId": "int",
            "clubName": "string",                   # TRF NRS origin
            "arbiter": "string",
            "membership": "int, string, bool",
            "email": "string",
            "phone": "string",
            "publish": "object",
            "other": "object",
        },
        "required": ["id", "lastName", "firstName", "sex", "federation"],
    },
    # One rating of a profile, in the list named by ratingLists[].listName
    "rating": {
        "type": "object",
        "properties": {
            "list": "string",
            "rating": "int",
            "kFactor": "int",
            "category": "string",
        },
        "required": ["list"],
    },
    "team": {
        "type": "object",
        "properties": {
            "id": "teamId",
            "teamName": "string",
            "nickName": "string",
            "strength": "int",
            "federation": "string",
            "captain": "profileId",
            "coach": "profileId",
            "players": "array:profileId",
        },
        "required": ["id", "teamName", "players"],
    },
    "organization": {
        "type": "object",
        "properties": {
            "id": "int",
            "orgName": "string",
            "orgType": "string",
            "shortName": "string",
            "parentId": "int",
            "parentName": "string",
            "active": "bool",
            "count": "int",
        },
        "required": ["id", "orgName"],
    },
    "tournament": {
        "type": "object",
        "properties": {
            "tournamentNo": "int",
            "name": "string",
            "fullName": "string",
            "currentRound": "int",
            "format": "object:format",
            "schedule": "array:schedule",           # [0] the tournament, [n] round n
            "accelerated": "array:accelerated",
            "prohibited": "array:prohibited",
            "competitors": "array:competitor",
            "gameList": "array:result",
            "matchList": "array:result",
            "other": "object",
        },
        "required": ["tournamentNo", "format", "schedule", "competitors", "gameList"],
    },
    "format": {
        "type": "object",
        "properties": {
            "tournamentType": "string",
            "teamTournament": "bool",
            "teamSize": "int",
            "teamSequence": "string",
            "numRounds": "int",
            "rankOrder": "array:string",            # tie-break names, e.g. "PTS", "BH/C1"
            "pairingSystem": "array:string",
            "acceleration": "string",
            "topColor": "string",
            "maxMeets": "int",
            "ratingUsed": "object:ratingUsed",
            "other": "object",
        },
    },
    # Which rating a competitor has, for pairing and for tie-breaks (TRF record 172)
    "ratingUsed": {
        "type": "object",
        "properties": {
            "pairing": "object:ratingRule",
            "tiebreak": "object:ratingRule",
        },
    },
    "ratingRule": {
        "type": "object",
        "properties": {
            "ratingList": "array:string",           # listName, in order of preference
            "select": "string",                     # first, rated, max, min or none
        },
        "required": ["ratingList", "select"],
    },
    "schedule": {
        "type": "object",
        "properties": {
            "roundNo": "int",                       # 0 = the whole tournament
            "numRounds": "int",
            "startDate": "date",
            "endDate": "date",
            "startTime": "string",                  # YYYY-MM-DDThh:mm:ss
            "site": "string",
            "rated": "bool",
            "fideList": "string",
            "scoreSystem": "object:scoreSystem",
            "timeControl": "object:timeControl",
            "arbiters": "object:arbiter",
        },
        "required": ["roundNo"],
    },
    # Points per result code. A value is points, a result code (scored as that
    # code), or "<code>*" (game points of <code> on every board).
    "scoreSystem": {
        "type": "object",
        "properties": {
            "game": "object",                       # W D L F H Z P A U
            "match": "object",                      # W D L F H Z P A U FG HG ZG PG
            "primary": "string",
            "secondary": "string",
        },
    },
    "timeControl": {
        "type": "object",
        "properties": {
            "description": "string",
            "encoded": "string",
            "defaultTime": "int",
            "periods": "array:timePeriod",
        },
    },
    "timePeriod": {
        "type": "object",
        "properties": {"period": "int", "mode": "string", "baseTime": "int", "increment": "int", "moves": "int"},
    },
    "range": {
        "type": "object",
        "properties": {"first": "int", "last": "int", "list": "array:int"},
    },
    # Acceleration: extra points for a range of competitors in a range of rounds
    "accelerated": {
        "type": "object",
        "properties": {
            "matchPoints": "points",
            "gamePoints": "points",
            "rounds": "object:range",
            "competitors": "object:range",
        },
    },
    # Competitors who will not meet (TRF record 260 / XXZ)
    "prohibited": {
        "type": "object",
        "properties": {
            "rounds": "object:range",
            "competitors": "object:range",
        },
    },
    "competitor": {
        "type": "object",
        "properties": {
            "cid": "int",
            "profileId": "profileId",
            "teamId": "teamId",
            "teamName": "string",
            "cplayers": "array:competitor",         # the players of a team competitor
            "order": "int",                         # board order in the team
            "present": "bool",
            "enrolled": "string",
            "gamePoints": "points",
            "matchPoints": "points",
            "tiebreakScore": "array:points",
            "rank": "int",
            "rating": "int",
            "random": "int",
        },
        "required": ["cid"],
    },
    "result": {
        "type": "object",
        "properties": {
            "id": "gameId",
            "isTeam": "bool",
            "round": "int",
            "board": "int",
            "white": "object:gm_result",
            "black": "object:gm_result",            # null for a bye
            "played": "bool",
            "rated": "bool",
            "games": "array:gameId",                # matchList: the games of the match
            "date": "string",
            "eco": "string",
            "pgn": "string",
            "comment": "string",
        },
        "required": ["id", "round", "white"],
    },
    "gm_result": {
        "type": "object",
        "properties": {
            "cid": "int",                           # 0 = no opponent
            "result": "string",                     # W D L F H Z P A U
            "score": "points",
        },
        "required": ["cid"],
    },
    "tiebreakResult": {
        "type": "object",
        "properties": {
            "round": "int",
            "rules": "string",
            "check": "bool",
            "tiebreaks": "array:tiebreak",
            "competitors": "array:tiebreakCompetitor",
        },
    },
    "tiebreak": {
        "type": "object",
        "properties": {
            "order": "int",
            "name": "string",
            "desc": "string",
            "pointtype": "string",
            "precision": "int",
            "modifiers": "object",
            "ede": "object",
        },
    },
    "tiebreakCompetitor": {
        "type": "object",
        "properties": {
            "cid": "int",
            "rank": "int",
            "tiebreakScore": "array:points",
            "tiebreakDetails": "array:object",
        },
    },
}
