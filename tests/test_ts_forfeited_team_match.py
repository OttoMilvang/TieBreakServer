# -*- coding: utf-8 -*-
"""A team match forfeited in Tournament Service: one team does not turn up.

Tournament Service has no record for a forfeited match. The team that does not turn up
has no games in the round, and the players of the other team have forfeit wins without
an opponent (Opnt=0, Res="+"), as white or as black. The reader writes it as a
forfeited match, the structure record 330 gives in TRF:

    {"type": "WZ" | "ZW" | "ZZ", "round": rnd, "white": team, "black": team}

Before, the reader stopped with "Error in teams, round 1, 4-1 has only 0 games, but
teamSize is 2. Add 300 Out-of-order records to solve this", and two forfeit wins as
black in the same round were merged into one game.
"""
from gacrux import trf2json
from gacrux import ts2json
from test_trf_legacy_team_scores import player_line, team_line_013


def player(startno, team, table, games):
    xml = (f'<Player StartNo="{startno}" Available="Y" Teamname="{team}" Gn="P{startno}" '
           f'Ln="Player" Table="{table}" FideRating="0" LocalRating="0"><Results>')
    for rnd, clr, opnt, res, board in games:
        xml += f'<Game Rd="{rnd}" Clr="{clr}" Opnt="{opnt}" Res="{res}"'
        xml += f' Table="{board}" />' if board else " />"
    return xml + "</Results></Player>"


def team(startno, name, games):
    xml = f'<Team StartNo="{startno}" Available="Y" Teamname="{name}" Pts="0.0" Rank="0"><Results>'
    for rnd, clr, opnt, res, table in games:
        xml += f'<Game Rd="{rnd}" Clr="{clr}" Opnt="{opnt}" Res="{res}" Table="{table}" />'
    return xml + "</Results></Team>"


def event():
    """Four teams of two boards, one round.

    Team 1 - team 2 is played. Team 3 - team 4 is not: team 4 sends nobody, and the two
    players of team 3 have forfeit wins, one as white and one as black.
    """
    players = [
        player(1, "One", 1, [(1, "W", 3, "1", 1)]),
        player(2, "One", 2, [(1, "B", 4, "=", 2)]),
        player(3, "Two", 1, [(1, "B", 1, "0", 1)]),
        player(4, "Two", 2, [(1, "W", 2, "=", 2)]),
        player(5, "Three", 1, [(1, "W", 0, "+", 1)]),
        player(6, "Three", 2, [(1, "B", 0, "+", 2)]),
        player(7, "Four", 1, [(1, " ", 0, "?", 0)]),
        player(8, "Four", 2, [(1, " ", 0, "?", 0)]),
    ]
    teams = [
        team(1, "One", [(1, "W", 2, "?", 1)]),
        team(2, "Two", [(1, "B", 1, "?", 1)]),
        team(3, "Three", [(1, "B", 4, "?", 2)]),
        team(4, "Four", [(1, "W", 3, "?", 2)]),
    ]
    return ('<?xml version="1.0" encoding="utf-8"?>'
            '<Tournament TeamEvent="Y" Event="Forfeited match"><Groups Num="1">'
            '<Group Event="A" NumRounds="3" ActiveRound="1" NumBoards="2" Pairing="Dutch" '
            'PointsForWin="2" PointsForLoss="0" ActiveElo="FIDE">'
            '<Rounds><Rd StartDate="2026.05.13 00:00 " /></Rounds>'
            '<Players>' + "".join(players) + '</Players>'
            '<Teams>' + "".join(teams) + '</Teams>'
            '</Group></Groups></Tournament>')


def read():
    reader = ts2json.ts2json()
    reader.parse_file(event(), 0)
    return reader


def test_the_file_is_read():
    reader = read()
    assert reader.get_status() == 0, reader.chessjson["status"]


def test_the_forfeited_match_is_written_as_record_330_writes_it():
    tournament = read().get_tournament(1)
    match = [m for m in tournament["matchList"] if {m["white"]["cid"], (m.get("black") or {}).get("cid")} == {3, 4}][0]
    assert match["played"] is False
    assert match["white"] == {"cid": 4, "result": "Z"}
    assert match["black"] == {"cid": 3, "result": "W"}


def test_both_forfeit_wins_are_on_their_board():
    tournament = read().get_tournament(1)
    match = [m for m in tournament["matchList"] if {m["white"]["cid"], (m.get("black") or {}).get("cid")} == {3, 4}][0]
    games = {game["id"]: game for game in tournament["gameList"]}
    boards = [(games[gid]["board"], games[gid]["white"]["cid"], games[gid]["black"]["cid"]) for gid in match["games"]]
    assert boards == [(1, 5, 0), (2, 0, 6)]


def test_trf_330_where_the_absent_team_has_no_games():
    """The same match in TRF: record 330, and team 2's players have no entry in round 1."""
    lines = ["012 Forfeited match", "042 2026-03-01", "XXR 1", "352 WB",
             team_line_013(1, "Team One", [1, 2], None, None),
             team_line_013(2, "Team Two", [3, 4], None, None),
             player_line(1, "One, Player", 2400, "1.0", [(0, "-", "+")]),
             player_line(2, "Two, Player", 2300, "1.0", [(0, "-", "+")]),
             player_line(3, "Three, Player", 2200, "0.0", []),
             player_line(4, "Four, Player", 2100, "0.0", []),
             "330 +-   1   1   2"]
    reader = trf2json.trf2json()
    reader.parse_file("\n".join(lines), 0)
    assert reader.get_status() == 0, reader.chessjson["status"]
    match = reader.get_tournament(1)["matchList"][0]
    assert match["white"] == {"cid": 1, "result": "W"}
    assert match["black"] == {"cid": 2, "result": "Z"}
    assert match["played"] is False
    assert len(match["games"]) == 2
