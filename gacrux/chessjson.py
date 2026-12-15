# -*- coding: utf-8 -*-
"""
Created on Wed Nov  1 11:01:49 2023
@author: Otto Milvang, sjakk@milvang.no
"""
import json
import sys
from decimal import Decimal
import random

class chessjson:

    # Read trf into a JSON for Chess data structure

    # constructor function
    def __init__(self):
        # random.seed(a=None, version=2)
        self.chessjson = {
            "filetype": "Event",
            "version": "1.0",
            "origin": "chessjson ver. 1.00",
            "published": "",
            "status": {"code": 0, "error": []},
            "event": {
                "name": "",
                "regulations": {},
                "ratingLists": [],
                "profiles": [],
                "teams": [],
                "tournaments": [],
            },
        }
        self.default_score = {
            "game": {
                "W": Decimal("1.0"),
                "D": Decimal("0.5"),
                "L": Decimal("0.0"),
                "F": "W",
                "H": "D",
                "Z": Decimal("0.0"),
                "P": "W",
                "A": "D",
                "U": "Z",
            },
            "match": {
                "W": Decimal("2.0"),
                "D": Decimal("1.0"),
                "L": Decimal("0.0"),
                "F": "W",
                "H": "D",
                "Z": Decimal("0.0"),
                "P": "D",
                "A": "D",
                "U": "Z",
                "FG": "W*",
                "HG": "D*",
                "ZG": "Z*",
                "PG": "P*",
            },
        }

        self.current_id = 0
        self.pid = {}  # Lookup table for id
        # The result the other side of a game has, for a game record that carries only
        # one side's result. get_score() and is_vur() reach this whenever a 001 record
        # names an opponent whose own row never came back to record the same game -- a
        # player who withdrew, most often.
        #
        # The letters are the score system's, not the TRF result column's: TRF-2026 gives
        # the result column its own codes and trf2json.self.results translates them before
        # anything is stored, so a TRF "U" (pairing-allocated bye) arrives here as "P" and
        # a TRF "X" or "?" as "A". Every key of default_score above therefore has to
        # appear here; a JSON event handed to the engine directly may use any of them,
        # because the schema calls a side's "result" a string and leaves the vocabulary to
        # the score system.
        self.reverse = {
            "W": "L",   # a win against a loss
            "D": "D",   # a draw against a draw
            "L": "W",
            "F": "Z",   # a forfeit win against the forfeit that gave it
            "H": "H",   # a half-point bye is half a point unplayed on both sides
            "Z": "W",
            "P": "Z",   # a pairing-allocated bye has no opponent; a named one played
                        # nothing and scores nothing
            "A": "A",
            "U": "U",
        }

        if sys.version_info[0] < 3 or sys.version_info[0] == 3 and sys.version_info[1] < 8:
            self.chessjson["status"]["code"] = 500
            self.chessjson["result"]["error"].append("Python version must be at least ver. 3.8")

    def print_warning(self, line):
        if self.debug:
            print(line)
            pass
        return

    def next_id(self):
        self.current_id += 1
        return self.current_id

    def get_event(self):
        return self.chessjson["event"]

    def get_status(self):
        return self.chessjson["status"]["code"]

    def put_status(self, code, msg):
        self.chessjson["status"]["code"] = code
        if code == 0:
            self.chessjson["status"]["info"] = msg
        else:
            self.chessjson["status"]["error"].append(msg)

    def put_warning(self, msg):
        # A remark that does not stop the processing (the status code stays as it is)
        status = self.chessjson["status"]
        if not isinstance(status.get("warning"), list):
            status["warning"] = []
        status["warning"].append(msg)

    def get_default_score(self):
        if "scores" in dir(self):
            return self.scores.score
        else:
            return self.default_score.copy()

    def add_tournament(self, tournamentno, team, numRounds):
        self.chessjson["event"]["tournaments"].append(
            {
                "tournamentNo": tournamentno,
                "fullName": "",
                "format": {
                    "tournamentType": "Tournament",
                    "teamTournament": team,
                    "numRounds": numRounds,
                    "teamSize": 0,
                    "rankOrder": ["PTS"],
                },
                "schedule": [{
                    "roundNo": 0,
                    "site": "",
                    "fideList": "",
                    "scoreSystem": self.get_default_score(),
                    "timeControl": {"description": "", "encoded": ""},
                 }],
                "currentRound": 0,
                "competitors": [],
                "gameList": [],
                "matchList": [],
            }
        )
        return self.get_tournament(tournamentno)

    def add_ratinglist(self, name, description = None):
        for ratingList in self.chessjson["event"]["ratingLists"]:
            if ratingList["listName"] == name:
                return
        self.chessjson["event"]["ratingLists"].append({"listName": name})
        if description is not None:
            self.chessjson["event"]["ratingLists"][-1]["description"] = description


    def get_tournament(self, tournamentno):
        for tournament in self.chessjson["event"]["tournaments"]:
            if tournament["tournamentNo"] == tournamentno:
                return tournament
        return None

    def parse_score_system(self, name, txt):
        scoresystem = self.get_scoresystem(self.chessjson["event"]["scoreLists"], name)
        try:
            for param in txt.split(","):
                param = param.replace("=", ":")
                args = param.split(":")
                scoresystem[args[0]] = float(args[1])
        except:
            self.put_status(402, "Error in score system, " + str(txt))

    def replace_str_with_decimal(self, parent, key, obj, isPoints):
        isPoints = isPoints or key in ["gamePoints", "matchPoints", "teamPoints", "points", "scoreSystem"]
        if isinstance(obj, dict):
            for k, v in obj.items():
                self.replace_str_with_decimal(obj, k, v, isPoints)
        elif isinstance(obj, list):
            for v in obj:
                self.replace_str_with_decimal(obj, "key", v, isPoints)
        elif isPoints and isinstance(obj, str):
            try:
                parent[key] = Decimal(obj)
            except:
                pass
        return

    def parse_file(self, lines, verbose):
        # now = time.time()
        # self.chessjson = json.loads(lines, parse_float=Decimal)
        self.chessjson = json.loads(lines)
        self.replace_str_with_decimal(None, "key", self.chessjson, False)
        self.update_competitor_rating()

    def update_competitor_rating(self):
        # The rating of a competitor is a value (int or None). Older files have an object
        # {"list": ..., "rating": ...} there; only its value is kept.
        for tournament in self.chessjson.get("event", {}).get("tournaments", []):
            for competitor in tournament.get("competitors", []):
                for cmp in [competitor] + competitor.get("cplayers", []):
                    if isinstance(cmp.get("rating"), dict):
                        cmp["rating"] = cmp["rating"].get("rating")

    # format.ratingUsed says which rating a competitor has, separately for pairing (the
    # initial order) and for the rating-based tie-breaks:
    #   {"pairing":  {"ratingList": ["TRF", "ITA"], "select": "max"},
    #    "tiebreak": {"ratingList": ["TRF", "ITA"], "select": "max"}}
    # select: first (the first list, rated or not), rated (the first list the player is
    # rated in), max, min, none (no rating).

    # Record 172 (TRF-2026): code -> (select, national list first)
    rating_methods = {
        "FIDE":  ("first", False),
        "NRO":   ("first", True),
        "FIDON": ("rated", False),
        "NIDOF": ("rated", True),
        "HBFN":  ("max",   False),
        "LBFN":  ("min",   False),
        "OTHER": ("none",  False),
    }

    def rating_rule_from_method(self, method, fidelist, natlist):
        method = {"FIDEON": "FIDON"}.get(method, method)    # spelling found in test files
        if method not in self.rating_methods:
            return None
        select, natfirst = self.rating_methods[method]
        lists = [natlist, fidelist] if natfirst else [fidelist, natlist]
        return {"ratingList": lists, "select": select}

    def rating_method_from_rule(self, rule, fidelist):
        # The 172 code and the national list of a rule, None if no code describes it
        if not isinstance(rule, dict):
            return None
        lists = rule.get("ratingList", [])
        if len(lists) != 2 or fidelist not in lists or lists[0] == lists[1]:
            return None
        natlist = lists[1] if lists[0] == fidelist else lists[0]
        for method, (select, natfirst) in self.rating_methods.items():
            if select == rule.get("select") and (select in ["max", "min", "none"] or natfirst == (lists[0] == natlist)):
                return (method, natlist)
        return None

    def select_rating(self, profile, rule):
        # The rating a rule from format.ratingUsed gives a player, None when unrated
        values = []
        for name in rule.get("ratingList", []):
            ratings = [entry.get("rating") for entry in profile.get("rating", []) if entry.get("list") == name]
            values.append(ratings[0] if ratings and ratings[0] else None)
        select = rule.get("select", "first")
        rated = [value for value in values if value is not None]
        if select == "first":
            return values[0] if values else None
        if select == "rated":
            return rated[0] if rated else None
        if select == "max":
            return max(rated) if rated else None
        if select == "min":
            return min(rated) if rated else None
        return None
        

    def tournament_getvalue(self, tournamentno, key):
        tournament = self.get_tournament(tournamentno)
        if tournament is None:
            return None
        return tournament[key]

    def tournament_setvalue(self, tournamentno, key, value):
        tournament = self.get_tournament(tournamentno)
        if tournament is None:
            return
        tournament[key] = value

    # append_profile
    # check if a profile exist in the profile list.
    # if True: Update the profile object and return the ID
    # if False: Add the profile to the profile list

    def create_profile(self, fideId, firstName, lastName, sex, federation, fideTitle=None):
        profile = {
            "id": 0,
            "fideId": fideId,
            "firstName": firstName,
            "lastName": lastName,
            "sex": "u",
            "federation": "",
            "fideName": ", ".join(name for name in [lastName, firstName] if name),
        }
        pid = self.append_profile(profile)
        return pid

    def get_profile(self, pid):
        return self.pid[pid]

    def append_profile(self, profile):
        if "id" in profile and profile["id"] != 0:
            return max(0, profile["id"])
        pid = profile["id"] = self.next_id()
        self.chessjson["event"]["profiles"].append(profile)
        self.pid[pid] = profile
        return pid

    # append_team
    # check if a team exist in the profile list.
    # if True: Update the team object with the profileId (if > 0) and return the ID
    # if False: Add the team to the team list

    def append_team(self, team, profileid):
        if type(team) is type(""):
            team = {"id": 0, "teamName": team, "players": []}
        teamname = team["teamName"]
        for elem in self.chessjson["event"]["teams"]:
            if elem["teamName"] != teamname:
                continue
            for key, value in team.items():
                if (type(value) is type(0) and value != 0) or (type(value) is type("0") and value != ""):
                    elem[key] = value
                if profileid > 0 and not (profileid in elem["players"]):
                    elem["players"].append(profileid)
            return elem["id"]
        tid = team["id"] = self.next_id()
        if profileid > 0 and not (profileid in team):
            team["players"].append(profileid)
        self.chessjson["event"]["teams"].append(team)
        return tid

    # append_result
    # check if a result exist in the result list.
    # if True: Update the result object with the new result and return the ID
    # if False: Add the result to the result list

    def append_result(self, results, result):
        # The two players' records of one game are merged. A game without a white player
        # (a forfeit win as black, Opnt=0 in Tournament Service) is identified by its black player.
        white = self.get_result_cid(result, "white")
        gamelist = [game for game in results if game["round"] == result["round"] and self.get_result_cid(game, "white") == white
                    and (white > 0 or self.get_result_cid(game, "black") == self.get_result_cid(result, "black"))]
        if len(gamelist) > 0:
            elem = gamelist[0]
            if self.get_result_res(elem, "white", None) is None and self.get_result_res(result, "white", None) is not None:
                if elem["white"] is not None:
                    elem["white"]["result"] = self.get_result_res(result, "white")
                # if (result['white'] == trace or result['black'] == trace):
                #    print('Update white', elem)
            if self.get_result_res(elem, "black", None) is None and self.get_result_res(result, "black", None) is not None:
                if elem["black"] is not None:
                    elem["black"]["result"] = self.get_result_res(result, "black")
                # if (result['white'] == trace or result['black'] == trace):
                #    print('Update black', elem)
            return elem["id"]
        rid = result["id"] = self.next_id()
        results.append(result)
        return rid

    def update_results(self, results):
        for res in ["white", "black"]:
            for elem in results:
                if res in elem and "result" not in elem[res]:
                    elem[res]["result"] = "Z"

    def append_game_to_match(self, results, result):
        # trace = 0
        for elem in results:
            if elem["round"] == result["round"] and (self.get_result_cid(elem, "white") == self.get_result_cid(result, "white")):
                if self.get_result_res(elem, "white", None) is None and self.get_result_res(result, "white", None) is not None:
                    if elem["white"] is not None:
                        elem["white"]["result"] = self.get_result_res(result, "white")
                    # if (result['white'] == trace or result['black'] == trace):
                    #    print('Update white', elem)
                if not ("black" in elem) and ("black" in result):
                    if elem["black"] is not None:
                        elem["black"]["result"] = result["black"]["result"]
                    # if (result['white'] == trace or result['black'] == trace):
                    #    print('Update black', elem)
                return elem["id"]
        rid = result["id"] = self.next_id()
        # if (result['white'] == trace or result['black'] == trace):
        #    print('First', result)
        results.append(result)
        return rid


    # ==============================
    #
    # Common function to build help structures
    #

    # build_tournament_teamcompetitors
    # return two lists cplayers and cteam that uses competition cid as index
    # cplayers[teamCid] is an array of all player-competiotors cid
    # cteam[playerCid] is the cid of the corresponding team

    def build_tournament_teamcompetitors(self, tournament):
        if not self.get_parameter(tournament, "teamTournament", default=False):
            return [None, None]
        team_competitors = tournament["competitors"]
        # player_competitors = tournament['playerSection']['competitors']
        # with open('C:\\temp\\team.json', 'w') as f:
        # json.dump(self.cteam, f, indent=2)
        # with open('C:\\temp\\results.json', 'w') as f:
        # json.dump(tournament['teamSection']['results'], f, indent=2)
        # with open('C:\\temp\\player.json', 'w') as f:
        # json.dump(self.cplayers, f, indent=2)
        clookup = {}
        cplayers = {}
        cteam = {0: 0}
        for team in team_competitors:
            cid = team["cid"]
            cplayers[cid] = []
            if "teamId" not in team:
                if len(team["cplayers"]) > 0 and "teamId" in team["cplayers"][0]:
                    team["teamId"] = team["cplayers"][0]["teamId"]
                else:
                    team["teamId"] = 0
            teamid = team["teamId"]
            clookup[teamid] = cid
            for player in team["cplayers"]:
                pcid = player["cid"]
                teamid = player["teamId"]
                if teamid in clookup:
                    cplayers[clookup[teamid]].append(cid)
                cteam[pcid] = cid  # clookup[teamid]
        # with open('C:\\temp\\cteam.json', 'w') as f:
        # json.dump(cteam, f, indent=2)
        # with open('C:\\temp\\cplayer.json', 'w') as f:
        # json.dump(cplayers, f, indent=2)
        return [cplayers, cteam]


    # get_score
    # return a float value from result struct and color


    def get_score(self, slist, result, color):
        res = self.recorded_result(result, color, default="Z")
        if res is None:
            # print("get_score" ,  slist, result, color, "Null")
            return Decimal("0.0")
        while res in slist:
            if res == "L" and result["played"] is False:
                res = "Z"
            res = slist[res]
        # print("get_score" ,  slist, result, color, res)
        return res

    def is_vur(self, result, color):  #
        if result["played"]:
            return False
        res = self.recorded_result(result, color, default="Z")
        if res is None:
            return True
        # if res == 'W' and result['black'] > 0:  // Full point bye is not vur
        if res == "W":
            return False
        return True

    # build_all_games for a team
    # return a dict where competitors game in a list in
    # allgames[round][cid] where cid is cid for a team

    def all_pids(self):
        if not hasattr(self, "pids") or len(self.chessjson["event"]["profiles"]) != len(self.pids):
            self.pids = {elem["id"]: elem for elem in self.chessjson["event"]["profiles"]}
        return self.pids

    def all_tids(self):
        if not hasattr(self, "tids") or len(self.chessjson["event"]["teams"]) != len(self.tids):
            self.tids = {elem["id"]: elem for elem in self.chessjson["event"]["teams"]}
        return self.tids

    def build_all_games(self, tournament, cteam, makecopy):
        allgames = {}
        for game in tournament["gameList"]:
            rnd = game["round"]
            if rnd not in allgames:
                allgames[rnd] = {}
            arnd = allgames[rnd]
            for col in [self.get_result_cid(game, "white"), self.get_result_cid(game, "black")]:
                if col in cteam:
                    nteam = cteam[col]
                    if nteam not in arnd:
                        arnd[nteam] = []
                    cgame = game.copy() if makecopy else game
                    arnd[nteam].append(cgame)
        return allgames

    def build_games_from_id(self, tournament):
        return  {game["id"]: game for game in tournament["gameList"]  }



    # update_tournament_random
    # Update all competitors with random value

    def update_tournament_random(self, tournament, isteam):
        update = False
        competitors = tournament["competitors"]
        for competitor in competitors:
            if "random" not in competitor:
                competitor["random"] = random.random()
                update = True
        if update:
            ro = sorted(competitors, key=lambda p: (p["random"], p["cid"]))
            rnd = 0
            for competitor in ro:
                rnd += 1
                competitor["random"] = rnd

    # update_chessjson_format
    # Remove  'teamSection' and 'playerSection'

    def update_chessjson_format(self, tournament, isteam):
        pass

    def get_numrounds(self, tournament):
        numrounds = max(
            self.get_parameter(tournament, "numRounds", default=0), 
            self.get_parameter(tournament, "currentRound", default=0)
            )
        return(numrounds)

    # event and tournament regulations are stored in a list of dicts, one for each round. 
    # The first element is the event regulations, and the rest are the tournament regulations for each round. 
    # This function returns the value of a regulation for a given tournament and round, 
    # or the event regulation if the tournament regulation is not found.

    def get_parameter_dict(self, tournament, key, rnd=0, clamp=False):
        event_parameters = ["fullName", 
                            "tournamentHandler"]
        event_regulations = ["site", 
                             "federation", 
                             "startDate", 
                             "endDate", 
                             "arbiters"]
        tournament_parameters = ["fullName", 
                                 "currentRound"]
        format_parameters = ["tournamentType", 
                             "teamTournament", 
                             "numRounds", 
                             "teamSize", 
                             "rankOrder", 
                             "topColor", 
                             "teamSequence", 
                             "pairingSystem",
                             "acceleration",
                             "maxMeets",
                             "ratingUsed"]
        schedule_parameters = ["roundNo", 
                               "numRounds", 
                               "site", 
                               "fideList", 
                               "scoreSystem", 
                               "timeControl", 
                               "startDate", 
                               "endDate", 
                               "arbiters"]

        if rnd == -1:
            if key in event_parameters:
                return self.chessjson["event"]
            if key in event_regulations:
                return self.chessjson["event"]["regulations"]
            # breakpoint()
        if rnd == 0 and key in tournament_parameters:
            return tournament
        elif rnd == 0 and key in format_parameters:
            return tournament["format"]
        elif key in schedule_parameters and rnd >= 0:
            # schedule[n] is round n. Reading a round after the last entry gives the last
            # entry (clamp); round -1 does not wrap around to the end of the list.
            schedule = tournament["schedule"]
            if rnd >= len(schedule):
                if not clamp or len(schedule) == 0:
                    return None
                rnd = len(schedule) - 1
            return schedule[rnd]
        return None

    def get_parameter(self, tournament, key, rnd=0, default=None):
        # if not isinstance(rnd, int): breakpoint()
        while True:
            dictory = self.get_parameter_dict(tournament, key, rnd, clamp=True)
            if dictory is None:
                # breakpoint()
                return default
            if key in dictory:
                return dictory[key]
            if rnd > -1:
                rnd -= 1
                continue
            return default
            

    def put_parameter(self, tournament, key, value, rnd=0):
        dictory = self.get_parameter_dict(tournament, key, rnd)
        if dictory is None:
            raise ValueError(f"Cannot find parameter {key} for tournament {tournament['tournamentNo']} at round {rnd}")
        dictory[key] = value
        return value


    def get_topcolor(self, tournament, defcolor):
        if (topcolor := self.get_parameter(tournament, "topColor")) is not None:
            return topcolor
        mlist = tournament["matchList"]
        glist = tournament["gameList"]
        clist = mlist if "matchList" in tournament and len(mlist) > 0 else glist
        if len(clist) > 0:
            clist = sorted(clist, key=lambda p: (p["round"], 
                self.get_result_cid(p, "black") == 0, 
                min(self.get_result_cid(p, "white"), self.get_result_cid(p, "black"))))
            topcolor = "w" if self.get_result_cid(clist[0], "white") < self.get_result_cid(clist[0], "black") else "b"
            return topcolor.lower()
        if defcolor is not None and defcolor in ["w", "b", "W", "B"]:
            return defcolor.lower()
        return defcolor


    def get_result_value(self, result, color, key, default=None):
        if color != "white" and color != "black":
            raise ValueError("Color must be 'white' or 'black'")
        if color in result and result[color] is not None:
            return result[color].get(key, default)
        return default

    def get_result_cid(self, result, color):
        return self.get_result_value(result, color, "cid", 0)

    def get_result_res(self, result, color, default="Z"):
        return self.get_result_value(result, color, "result", default)

    def recorded_result(self, result, color, default=None):
        """Return this side's result letter, deriving it from the other side.

        Callers that need the legacy ``"Z"`` fallback pass it explicitly;
        callers interested in the recorded letter can distinguish a missing
        result from an explicit zero without duplicating one-sided-game lookup.
        """
        res = self.get_result_res(result, color, default)
        other = "black" if color == "white" else "white"
        if res is None and self.get_result_cid(result, "black") > 0 and other in result:
            return self.reverse.get(self.get_result_res(result, other, default=None))
        return res
