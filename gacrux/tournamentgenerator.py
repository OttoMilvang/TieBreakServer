# -*- coding: utf-8 -*-
"""
Created on Wed Jul  2 16:51:48 2025

@author: otto
"""

"""
Copyright 2024, Otto Milvang
Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

Created on Mon Aug  7 16:48:53 2023
@author: Otto Milvang, sjakk@milvang.no
"""
import argparse
import json
import io
import sys
import os
import datetime
import codecs
from decimal import Decimal

if __name__[:7] == "gacrux." or __package__ is not None and __package__ == "gacrux":
    from gacrux.pairingberger import pairing_berger
    from gacrux.pairingdutch import pairing_dutch
    from gacrux.pairingfideteam import pairing_fideteam
    from gacrux import version
    from gacrux import helpers
    from gacrux.chessjson import chessjson
    from gacrux.commonmain import commonmain
    from gacrux.trf2json import trf2json
    from gacrux.ts2json import ts2json
    from gacrux.tiebreak import tiebreak
    from gacrux.crosstable import crosstable
    from gacrux.pairing import pairing
    from gacrux.drawresult import drawresult
    from gacrux.gacruxexeptions import GacruxNoLegalPairing
else:
    from pairingberger import pairing_berger
    from pairingdutch import pairing_dutch
    from pairingfideteam import pairing_fideteam
    import version
    import helpers
    from chessjson import chessjson
    from commonmain import commonmain
    from trf2json import trf2json
    from ts2json import ts2json
    from tiebreak import tiebreak
    from crosstable import crosstable
    from pairing import pairing
    from drawresult import drawresult
    from gacruxexeptions import GacruxNoLegalPairing
    
#from generator import generator

# ==============================

"""
Syntax:
    python pairingchecker.py [options]
        -i input-file        # config
        -o output-file       # default is stdout %d is replaced by tournament number
        -b ascii | utf8 | latin1 
        -t a | r | w | b          # alternate / random / white /black
        -u [list of illagal pairings]
        -n <no>              # Number of rounds 
        -m <method>          # dutch | berger
        -T team_size         # Team tournment with <team_size> players/team 
        -X exclude           # Exclude some pairs
        -d @ | T | J         # Print result in result format, text format or JSON formet (default)
        

"""


class tournamentgenerator(commonmain):

    def __init__(self):
        super().__init__()
        ver = version.version()
        self.origin = "tournamentgenerator ver. " + ver["version"]
        self.method = {
            "dutch": pairing_dutch,
            "berger": pairing_berger,
            "fideteam": pairing_fideteam,
        }
        self.statistics = drawresult(None)
        self.chj = chessjson()

 

    def read_command_line(self):
        self.helptxt.update({
            "-a": "Baku accelleration",
            "-R": "Rating, -R <highest strength> <strength step> [<sigma> [<team step> [<team sigma>]]]",
            "-S": "statistics, -S <rate zpb> <rate hpb> <rate forfeited>",
            "-T": "Team size, -T <teamsize> [<players per team>], default for team tournaments 4 4",
            "-t": "Colour of TPN 1 in round 1: w | b | r (random) | a (alternate, default)",
            "-m": "dutch | berger | fideteam[-typea | -typeb | -nocolor][-mp+gp | -gp+mp | -mp | -gp]",
            })
        
        self.parser.add_argument("-a", "--acceleration", required=False, action="store_true", default=False, help=self.helptxt["-a"])
        self.parser.add_argument("-g", "--generate", required=False, nargs="*", default=["0", "1000"],
                            help="Generate 'g' tournaments")
        self.parser.add_argument("-p", "--players", required=False, default="40",
                            help="Number of players (teams in a team tournament)")
        self.parser.add_argument("-T", "--teamsize", required=False, nargs="*", default=[], help=self.helptxt["-T"])
        self.parser.add_argument("-R", "--rating", required=False, nargs="*", default=[], help=self.helptxt["-R"])
        self.parser.add_argument("-S", "--statistics", required=False, nargs="*", default=["0.01", "0.05", "0.02"], help=self.helptxt["-S"])
        self.parser.add_argument("-m", "--method", required=False, nargs="*", default=["dutch"], help=self.helptxt["-m"])
        self.parser.add_argument("-K", "--maxmeets", required=False, default="0", help="The maximum number of meets")
        self.parser.add_argument("-t", "--top-color", required=False,
            default=' ',
            help=self.helptxt["-t"] )
        self.parser.add_argument(
            "-u",
            "--unpaired",
            required=False,
            nargs="*",
            default=[] )
        self.read_common_command_line(self.origin, True)

    def top_color(self, fileno):
        # -t w | b: always that colour; r: drawn at random; a or not given:
        # alternating, white in tournaments with an even number
        color = (self.params.get("top_color") or " ").strip().lower()[:1]
        if color in ["w", "b"]:
            return color.upper()
        if color == "r":
            return "W" if self.statistics.chance(0.5) else "B"
        return "W" if fileno % 2 == 0 else "B"

    def parse_generate(self, params):
        generate = [int(g) for g in params["generate"]]
        if len(generate) == 2:
            generate[1] += generate[0]
        if len(generate) == 3:
            generate[1] = generate[0] + generate[1] * generate[2]
        return generate
    
    def process_tournaments(self):
        params = self.params
        generate = self.parse_generate(params)
        self.statistics.set_params(0.01, 0.05, 0.02)
        self.statistics.set_sigma(50.0)
        self.statistics.set_team(1)
        # print(generate)
        for fileno in range(*generate):
            seed = fileno * 10000 + 4711
            self.statistics.set_seed(seed)
            try:
                event = self.gen_tournament(fileno)
            except GacruxNoLegalPairing as err:
                # Too many rounds for the field (or too many byes): a round cannot be paired
                print(f"Tournament {fileno} not written, round {self.chj.get_tournament(1)['currentRound']}: {err}")
                continue
            trf = trf2json()  
            txt = trf.output_file(event, 1, self.params["verbose"])
            file = params["output_file"].replace("%d", str(fileno).zfill(4))
            if len(directory := os.path.dirname(file)) > 0:
                os.makedirs(directory, exist_ok=True)    
            helpers.txt_output(file, txt)
                
    def gen_tournament(self, fileno):
        params = self.params
        self.chj = chessjson()  # a fresh event for each generated tournament
        today =  datetime.datetime.today().strftime('%Y-%m-%d')
        rounds = max(self.params["number_of_rounds"], self.params["current_round"])
        players = int(self.params["players"])
        methodlist = params["methodlist"] = [item for sublist in [ s.lower().split("-") for s in params.get("method", ["dutch"])] for item in sublist]
        is_team = len(methodlist) > 0 and methodlist[0] == "fideteam"
        # -T <teamsize> [<players per team>]: one number gives both
        tsize = [helpers.parse_int(t) for t in params["teamsize"]] or ([4, 4] if is_team else [1])
        teamsize = tsize[0]
        members = max(tsize[1], teamsize) if len(tsize) > 1 else teamsize
        tournament = self.chj.add_tournament(1, is_team, rounds)
        scoresystem = self.chj.get_parameter(tournament, "scoreSystem", default={})
        if "game_score" in params and params["game_score"] is not None:
            scoresystem["game"].update(params["game_score"])
        if "match_score" in params and params["match_score"] is not None:
            scoresystem["match"].update(params["match_score"])   
        rating = params["rating"]
        if players < 65:
            rtop = 2200
            rstep = 10
            sigma = 50.0
        elif players < 85:
            rtop = 2200 + 10 * (players-64)
            rstep = 10
            sigma = 50.0
        elif players < 700:
            rtop = 2400
            rstep = 600.0/players
            sigma = 100.0
        else:
            rtop = 2000
            rstep = 0
            sigma = 200.0

        is_rr = "berger" in methodlist
        rtop = rtop if len(rating) < 1 else helpers.parse_int(rating[0])
        rstep = rstep if len(rating) < 2 else helpers.parse_int(rating[1])
        sigma = sigma if len(rating) < 3 else float(helpers.parse_float(rating[2]))
        tstep = 50.0 if len(rating) < 4 else float(helpers.parse_float(rating[3]))
        tsigma = 50.0 if len(rating) < 5 else float(helpers.parse_float(rating[4]))

        stat = params["statistics"]
        zpb = 0.01 if len(stat) < 1 else float(stat[0])
        hpb = 0.05 if len(stat) < 2 else float(stat[1])
        if is_rr:
            zpb = 0.0
            hpb = 0.0   
        forfeited = 0.02 if len(stat) < 3 else float(stat[2])
        self.statistics.set_params(zpb, hpb, forfeited) 
        self.statistics.set_sigma(sigma) 
        # An individual tournament with -T n draws each result as a match of n games
        # (the old meaning of -T); a team tournament draws every game on its own.
        self.statistics.set_team(1 if is_team else teamsize)
        exp = " ".join(self.params["experimental"])
        self.chj.get_event()["regulations"] = {
            "federation": "FID",
            "startDate": today,
            "endDate": today,
            "arbiters": {
                "chiefArbiter": self.chj.create_profile(0, "ver 3.13", "Python", "u", "FID"),   # unrated, no FIDE id
            }
        }
        # Name and parameters of this tournament (records 012 and 022)
        self.chj.put_parameter(tournament, "fullName", "tournamentgenerator ver." + version.version()["version"] + " " + exp)
        self.chj.put_parameter(tournament, "site", f"rating={rtop}, step={rstep:4.1f}, sigma={sigma:4.1f}, zpb={zpb:4.2f}, hpb={hpb:4.2f}, forfeited={forfeited:4.2f}")
        # Upper case: the colour is drawn (record 152), not derived from round 1
        self.chj.put_parameter(tournament, "topColor", self.top_color(fileno))
        self.chj.put_parameter(tournament, "pairingSystem", methodlist)
        self.chj.add_ratinglist("FIDE", "FIDE standard rating")
        self.chj.put_parameter(tournament, "fideList", "FIDE")
        if params["acceleration"]:
            self.chj.put_parameter(tournament, "acceleration", params["acceleration"])
            tournament["accelerated"] = []

        if is_team:
            self.chj.put_parameter(tournament, "teamSize", teamsize)
            self.chj.put_parameter(tournament, "teamSequence", ("WB" * teamsize)[:teamsize])
            self.chj.put_parameter(tournament, "site", self.chj.get_parameter(tournament, "site")
                                   + f", teamsize={teamsize}, members={members}, tstep={tstep:4.1f}, tsigma={tsigma:4.1f}")
            self.gen_teams(tournament, players, teamsize, members, rtop, rstep, tstep, tsigma)
            self.run_team_tournament(tournament, rounds, teamsize)
            return self.chj.get_event()

        for player in range(1, players + 1):
            rating = int(rtop - rstep*player)
            # The playing strength is kept in the FIDE id field (there is no field for it)
            profile = self.chj.create_profile(rating, "", f"Player {player:4}", "u", "FID")
            fiderating = self.statistics.add_sigma(rating)
            self.chj.get_profile(profile)["rating"] = [{"list": "FIDE", "rating": fiderating}]
            tournament["competitors"].append({
                "cid": player,
                "profileId": profile,
                "present": True,
                "gamePoints": helpers.parse_float("0.0"),
                "orgrank": player,
                "rank": player,
                "realRating": rating,
                "rating": fiderating,
                "random" : self.statistics.get_random(),
                }
            )
 
        self.run_tournament(self.chj, tournament, rounds, is_rr)

        return self.chj.get_event()

   
    # ---------------- Team tournaments (method fideteam) ----------------

    def gen_teams(self, tournament, numteams, teamsize, members, rtop, rstep, tstep, tsigma):
        # Team t gets a top player of strength rtop - rstep*t. Each next player is
        # tstep + N(0, tsigma) weaker. A rating is strength + N(0, sigma). The players
        # of a team are ordered by rating, and the initial order of the teams is the sum
        # of the ratings of their <teamsize> best players.
        stat = self.statistics
        teams = []
        for t in range(1, numteams + 1):
            strength = float(rtop - rstep * t)
            players = []
            for k in range(members):
                if k > 0:
                    strength -= tstep + stat.gauss(tsigma)
                s = int(round(strength))
                players.append({"strength": s, "rating": stat.add_sigma(s)})
            players.sort(key=lambda p: -p["rating"])
            teams.append({"players": players, "random": stat.get_random()})
        teams.sort(key=lambda team: (-sum(p["rating"] for p in team["players"][:teamsize]), team["random"]))

        pid = 0
        for tcid, team in enumerate(teams, start=1):
            cplayers = []
            profiles = []
            for order, player in enumerate(team["players"], start=1):
                pid += 1
                # The playing strength is kept in the FIDE id field (there is no field for it)
                profile = self.chj.create_profile(player["strength"], "", f"Player {pid:4}", "u", "FID")
                self.chj.get_profile(profile)["rating"] = [{"list": "FIDE", "rating": player["rating"]}]
                profiles.append(profile)
                cplayers.append({
                    "cid": pid,
                    "profileId": profile,
                    "present": True,
                    "gamePoints": helpers.parse_float("0.0"),
                    "rank": pid,
                    "order": order,
                    "realRating": player["strength"],
                    "rating": player["rating"],
                })
            best = [p["rating"] for p in team["players"][:teamsize]]
            teamid = self.chj.append_team({
                "id": 0,
                "teamName": f"Team {tcid}",
                "nickName": f"T{tcid:03}"[:5],
                "strength": int(round(sum(best) / len(best))),
                "players": profiles,
            }, 0)
            for player in cplayers:
                player["teamId"] = teamid
            tournament["competitors"].append({
                "cid": tcid,
                "teamId": teamid,
                "present": True,
                "rank": tcid,
                "random": team["random"],
                "cplayers": cplayers,
            })

    def run_team_tournament(self, tournament, rounds, teamsize):
        for rnd in range(1, rounds + 1):
            if rnd == 4:
                self.statistics.set_hpb(0.0)
            self.do_team_round(tournament, rnd, teamsize)

    def do_team_round(self, tournament, rnd, teamsize):
        stat = self.statistics
        params = self.params
        self.chj.put_parameter(tournament, "currentRound", rnd)
        maxmeets = int(params["maxmeets"])
        if maxmeets > 0:
            self.chj.put_parameter(tournament, "maxMeets", maxmeets)
        teams = {team["cid"]: team for team in tournament["competitors"]}

        # Before the pairing: a team may request a half-point-bye (hpb), and each player
        # may be unable to play (zpb), so the next player of the team moves up.
        for team in tournament["competitors"]:
            team["present"] = not stat.chance(stat.hpb)
            for player in team["cplayers"]:
                player["absent"] = stat.chance(stat.zpb)
            if not team["present"]:
                self.team_bye(tournament, team, rnd, "D", False)

        self.docheck = False
        self.doanalysis = False
        self.dopairing = True
        cpairing = self.method["fideteam"](tournament, rnd, params)
        result = self.compute_pairing(cpairing, params)
        for level in result["checker"]:
            for pair in level["pairs"]:
                if pair["b"] > 0:
                    self.play_match(tournament, teams[pair["w"]], teams[pair["b"]], rnd, teamsize)
                else:
                    self.team_bye(tournament, teams[pair["w"]], rnd, "P", True, teamsize)

    def team_bye(self, tournament, team, rnd, result, played, teamsize=0):
        # A bye for the whole team (P = pairing-allocated-bye, D = half-point-bye).
        # With a pairing-allocated-bye the players who would have taken the boards get
        # a "U" (record 001); the reader builds the team's bye from them.
        self.chj.append_result(tournament["matchList"], {
            "id": 0, "round": rnd, "games": [],
            "white": {"cid": team["cid"], "result": result}, "black": None,
            "played": played,
        })
        boards = [p for p in team["cplayers"] if not p.get("absent", False)][:teamsize] if result == "P" else []
        game = self.chj.get_parameter(tournament, "scoreSystem")["game"]
        for player in team["cplayers"]:
            self.player_out(tournament, player, rnd, "P" if player in boards else "Z")
            if player in boards:
                # a "U" in record 001 is worth the game score of P (an alias such as "W" is resolved)
                points = game["P"]
                player["gamePoints"] += game[points] if isinstance(points, str) else points

    def player_out(self, tournament, player, rnd, result="Z"):
        self.chj.append_result(tournament["gameList"], {
            "id": 0, "round": rnd,
            "white": {"cid": player["cid"], "result": result}, "black": None,
            "played": result == "P", "rated": False, "board": 0,
        })

    def play_match(self, tournament, wteam, bteam, rnd, teamsize):
        stat = self.statistics
        game = self.chj.get_parameter(tournament, "scoreSystem")["game"]
        seq = self.chj.get_parameter(tournament, "teamSequence", default="WB")
        lineup = {}
        shows = {}
        for team in (wteam, bteam):
            # The players present take the boards in rating order; boards without a
            # player are left empty at the bottom. A player in the line-up may still
            # not show up (forfeited).
            present = [p for p in team["cplayers"] if not p["absent"]][:teamsize]
            lineup[team["cid"]] = present + [None] * (teamsize - len(present))
            shows[team["cid"]] = [p is not None and not stat.chance(stat.forfeited) for p in lineup[team["cid"]]]
            for player in team["cplayers"]:
                if player not in present:
                    self.player_out(tournament, player, rnd)
        # A team with 50 % or fewer of its players at the board loses the match by forfeit
        forfeit = {team["cid"]: sum(shows[team["cid"]]) <= teamsize / 2 for team in (wteam, bteam)}
        isforfeit = forfeit[wteam["cid"]] or forfeit[bteam["cid"]]

        gameids = []
        gp = {wteam["cid"]: Decimal("0.0"), bteam["cid"]: Decimal("0.0")}
        for board in range(teamsize):
            # seq gives the colour of the first team's player on each board
            if seq[board % len(seq)] == "W":
                (white, black) = (wteam["cid"], bteam["cid"])
            else:
                (white, black) = (bteam["cid"], wteam["cid"])
            wp, bp = lineup[white][board], lineup[black][board]
            if isforfeit:
                # every board of a forfeited match goes by the result of the match
                wres = "Z" if forfeit[white] else "W"
                bres = "Z" if forfeit[black] else "W"
                played = False
            else:
                wshow, bshow = shows[white][board], shows[black][board]
                if wshow and bshow:
                    res = stat.game(wp["realRating"], bp["realRating"])
                    (wres, bres) = {"W": ("W", "L"), "D": ("D", "D"), "B": ("L", "W")}[res]
                    played = True
                else:
                    wres = "W" if wshow else "Z"
                    bres = "W" if bshow else "Z"
                    played = False
            if wp is None and bp is None:
                continue
            if wp is None:
                # The board is empty: the player is alone in his "game"
                (wp, wres, bp, bres) = (bp, bres, None, None)
                (white, black) = (black, white)
            gid = self.chj.append_result(tournament["gameList"], {
                "id": 0, "round": rnd,
                "white": {"cid": wp["cid"], "result": wres},
                "black": {"cid": bp["cid"], "result": bres} if bp is not None else None,
                "played": played, "rated": played, "board": board + 1,
            })
            gameids.append(gid)
            for (player, res, team) in ((wp, wres, white), (bp, bres, black)):
                if player is not None:
                    player["gamePoints"] += game[res]
                    gp[team] += game[res]

        wgp, bgp = gp[wteam["cid"]], gp[bteam["cid"]]
        if isforfeit:
            wres = "Z" if forfeit[wteam["cid"]] else "W"
            bres = "Z" if forfeit[bteam["cid"]] else "W"
        else:
            (wres, bres) = ("W", "L") if wgp > bgp else (("L", "W") if wgp < bgp else ("D", "D"))
        self.chj.append_result(tournament["matchList"], {
            "id": 0, "round": rnd, "games": gameids,
            "white": {"cid": wteam["cid"], "result": wres},
            "black": {"cid": bteam["cid"], "result": bres},
            "played": not isforfeit,
        })

    def run_tournament(self, chj, tournament, rounds, is_rr):
        if is_rr:
            tournament["competitors"] = self.statistics.do_shuffle(tournament["competitors"])
        else:
            tournament["competitors"] = sorted(tournament["competitors"],  key=lambda comp: (-comp["rating"], comp["random"]))

        for i, competitor in enumerate(tournament["competitors"]):
            competitor["cid"] = i + 1
        for rnd in range(1, rounds + 1):
            if rnd == 4:
                self.statistics.set_hpb(0.0)
            self.do_pairing(chj, tournament, rnd)



    def do_pairing(self, chj, tournament, rnd):
        tr = {"Z": "Z", "H": "D", "+": "W", "-": "Z" }
        rounds = int(self.params["number_of_rounds"])
        scoresystem = self.chj.get_parameter(tournament, "scoreSystem", default={})
        maxmeets = int(self.params["maxmeets"])
        params = self.params
        methodlist = params["methodlist"] = [item for sublist in [ s.split("-") for s in params.get("method", [""])] for item in sublist]
        method = methodlist[0].lower() if len(methodlist) > 0 else "dutch"
        if method not in self.method:
            print(410, "Method '" + method + "' not implemented")
            raise
        self.params['is_rr'] = method
        self.docheck = False
        self.doanalysis = False
        self.dopairing = True  
        self.chj.put_parameter(tournament, "currentRound", rnd)
        if maxmeets > 0:
            self.chj.put_parameter(tournament, "maxMeets", maxmeets)
        pcompetitors = {c["cid"] : c for c in tournament["competitors"] }
        numcompetitors = 0
        for competitor in tournament["competitors"]:
            has_bye = self.statistics.has_bye()
            competitor["present"] = len(has_bye) == 0
            if competitor["present"]: numcompetitors += 1 
            if len(has_bye):
                game = {
                    "id": 0,
                    "round": rnd,
                    "white": {"cid": competitor["cid"], "result": tr[has_bye]},
                    "black": None,
                    "played": False,
                    "rated": False,
                    }
                self.chj.append_result(tournament["gameList"], game)
                if has_bye == "H":
                    competitor["gamePoints"] += scoresystem["game"]["D"]
        if self.chj.get_parameter(tournament, "acceleration") is not None and rnd == 1:
            present = [competitor["cid"] for competitor in tournament["competitors"] if competitor["present"]]
            q = ((len(present)+3) // 4) * 2 # From handbook
            rounds = max(self.params["number_of_rounds"], self.params["current_round"])
            accrounds = [0, (rounds+3)//4, (rounds+1)//2 ]
            mscrounds = [Decimal("0.0"), Decimal("2.0"), Decimal("1.0") ]
            gscrounds = [Decimal("0.0"), Decimal("1.0"), Decimal("0.5") ]
            for acc in [1,2]: 
                value = {
                "matchPoints": mscrounds[acc],
                "gamePoints": gscrounds[acc],
                "rounds": {"first": accrounds[acc-1] + 1, "last": accrounds[acc]},
                "competitors": {"first": 1, "last": present[q-1]},
                }
                tournament["accelerated"].append(value)
        
        cpairing  = self.method[method](tournament, rnd, self.params)
        result = self.compute_pairing(cpairing, self.params) 
        for level in result['checker']:
            for pair in level['pairs']:
                w = pcompetitors[pair["w"]]
                if pair["b"] > 0:
                    b = pcompetitors[pair["b"]]
                    res = self.statistics.result(w["realRating"], b["realRating"])
                    played = res == "W" or res == "D" or res == "B"
                    wResult ={"W": "W", "D":"D", "B": "L", "+": "W", "-": "Z"}[res]
                    bResult ={"W": "L", "D":"D", "B": "W", "+": "Z", "-": "W"}[res]
                    b["gamePoints"] += scoresystem["game"][bResult]
                else:
                    wResult = scoresystem["game"]["P"]
                    bResult = None
                    played = True
                w["gamePoints"] += scoresystem["game"][wResult]
                game = {
                    "id": 0,
                    "round": rnd,
                    "white": {"cid": pair["w"], "result": wResult},
                    "black": {"cid": pair["b"], "result": bResult},
                    "played": played,
                    "rated": played,
                    }
                self.chj.append_result(tournament["gameList"], game)
 
    def fakerank(self, tm, trans, pairing):
        for competitor in tm["competitors"]:
            competitor["cid"] = trans[competitor["cid"]]
        for game in tm["gameList"]:
            game["white"]["cid"] = trans[game["white"]["cid"]]
            game["black"]["cid"] = trans[game["black"]["cid"]]
        tm["competitors"] = sorted(tm["competitors"], key=lambda c: c["cid"])
        for cpairing in pairing:
            for pair in cpairing["pairs"]:
                pair["w"] = trans[pair["w"]]
                pair["b"] = trans[pair["b"]] if pair["b"] > 0 else 0
                pair["ca"] = trans[pair["ca"]]
                pair["cb"] = trans[pair["cb"]] if pair["cb"] > 0 else 0 

    def compute_pairing(self, pairingengine, params):
        #print('PARAMS', params)
        self.pairingengine = pairingengine
        tm = pairingengine.tournament
        analysis = pairing = [] 
        if "fakerank" in params["experimental"]:
            fwd = [0]*(len(tm["competitors"])+1)
            inv = [0]*(len(tm["competitors"])+1)
            for i, c in enumerate(tm["competitors"]):
                fwd[c["cid"]] = c["rank"]
                inv[c["rank"]] = c["cid"]
            self.fakerank(tm, fwd, pairing)
        acompetitors = pcompetitors = {} 
        if self.doanalysis or (self.docheck and not self.doanalysis and not self.dopairing):
            analysis = pairingengine.compute_pairing(True)
            acompetitors = sorted([{key: value for (key, value) in c.items() if key != 'opp'} for c in pairingengine.crosstable.crosstable], key=lambda c: (c['cid']))  
                     
        if self.dopairing or (self.docheck and not self.doanalysis and not self.dopairing):
            pairing = pairingengine.compute_pairing(False)
            pcompetitors = sorted(pairingengine.crosstable.competitors, key=lambda c: (c['cid']))                         
        if "fakerank" in params["experimental"]:
            self.fakerank(tm, inv, pairing)
        result = {
            'round' : pairingengine.rnd,
            'check': self.docheck,
            'analysis' : analysis,
            'checker': pairing, 
            'competitors' : pcompetitors if len(pcompetitors) >= len(acompetitors) else acompetitors,
            'level2score' : pairingengine.crosstable.level2score,
        }
        #chessfile.chessjson["status"]["code"] = 1
        return result


# run program
if __name__ == "__main__":
    sys.set_int_max_str_digits(15000)
    tge = tournamentgenerator()
    code = tge.read_command_line()
    tge.process_tournaments()
    sys.exit(code)
