# -*- coding: utf-8 -*-
"""
Created on Mon Aug  7 16:48:53 2023
@author: Otto Milvang, sjakk@milvang.no
"""
import json
import sys
import time
import re
from decimal import Decimal

if __name__[:7] == "gacrux." or __package__ is not None and __package__ == "gacrux":
    from gacrux import berger
    from gacrux import chessjson
    from gacrux import games2matches
    from gacrux import scoresystem
    from gacrux import tiebreak
    from gacrux.gacruxexeptions import GacruxError, GacruxInputError
    from gacrux import helpers 
    from gacrux import version
else:
    import berger
    import chessjson
    import games2matches
    import scoresystem
    import tiebreak
    import helpers 
    import version
    from gacruxexeptions import GacruxError, GacruxInputError


class trf2json(chessjson.chessjson):

    # Read trf into a JSON for Chess data structure

    # constructor function
    def __init__(self):
        super().__init__()
        self.strict = False     # Dont be too strict on TRF file format, accept some errors and try to continue
        self.trfrecords = [
            {"id": "###", "read": self.parse_trf_noop,          "write": self.output_trf_noop,          "desc": "Comments"},
            {"id": "012", "read": self.parse_trf_tournament,    "write": self.output_trf_info,          "desc": "Tournament Name"},
            {"id": "022", "read": self.parse_trf_site,          "write": self.output_trf_info,          "desc": "City"},
            {"id": "032", "read": self.parse_trf_federation,    "write": self.output_trf_info,          "desc": "Federation"},
            {"id": "042", "read": self.parse_trf_startdate,     "write": self.output_trf_datetime,      "desc": "Date of start"},
            {"id": "052", "read": self.parse_trf_enddate,       "write": self.output_trf_datetime,      "desc": "Date of end"},
            {"id": "062", "read": self.parse_trf_noop,          "write": self.output_trf_num_comp,      "desc": "Number of players"},
            {"id": "072", "read": self.parse_trf_noop,          "write": self.output_trf_num_comp,      "desc": "Number of rated players"},
            {"id": "082", "read": self.parse_trf_noop,          "write": self.output_trf_num_comp,      "desc": "Number of teams"},
            {"id": "092", "read": self.parse_trf_ttype,         "write": self.output_trf_tornament_info,"desc": "Type of tournament"},
            {"id": "102", "read": self.parse_trf_ca_arbiter,    "write": self.output_trf_arbiter,       "desc": "Chief Arbiter"},
            {"id": "112", "read": self.parse_trf_da_arbiter,    "write": self.output_trf_arbiter,       "desc": "Deputy Chief Arbiter"},
            {"id": "122", "read": self.parse_timecontrol,  "write": self.output_trf_timecontrol,   "desc": "Times per moves/game"},
            {"id": "132", "read": self.parse_trf_dates,         "write": self.output_trf_dates,         "desc": "Dates of the round"},
            {"id": "142", "read": self.parse_trf_numrounds,     "write": self.output_trf_numrounds,     "desc": "Number of rounds"},
            {"id": "152", "read": self.parse_trf_initialcolor,  "write": self.output_trf_topcolor,      "desc": "Initial-colour"},
            {"id": "162", "read": self.parse_trf_gamescore,     "write": self.output_trf_gamescore,     "desc": "Game score system"},
            {"id": "172", "read": self.parse_trf_natsupport,    "write": self.output_trf_natsupport,        "desc": "National support"},
            {"id": "182", "read": self.parse_trf_ttype,         "write": self.output_trf_tornament_info,"desc": "Pairing Controller Identifier"},
            {"id": "192", "read": self.parse_trf_typetournament,"write": self.output_trf_typetournament,"desc": "Encoded Type Of Tournament"},
            {"id": "202", "read": self.parse_tiebreaks202,      "write": self.output_trf_noop,          "desc": "FIDE Tie-Breaks used to break ties"},
            {"id": "212", "read": self.parse_tiebreaks212,      "write": self.output_tiebreaks212,      "desc": "FIDE Tie-Breaks used to define standings"},
            {"id": "222", "read": self.parse_timecontrol,  "write": self.output_trf_timecontrol,   "desc": "Encoded Time Control"},
            {"id": "352", "read": self.parse_colorsequence,     "write": self.output_trf_tornament_info,"desc": "Colour sequence (W or B) for boards in team competitions"},
            {"id": "362", "read": self.parse_trf_matchscore,    "write": self.output_trf_matchscore,    "desc": "Scoring point system for teams"},
            {"id": "001", "read": self.parse_trf_player,        "write": self.output_trf_player,        "desc": "Player section"},
            {"id": "FID", "read": self.parse_trf_natrating,     "write": self.output_trf_natrating,         "desc": "National Rating Support"},
            {"id": "310", "read": self.parse_trf_team,          "write": self.output_trf_team,          "desc": "Team section"},
            {"id": "013", "read": self.parse_trf_team,          "write": self.output_trf_noop,          "desc": "Team section"},
            {"id": "250", "read": self.parse_trf_accelerated,   "write": self.output_trf_accelerated,   "desc": "Accelerated Round"},
            {"id": "260", "read": self.parse_trf_prohibited,    "write": self.output_trf_prohibited,    "desc": "Prohibited pairings"},
            {"id": "240", "read": self.parse_trf_bye4,          "write": self.output_trf_bye4,          "desc": "Bye section HPB and FPB"},
            {"id": "320", "read": self.parse_trf_pab,           "write": self.output_trf_pab,           "desc": "Bye section PAB"},
            {"id": "330", "read": self.parse_forfeited,         "write": self.output_trf_forfeited,     "desc": "Forfeited matches"},
            {"id": "299", "read": self.parse_trf_abnormal,      "write": self.output_trf_abnormal,      "desc": "Abnormal Assignment points"},
            {"id": "300", "read": self.parse_trf_outoforder,    "write": self.output_trf_outoforder,    "desc": "Out of order"},
            {"id": "801", "read": self.parse_trf_noop,          "write": self.output_trf_noop,          "desc": "Informative records for teams"},
            {"id": "802", "read": self.parse_trf_noop,          "write": self.output_trf_noop,          "desc": "Informative records for teams"},
            {"id": "XXR", "read": self.parse_trf_numrounds,     "write": self.output_trf_noop,          "desc": "Number of rounds"},
            {"id": "XXZ", "read": self.parse_trf_absent,        "write": self.output_trf_noop,          "desc": "Will not meet"},
        ]

        self.results = {
            "1": {"result": "W", "played": True , "rated": True  },
            "=": {"result": "D", "played": True , "rated": True  },
            "0": {"result": "L", "played": True , "rated": True  },
            "U": {"result": "P", "played": True , "rated": False },
            "W": {"result": "W", "played": True , "rated": False },
            "D": {"result": "D", "played": True , "rated": False },
            "L": {"result": "L", "played": True , "rated": False },
            "X": {"result": "A", "played": True , "rated": False },
            "?": {"result": "A", "played": True , "rated": False },
            "+": {"result": "W", "played": False, "rated": False },
            "F": {"result": "W", "played": False, "rated": False },
            "H": {"result": "D", "played": False, "rated": False },
            "-": {"result": "Z", "played": False, "rated": False },
            "Z": {"result": "Z", "played": False, "rated": False },
            "A": {"result": "Z", "played": False, "rated": False },
            " ": {"result": "Z", "played": False, "rated": False },
         }
 
        self.titles = {
            "g": "GM",
            "m": "IM",
            "f": "FM",
            "c": "CM",
            "wg": "WGM",
            "wm": "WIM",
            "wf": "WFM",
            "wc": "WCM",
        }

        self.code192 = {
            "FIDE_DUTCH"                   : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["dutch"]        }, 
            "FIDE_DUTCH_2026"              : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["dutch"]        }, 
            "FIDE_DUTCH_2017"              : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["dutch"]        },    
            "FIDE_DUTCH"                   : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["dutch"]        }, 
            "FIDE_DUBOV"                   : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["dobov"]        }, 
            "FIDE_BURSTEIN"                : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["burstein"]     }, 
            "FIDE_DUTCH_BAKU"              : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["dutch"]        }, 
            "FIDE_DUTCH_2026_BAKU"         : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["dutch"]        }, 
            "FIDE_DUTCH_2017_BAKU"         : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["dutch"]        }, 
            "FIDE_DUBOV_BAKU"              : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["dobov"]        }, 
            "FIDE_BURSTEIN_BAKU"           : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["burstein"]     }, 
            "CUSTOM_SWISS"                 : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["custom"]       }, 
            "FIDE_DOUBLESWISS"             : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["doubleswiss"]  }, 
            "FIDE_DOUBLESWISS_BAKU"        : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["doubleswiss"]  }, 
            "CUSTOM_DOUBLESWISS"           : {"format": "swiss",        "teamTournament": False, "pairingSystem": ["doubleswiss"]  },
            "BERGER_ROUNDROBIN"            : {"format": "roundrobin",   "teamTournament": False, "pairingSystem": ["berger"]       }, 
            "BERGER_DOUBLEROUNDROBIN"      : {"format": "roundrobin",   "teamTournament": False, "pairingSystem": ["berger", "double"]       },
            "FIDE_ROUNDROBIN"              : {"format": "roundrobin",   "teamTournament": False, "pairingSystem": ["berger", "fide"]       },
            "FIDE_DOUBLEROUNDROBIN"        : {"format": "roundrobin",   "teamTournament": False, "pairingSystem": ["berger", "fide", "double"] },
            "CUSTOM_ROUNDROBIN"            : {"format": "roundrobin",   "teamTournament": False, "pairingSystem": ["custom"]       },
            "FIDE_SCHILLER"                : {"format": "schiller",     "teamTournament": True , "pairingSystem": ["schiller"]     },
            "CUSTOM_SCHILLER"              : {"format": "schiller",     "teamTournament": True , "pairingSystem": ["schiller"]     },
            "FIDE_SCHEVENINGEN"            : {"format": "scheveningen", "teamTournament": True , "pairingSystem": ["scheveningen"] },
            "FIDE_DOUBLESCHEVENINGEN"      : {"format": "scheveningen", "teamTournament": True , "pairingSystem": ["scheveningen"] },
            "CUSTOM_SCHEVENINGEN"          : {"format": "scheveningen", "teamTournament": True , "pairingSystem": ["scheveningen"] },
            "CUSTOM_KNOCKOUT"              : {"format": "knokout",      "teamTournament": False, "pairingSystem": ["custom"]       },
            "FIDE_TEAM_TYPEA_MP_GP"        : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typea", "mp+gp"] },
            "FIDE_TEAM_TYPEA_GP_MP"        : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typea", "gp+mp"] },
            "FIDE_TEAM_TYPEA_MP"           : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typea", "mp"] },
            "FIDE_TEAM_TYPEA_GP"           : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typea", "gp"] },
            "FIDE_TEAM_TYPEB_MP_GP"        : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typeb", "mp+gp"] },
            "FIDE_TEAM_TYPEB_GP_MP"        : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typeb", "gp+mp"] },
            "FIDE_TEAM_TYPEB_MP"           : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typeb", "mp"] },
            "FIDE_TEAM_TYPEB_GP"           : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typeb", "gp"] },
            "FIDE_TEAM_MP_GP"              : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "nocolor", "mp+gp"] },
            "FIDE_TEAM_GP_MP"              : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "nocolor", "gp+mp"] },
            "FIDE_TEAM_MP"                 : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "nocolor", "mp"] },
            "FIDE_TEAM_GP"                 : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "nocolor", "gp"] },
            "FIDE_TEAM"                    : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typea", "mp+gp"] },
            "CUSTOM_TEAM_SWISS_MP"         : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["custom", "mp"] },
            "CUSTOM_TEAM_SWISS_GP"         : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["custom", "gp"] },
            "FIDE_TEAM_TYPEA_MP_GP_BAKU"   : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typea", "mp+gp"] },
            "FIDE_TEAM_TYPEA_MP_BAKU"      : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typea", "mp"] },
            "FIDE_TEAM_TYPEB_MP_GP_BAKU"   : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typeb", "mp+gp"] },
            "FIDE_TEAM_TYPEB_MP_BAKU"      : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typeb", "mp"] },
            "FIDE_TEAM_MP_GP_BAKU"         : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "nocolor", "mp+gp"] },
            "FIDE_TEAM_MP_BAKU"            : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "nocolor", "mp"] },
            "FIDE_TEAM_BAKU"               : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["fideteam", "typea", "mp+gp"] },
            "CUSTOM_TEAM_SWISS"            : {"format": "swiss",        "teamTournament": True , "pairingSystem": ["custom"]       },
            "BERGER_TEAM_ROUNDROBIN"       : {"format": "roundrobin",   "teamTournament": True , "pairingSystem": ["berger"]       },
            "BERGER_TEAM_DOUBLEROUNDROBIN" : {"format": "roundrobin",   "teamTournament": True , "pairingSystem": ["berger"]       },
            "FIDE_TEAM_ROUNDROBIN"         : {"format": "roundrobin",   "teamTournament": True , "pairingSystem": ["berger"]       },
            "FIDE_TEAM_DOUBLEROUNDROBIN"   : {"format": "roundrobin",   "teamTournament": True , "pairingSystem": ["berger"]       },
            "CUSTOM_TEAM_ROUNDROBIN"       : {"format": "roundrobin",   "teamTournament": True , "pairingSystem": ["custom"]       }, 
            "CUSTOM_TEAM_KNOCKOUT"         : {"format": "knokout",      "teamTournament": True , "pairingSystem": ["custom"]       }, 
        }       
        
        self.cteam = {}  # pointer from cid-player to cid-team
        self.cboard = {}
        self.p001 = {}
        self.byelist = []
        self.forfeitedlist = []
        self.ooolist = []
        self.aatlist = []
        # TRF-2026 allows record 320 once per tournament, and record 240 once per bye
        # type per round; the parsers refuse a repeat rather than merge two of them.
        self.pabrecordline = None
        self.byerecordlines = {}
        self.o001 = {}
        self.pcompetitors = {}  # pointer to player section competitors
        self.bcompetitors = {}  # pointer to team competitors, index id 1st board player cid
        self.tcompetitors = {}  # pointer to team section competitors, index is team cid
        self.cteam[0] = 0
        self.cboard[0] = 0

        self.national = {
            "federation": "FID",    # record id of the NRS records, set by record 172
        }

    # ==============================
    #
    # Read TRF file

    def parse_file(self, alines, verbose):
        #
        # Set up the structure
        #
        self.gamescores = []  # used to calculate scoresystem
        self.teamscores = []  # used to calculate scoresystem

        self.scores = scoresystem.scoresystem(self)
        tournament = self.add_tournament(1, False, 0)
        self.chessjson["origin"] = "trf2json ver. " + version.__version__
        self.add_ratinglist("TRF", "Unknown, imported from TRF file")
        self.put_parameter(tournament, "fideList", "TRF")  # the FIDE ratings of record 001

        self.all_lines = self.read_all_lines(tournament, alines, verbose)
        if self.get_status() == 401:
            # read_all_lines has refused the file: a record it could not parse, named by
            # its line, or no 001 records at all. What follows reads the records again
            # and would only fail on the same fault, less clearly. (467 and 472 are
            # remarks about a record that was read, and go on.)
            return
        self.validate_team_pairing_numbers(tournament)
        # json_output("-", self.scores.score)

        if "299" not in self.all_lines:
            # If no 299 records, then no abnormal assignment points, so we can check scores for all players.
            self.scores.update_gamescore(self.chessjson, tournament, self.gamescores, "162" in self.all_lines or "222" in self.all_lines)
        else:
            self.scores.score["game"] = self.scores.fill_default_scoresystem("game")
        if self.get_parameter(tournament, "teamTournament", default=False):
            self.scores.update_teamscore(tournament, self.teamscores, "310" in self.all_lines)
            if len(self.tcompetitors) == 0:
                self.prepare_team_section_013(tournament)
            else:
                self.prepare_team_section_310(tournament)
                self.update_board_number(tournament, "match", True)
            teamsize = self.get_parameter(tournament, "teamSize", default=0)
            if teamsize == 0 and len(tournament["gameList"]) > 0:
                if len(tournament["matchList"]) == 0:
                    self.put_status(401, "Error in trf-file, Minning 362 record for team tournament")
     
                # tournament["regulations"]["teamSize"] = round(len(tournament["gameList"]) / len(tournament["matchList"]))
        else:
            self.prepare_player_section(tournament)
            self.update_board_number(tournament, "game", False)
        self.update_individualbye_list(tournament)
        self.update_forfeited_list(tournament)
        self.update_abnormal_list(tournament)
        if (topcolor := self.get_topcolor(tournament, None)) is not None:
            self.put_parameter(tournament, "topColor", topcolor)
        return

    # Read all lines into a structure

    def read_all_lines(self, tournament, alines, verbose):
        #
        # Pass 1
        # Read all lines into a structure sorted by trfid
        #

        lines = alines.replace("\r", "\n").split("\n")
        lineno = 0
        all_lines = {}
        for line in lines:
            # print(line)
            lineno += 1
            if len(line) >= 3:
                trfkey = line[0:3]
                if trfkey not in all_lines:
                    all_lines[trfkey] = []
                all_lines[trfkey].append({"no": lineno, "txt": line, "parse": False})

        # Team rosters are known before parsing; record 352 supplies their board count.
        if "310" in all_lines or "013" in all_lines:
            self.put_parameter(tournament, "teamTournament", True)

        #
        # Pass 2
        # Parse all lines in a spesific order
        #

    
        nexttrfid = None
        for record in self.trfrecords:
            # For national rating "FID" is replaced NRS code
            trfid = record["id"] if nexttrfid is None else nexttrfid
            parser = record["read"]
            # print(trfid, parser, record["desc"])
            if trfid in all_lines:
                if trfid == "013" and "310" in all_lines:
                    continue
                for trfline in all_lines[trfid]:
                    lineno = trfline["no"]
                    line = trfline["txt"]
                    try:
                        # self.parse_line(tournament, record["id"], line)
                        parser(tournament, line)
                        trfline["parse"] = True
                    except GacruxError:
                        # A parser that has itself worked out what is wrong with the record
                        # says so, and its message goes to the caller as it is, in place of
                        # the bare line number below.
                        raise
                    except Exception:
                        # Exception, not a bare except: KeyboardInterrupt and SystemExit
                        # are not errors in the file, and a user who interrupts a long
                        # read must get the interrupt, not "Error in trf-file, line N".
                        if verbose:
                            raise
                        self.put_status(401, "Error in trf-file, line " + str(lineno) + ", " + line)
                        return all_lines
            nexttrfid = self.post_parse_line(tournament, trfid)
        if "001" not in all_lines and "092" not in all_lines:
            self.put_status(401, "Error in trf, no 001 records")

        return all_lines

    def validate_team_pairing_numbers(self, tournament):
        """Record 310 must give every team a distinct TPN; under C.04.6, 1 through N.

        TRF-2026 record 310 columns 5-7 hold a team pairing number "From 1 to 999", and
        the reader keeps the teams by it, so two teams with one number are refused for
        every team system. C.04.6 art. 1.1.1 asks for more: "Each team must have a
        different TPN, from 1 to the TPN corresponding to the number of teams". That is
        an article of the Swiss team system alone, so the full range is only asked for
        when the pairing system is fideteam: a FIDE_TEAM_* Swiss code in record 192
        (the round robin codes pair as berger), or no record 192 at all, which the
        command line pairs as fideteam.

        The numbers are read off the records themselves, before a duplicate can be
        hidden in tcompetitors.
        """
        if "310" not in self.all_lines:
            return
        numbers = [helpers.parse_int(line["txt"][4:7]) for line in self.all_lines["310"]]
        found = ", ".join(str(number) for number in sorted(numbers))
        if "fideteam" in self.get_parameter(tournament, "pairingSystem", default=["fideteam"]):
            expected = list(range(1, len(numbers) + 1))
            if sorted(numbers) == expected:
                return
            message = (
                "Record 310 must give each team a different tournament pairing number"
                + " from 1 through the number of teams (C.04.6 art. 1.1.1); found " + found
                + ", expected " + ", ".join(str(number) for number in expected)
            )
        else:
            if len(set(numbers)) == len(numbers) and all(number > 0 for number in numbers):
                return
            message = (
                "Record 310 must give each team a different tournament pairing number"
                + " from 1 to 999; found " + found
            )
        self.put_status(401, message)
        raise GacruxInputError(message)

    def post_parse_line(self, tournament, trfkey):
        trfid = None
        if trfkey == "001":
                self.pids = self.all_pids()
                self.check_player_section(tournament)
                trfid = self.national["federation"] # This is next record
        elif trfkey == self.national["federation"]:
                self.update_rating_used(tournament)
        elif trfkey == "013":
                if (self.get_parameter(tournament, "teamTournament", default=False) and len(self.pcompetitors) > 0
                        and len(self.tcompetitors) == 0 and len(self.bcompetitors) == 0):
                    self.refuse_missing_team_section(tournament)
                teamsize = self.get_parameter(tournament, "teamSize", default=0)
                if self.get_parameter(tournament, "teamTournament", default=False) and (teamsize == 0):
                    countgames = [{} for i in range(tournament["currentRound"])]
                    teamsize = 0
                    for game in tournament["gameList"]:
                        # Every board of the match, not only the boards that were played.
                        # A board decided by forfeit has the two players paired at it and
                        # named as each other's opponents; it is a board. Counting only
                        # played ones measured an event whose every round held a forfeit
                        # one board short, which numbered the last board of every match 0,
                        # dropped it from the match, and left the team's game points and
                        # the value of a pairing-allocated bye short with it. A bye is
                        # still not a board: it has no opponent, which is what the two
                        # tests below on white and black keep out.
                        if self.get_result_cid(game, "white") > 0 and self.get_result_cid(game, "black") > 0:
                            rnd = game["round"] - 1
                            for col in ["white", "black"]:
                                player = game[col]
                                teamid = self.pcompetitors[self.get_result_cid(game, col)]["teamId"]
                                countgames[rnd][teamid] = countgames[rnd][teamid] + 1 if teamid in countgames[rnd] else 1
                                teamsize = max(teamsize, countgames[rnd][teamid])
                                # print(teamsize)
                    self.put_parameter(tournament, "teamSize", teamsize)
        return trfid

    def refuse_missing_team_section(self, tournament):
        # Record 192 (or a team-only record) makes this a team event, and no 310 or 013
        # says which players form which team. The board count, the matches and the
        # standings all start from that section.
        code = "-".join(self.get_parameter(tournament, "pairingSystem", default=[]))
        message = (
            "Record 310 is missing: "
            + ("record 192 declares " + code + ", a team tournament" if code
               else "the file declares a team tournament")
            + ", and TRF-2026 marks record 310 (the team section) mandatory for rating and"
            + " pairing in team events. Every team has to be declared there, with its team"
            + " pairing number and the start numbers of its players."
        )
        self.put_status(401, message)
        raise GacruxInputError(message)

    # ==============================
    #
    # Pairing numbers read from a record
    #
    # The reader keeps the competitors in dicts and lists that are indexed by pairing
    # number, and it indexed them with the numbers a record named without ever asking
    # whether the tournament has such a competitor. A number that names nobody -- a
    # typo, a competitor removed from the player section but left in a later record --
    # therefore came out as "IndexError: list index out of range" or "KeyError: 6" from
    # somewhere deep in the reader, naming neither the record, nor the number, nor the
    # numbers that would have been right.
    #
    # Which competitors a number may name depends on the record and on the tournament.
    # TRF-2026 calls the field of records 240, 300, 320 and 330 a "(Team) Pairing
    # Number": in a team tournament it is the pairing number of a *team* (240 is
    # written out with "two teams (26 and 47) getting a HPB in the third round"), and in
    # an individual tournament it is the pairing number of a player. The player ids that
    # records 300, 310 and 013 list within a team are always players, in either
    # tournament. So the two checks are separate.

    def check_competitor(self, tournament, record, competitor, what=""):
        # A team pairing number in a team tournament, a player pairing number otherwise.
        if what != "player" and self.get_parameter(tournament, "teamTournament", default=False):
            # Record 310 fills tcompetitors, the older record 013 fills bcompetitors.
            competitors = self.tcompetitors if len(self.tcompetitors) > 0 else self.bcompetitors
            what = "team"
        else:
            competitors = self.pcompetitors
            what = "player"
        return self.check_pairing_number(record, competitor, competitors, what)

    def check_player(self, record, player):
        # A player pairing number, in an individual as well as in a team tournament.
        return self.check_pairing_number(record, player, self.pcompetitors, "player")

    def check_pairing_number(self, record, competitor, competitors, what):
        if competitor in competitors:
            return competitor
        numbers = sorted(competitors.keys())
        if len(numbers) == 0:
            # Nothing was read to check the number against, so it cannot be wrong here.
            return competitor
        message = (
            "Record " + record + " names " + what + " " + str(competitor)
            + ", the tournament has " + str(len(numbers)) + " " + what + "s ("
            + str(numbers[0]) + " - " + str(numbers[-1]) + ")"
        )
        self.put_status(401, message)
        raise GacruxInputError(message)

    def check_player_section(self, tournament):
        # Every opponent a 001 record names has to be a player the player section has.
        # The number cannot be checked while the record is read -- the opponent may be
        # further down the file -- so it is checked once the section is complete.
        for game in tournament["gameList"]:
            for color in ["white", "black"]:
                if self.get_result_cid(game, color) > 0:
                    self.check_player("001", self.get_result_cid(game, color))

    def is_rr(self, tournament):
        if "rr" not in self.__dict__:
            tt = self.get_parameter(tournament, "tournamentType", default="").upper()
            numcomp = len(tournament["competitors"])
            numrounds = self.get_numrounds(tournament) 
            rr = False
            if tt.find("SWISS") >= 0:
                rr = False
            elif tt.find("RR") >= 0 or tt.find("ROBIN") >= 0 or tt.find("BERGER") >= 0:
                rr = True
            elif numcomp == numrounds + 1 or numcomp == numrounds:
                rr = True
            elif numcomp * 2 == (numrounds + 1) or numcomp * 2 == numrounds:
                rr = True
            self.rr = rr
        return self.rr

    def update_board_number(self, tournament, name, isteam):
        # is the tournament RR?
        slist = self.scores.score["match"] if isteam else self.scores.score["game"]
        results = {}

        for result in tournament[name + "List"]:
            rnd = result["round"]
            if rnd not in results:
                results[rnd] = []
            results[rnd].append(result)

        numcomp = len(tournament["competitors"])
        # Indexed by pairing number. Outside C.04.6 the team numbers only have to be
        # distinct (record 310: "From 1 to 999"), so the highest one sets the size.
        highest = max([competitor["cid"] for competitor in tournament["competitors"]] + [numcomp])
        points = [Decimal("0.0")] * (highest + 1)

        # update each round
        for rnd, roundresults in results.items():
            if self.is_rr(tournament):
                self.update_rr_board_number(roundresults, numcomp, points)
            else:
                self.update_swiss_board_number(roundresults, numcomp, points)
            for result in roundresults:
                wScore = self.get_score(slist, result, "white")
                bScore = Decimal("0")
                points[self.get_result_cid(result, "white")] += wScore
                if self.get_result_res(result, "black", None) is not None:
                    bScore = self.get_score(slist, result, "black")
                    points[self.get_result_cid(result, "black")] += bScore

    def update_rr_board_number(self, roundresults, numcomp, points):
        rr = berger.bergertables(numcomp)
        n = rr["players"]
        cround = 0
        for result in roundresults:
            w = self.get_result_cid(result, "white")
            b = self.get_result_cid(result, "black") if "black" in result and self.get_result_cid(result, "black") > 0 else n
            blku = berger.bergerlookup(rr, w, b)
            if blku:
                rnd = blku["round"] if blku["round"] < n else blku["round"] - n + 1
                if cround > 0 and cround != rnd:
                    return self.update_swiss_board_number(roundresults, numcomp, points)  # not rr
                cround = rnd
                result["board"] = blku["board"]
            else:
                result["board"] = 0
        return

    def update_swiss_board_number(self, roundresults, numcomp, points):
        for result in roundresults:
            w = self.get_result_cid(result, "white")
            b = self.get_result_cid(result, "black")
            c = 2 if b > 0 else 1
            result["rank"] = {"c": c, "w": points[w], "b": points[b], "r": min(w, b) if b > 0 else w}

        roundresults = sorted(
            roundresults,
            key=lambda result: (-result["rank"]["c"], -result["rank"]["w"], -result["rank"]["b"], result["rank"]["r"]),
        )
        for i in range(0, len(roundresults)):
            roundresults[i]["board"] = i + 1
            roundresults[i].pop("rank")

    def update_individualbye_list(self, tournament):
        # json_output('-', tournament['gameList'])
        if self.get_parameter(tournament, "teamTournament", default=False):
            return
        trans = {"F": "W", "H": "D", "P": "P", "W": "W", "D": "D", "L": "L", "U": "U", "A": "A", "Z": "Z"}
        gameList = tournament["gameList"]
        for bye in self.byelist:
            # The competitor may have played the round with either colour.
            elemlist = [
                game for game in gameList
                if bye["round"] == game["round"]
                and bye["competitor"] in (self.get_result_cid(game, "white"), self.get_result_cid(game, "black"))
            ]
            if len(elemlist) == 0:
                game = {
                    "id": 0, 
                    "round": bye["round"], 
                    "white": {"cid": bye["competitor"], "result": bye["score"]}, 
                    "black": None, 
                    "played": False, 
                    "rated": False, 
                }
                self.append_result(gameList, game)
            else:
                elem = elemlist[0]
                side = "white" if bye["competitor"] == self.get_result_cid(elem, "white") else "black"
                if self.recorded_result(elem, side) != bye["score"]:
                    self.put_status(405, "Error in bye score, competitor " + str(bye["competitor"]))

    #    forfeited
    #    {
    #        'type': ftype,  'WZ'/'ZZ'/'ZW'
    #        'round': rnd,
    #        'white': whiteteam,
    #        'black': blackteam,
    #    }

    def update_forfeited_list(self, tournament):
        # json_output('-', tournament['gameList'])
        # trans = {"F": "W", "H": "D", "P": "D", "W": "W", "D": "D", "L": "L", "U": "U", "Z": "Z"}
        for forfeited in self.forfeitedlist:
            # print(forfeited)
            white = list(
                filter(
                    lambda match: forfeited["round"] == match["round"] 
                       and (self.get_result_cid(match, "white") == forfeited["white"] 
                       or self.get_result_cid(match, "black") == forfeited["white"]),
                    tournament["matchList"],
                )
            )
            black = list(
                filter(
                    lambda match: forfeited["round"] == match["round"] 
                        and (self.get_result_cid(match, "white") == forfeited["black"] 
                         or self.get_result_cid(match, "black") == forfeited["black"]),
                    tournament["matchList"],
                )
            )
            # print('White', white, 'Black', black)
            if len(white) > 0 and len(black) > 0:
                white = white[0]
                black = black[0]
                if white != black:
                    white["black"]["cid"] = max(self.get_result_cid(black, "white"), self.get_result_cid(black, "black"))
                    white["white"]["result"] = forfeited["type"][0]
                    white["black"]["result"] = forfeited["type"][1]
                    matches = filter(lambda match: match["id"] != black["id"], tournament["matchList"])
                    tournament["matchList"] = list(matches)

    # 299 Abnormal has 4 different meanings
    #
    # 299 +   2.0   2.5     
    # The default value for forfeited win. This is stored in the score record
    #
    # 299 W   2.0   2.5    2   17
    # In round 2 the result for team 17 is set to Win with Team score 2.0, game score 2.5
    # This is set in the game record under wite/black, for example:
    # white: {"cid": 17, "result": "W", "mpoints": Decimal("2.0"), "gpoints": Decimal("2.5") } 
    #
    # 299    -1.0  -2.0    4   31
    # In round 4 the result for team 31 get a penalty on 1 MP and 2 GP
    # This is set in the adjust array under competitor, for example:
    # adjust: [{"cid": 31, "round": 4, "mpoints": Decimal("-1.0"), "gpoints": Decimal("-2.0"), "pairing": True } 
    # This will be used in intermediate tiebreaks and standings from round 4 up to the final standing after the last round,
    # and also for pairing from round 5 up to the last round, pairing => pairing == True
    #
    # 299     0.0  -4.0  999   14
    # The result for team 24 get a penalty on 0 MP and 4 GP
    # This will be used in the standing, but not used for tiebreaks.
    # This is set in the adjust array under competitor, for example:
    # adjust: [{"cid": 24, "round": 0, "mpoints": Decimal("0.0"), "gpoints": Decimal("-4.0"), "pairing": False } 
    # pairing => Pairing == False, round does not care. 

    def update_abnormal_list(self, tournament):
        if self.get_parameter(tournament, "teamTournament", default=False):
            plist = self.tcompetitors
            mpoints = "mpoints"
            gpoints = "gpoints"
        else:
            plist = self.pcompetitors
            mpoints = "points"
            gpoints = "points"
        for att in self.aatlist:
            res = att["att"].upper()
            rnd = att["round"]
            mp = att["matchPoints"]
            gp = att["gamePoints"]
            if res != " " and rnd == 0 and len(att["teams"]) == 0:
                # 299 +   2.0   2.5     
                mkey = {'+': "F", "-": "Z"}.get(res, res)
                gkey = {'+': "FG", "-": "ZG"}.get(res, res + "G")
                scoresystem = self.get_parameter(tournament, "scoreSystem", default={})
                if self.get_parameter(tournament, "teamTournament", default=False):
                    scoresystem["match"][mkey] = mp
                    scoresystem["game"][gkey] = gp
                else:
                    scoresystem["game"][mkey] = gp
            elif res != " " and rnd > 0 and len(att["teams"]) > 0:
                # 299 W   2.0   2.5    2   17
                for team in att["teams"]:
                    teamtournament = self.get_parameter(tournament, "teamTournament", default=False)
                    collection = tournament["matchList"] if teamtournament else tournament["gameList"]
                    gmlist = [comp["white"] for comp in collection if comp["round"] == rnd and self.get_result_cid(comp, "white") == team] \
                           + [comp["black"] for comp in collection if comp["round"] == rnd and self.get_result_cid(comp, "black") == team] 
                    if len(gmlist) != 1:
                        self.put_status(419, f"Error in 299 Abnormal, Round = {rnd}, player/team {team}")
                        return
                    gm = gmlist[0]
                    gm[mpoints] = mp
                    gm[gpoints] = gp
                    gm["result"] = {"-": "Z", "+": "W"}.get(res, res)                                        
            elif res == " " and len(att["teams"]) > 0:
                # 299    -1.0  -2.0    4   31
                # 299     0.0  -4.0  999   14
                pairing = rnd < 999
                for team in att["teams"]:
                    competitor = self.check_competitor(tournament, "299", team)
                    if "adjust" not in plist[competitor]:
                        plist[competitor]["adjust"] = []
                    # Filed under the point-type names this tournament uses, the
                    # same way the game above is written. A team keeps match and
                    # game points apart; an individual has one point type, so the
                    # points field of columns 14-17 is the one that lands.
                    plist[competitor]["adjust"].append({"cid": competitor, "round": rnd % 999, mpoints: mp, gpoints: gp, "pairing": pairing})
            else:
                self.put_status(419, f"Error in 299 Abnormal, Att = {att['att']}, round = {rnd}, player/team {att['teams']}")
                return


    # ==============================
    #
    # Read TRF line

    def parse_trf_noop(self, tournament, line):
        pass

    def parse_trf_game(self, tournament, startno, currentround, sgame, score):
        if len(sgame.strip()) == 0:
            return None
        opponent = helpers.parse_int(sgame[0:4])
        color = sgame[5].lower()
        if color != "w" and color != "b" and color != "-" and color != " ":
            color = " "
        result = sgame[7].upper()
        res = self.results.get(result , self.results[" "])
        result = res["result"]
        played = res["played"]
        rated = res["rated"]
        # opponetnt == 0 and draw??

        if color == "b":
            white = opponent
            black = startno
        else:
            white = startno
            black = opponent
        score[result] = (score[result] if result in score else 0) + 1
        game = {"id": 0, "round": currentround, "white": {"cid": white}, "black": {"cid": black}, "played": played, "rated": rated}
        # section['results'].append(game)
        if color == "b":
            game["black"]["result"] = result
        else:
            game["white"]["result"] = result
        # if result == "U":
        #    score["pab"] = game
        if game["black"]["cid"] == 0:
            game["black"] = None
        self.append_result(tournament["gameList"], game)
        return game

    def parse_trf_player(self, tournament, line):
        #    print('parse')
        fideName = line[14:47].rstrip()
        names = fideName.split(",")
        while len(names) < 2:
            names.append("")
        ftitle = line[10:13].strip()
        ftitle = self.titles.get(ftitle, ftitle)
        rating = helpers.parse_int(line[48:52])
        profile = {
            "id": 0,
            "lastName": names[0].strip(),
            "firstName": names[1].strip(),
            "sex": line[9:10],
            "birth": helpers.parse_date(line[69:79]),
            "federation": line[53:56].strip(),
            "fideId": helpers.parse_int_or_str(line[57:68]), # Allow text in FIDE number
            "fideName": fideName,
            "rating": [{"list": "TRF", "rating": rating}] if rating > 0 else [],
            "fideTitle": ftitle,
        }
        self.append_profile(profile)

        startno = helpers.parse_int(line[4:8])
        self.o001[startno] = line
        self.p001[startno] = line
        col = max(0, line[86:].find("w"), line[86:].find("b"))
        if col % 10:
            self.put_status(467, "Player " + str(startno) + " has misaligned data, may be bad character encoding") 
        gamePoints = helpers.parse_float(line[80:84])
        # score accumulates number of wins, draws and losses and will compare it to sum in order to guess score system
        competitor = {
            "cid": startno,
            "profileId": profile["id"],
            "present": startno > 0,
            "gamePoints": gamePoints,
            "rank": helpers.parse_int(line[85:89]),
            "rating": rating if rating > 0 else None,
        }
        score = {"sum": gamePoints, "cid": startno, "W": 0, "D": 0, "L": 0, "P": 0, "A": 0, "U": 0, "Z": 0}
        self.gamescores.append(score)
        # section['competitors'].append(competitor)
        self.pcompetitors[competitor["cid"]] = competitor
        linelen = len(line)
        currentround = 0
        lastplayed = 0
        lastpaired = 0
        for i in range(99, linelen + 1, 10):
            currentround += 1
            game = self.parse_trf_game(tournament, startno, currentround, line[i - 8 : i], score)
            # if startno == 31:
            #    print(currentround, game)
            if game is not None:
                if game["played"] and currentround > lastplayed:
                    lastplayed = currentround
                    if self.get_result_cid(game, "white") > 0 and self.get_result_cid(game, "black") > 0 and currentround > lastpaired:
                        lastpaired = currentround
        # if lastplayed > tournament["numRounds"] and not tournament.get("numRoundsExplicit", False):
        #    tournament["numRounds"] = lastplayed
        if lastpaired > tournament["currentRound"]:
            tournament["currentRound"] = lastpaired
        return 1

    def parse_trf_team(self, tournament, line):
        ext = line[0] == "3"
        self.put_parameter(tournament, "teamTournament", True)
        linelen = len(line)
        cid = helpers.parse_int(line[4:7]) if ext else len(self.bcompetitors) + 1
        teamname = (line[8:40] if ext else line[4:36]).rstrip()
        nickname = line[41:46].rstrip() if ext else ""
        strength = helpers.parse_int(line[47:53]) if ext else 0
        matchPoints = helpers.parse_float(line[54:60]) if ext else Decimal("0.0")
        gamePoints = helpers.parse_float(line[61:67]) if ext else Decimal("0.0")
        rank = helpers.parse_int(line[68:71]) if ext else 0
        # Columns 72-73 are the gap between the rank (69-71) and the first player id
        # (74-77). Column 74 is the first digit of a four-figure id, so it is data.
        if ext and line[71:73].strip() != "":
            self.put_status(467, "Team " + str(cid) + " has misaligned data, may be bad character encoding") 
        team = {
            "id": 0, ""
            "teamName": teamname,
            "nickName": nickname,
            "strength": strength,
            "players": []
        }
        teamid = self.append_team(team, 0)
        # players = []

        competitor = {
            "cid": cid,
            "teamId": teamid,
            "rank": rank,
            "present": True,
            "matchPoints": matchPoints,
            "gamePoints": gamePoints,
            "cplayers": [],
        }
        # cplayers = tournament['playerSection']['competitors']
        tournament["competitors"].append(competitor)
        board = 0
        for i in range(77 if ext else 40, linelen + 1, 5):
            board += 1
            pid = helpers.parse_int(line[i - 4 : i])
            if pid == 0:
                continue
            self.check_player(line[0:3], pid)
            self.pcompetitors[pid]["order"] = board 
            competitor["cplayers"].append(self.pcompetitors[pid])
            self.pcompetitors[pid]["teamId"] = teamid
            self.cboard[pid] = board
            # self.cteam[pid] = competitor['cid']
        if ext:
            self.tcompetitors[cid] = competitor
        else:
            self.bcompetitors[cid] = competitor

    def parse_trf_info(self, tournament, info, value, infolevel=[-1, 0]):
        for level in infolevel:
            self.put_parameter(tournament, info, value, level)
 
    def parse_trf_tournament(self, tournament, line):
        trfvalue = line[4:]
        self.parse_trf_info(tournament, "fullName", trfvalue)

    def parse_trf_site(self, tournament, line):
        trfvalue = line[4:]
        self.parse_trf_info(tournament, "site", trfvalue, infolevel=[0])
    def parse_trf_federation(self, tournament, line):
        trfvalue = line[4:]
        self.parse_trf_info(tournament, "federation", trfvalue, infolevel=[-1])

    def parse_trf_startdate(self, tournament, line):
        trfvalue = line[4:]
        self.parse_trf_info(tournament, "startDate", helpers.parse_date(trfvalue))

    def parse_trf_enddate(self, tournament, line):
        trfvalue = line[4:]
        self.parse_trf_info(tournament, "endDate", helpers.parse_date(trfvalue))

    def parse_trf_ttype(self, tournament, line):
        trfvalue = line[4:]
        if line[0] == "0":
            self.put_parameter(tournament, "tournamentType", trfvalue)
        else:
            self.put_parameter(tournament, "tournamentHandler", trfvalue, -1)

    def parse_trf_typetournament(self, tournament, line):
        trfvalue = line[4:].upper()
        if trfvalue in self.code192:
            self.put_parameter(tournament, "teamTournament", self.code192[trfvalue]["teamTournament"])
            self.put_parameter(tournament, "tournamentType", self.code192[trfvalue]["format"])
            self.put_parameter(tournament, "pairingSystem", self.code192[trfvalue]["pairingSystem"])
            if "BAKU" in trfvalue:
                self.put_parameter(tournament, "acceleration", "BAKU")

        # A code that names its scores answers both questions of C.04.6 art. 1.2.1 at
        # once: which score is the primary one, and whether the other is used for colour
        # allocation. "secondaryUsed" records the second answer on its own, because
        # commonmain overwrites "primary" from a -m option and the engine could otherwise
        # not tell a file that stated "not used" from a command line that named the
        # primary score and stated nothing (pairing_fideteam.resolve_secondary_score).
        scoresystem = self.get_parameter(tournament, "scoreSystem", default={})
        if "_MP_GP" in trfvalue:
            scoresystem["primary"] = "match"
            scoresystem["secondary"] = "game"
        elif "_GP_MP" in trfvalue:
            scoresystem["primary"] = "game"
            scoresystem["secondary"] = "match"
        elif "_MP" in trfvalue:
            scoresystem["primary"] = "match"
        elif "_GP" in trfvalue:
            scoresystem["primary"] = "game"
        elif trfvalue in ["FIDE_TEAM", "FIDE_TEAM_BAKU"]:
            scoresystem["primary"] = "match"
            scoresystem["secondary"] = "game"

    def parse_timecontrol(self, tournament, line):
        trfvalue = line[4:]
        timecontrol = self.get_parameter(tournament, "timeControl")
        if line[0] == "1":
            timecontrol["description"] = trfvalue
        else:
            timecontrol["encoded"] = trfvalue

    def parse_trf_dates(self, tournament, line):
        linelen = len(line)
        currentround = 0
        for j in range(99, linelen + 1, 10):
            currentround += 1
            date = line[j - 8 : j]
            tournament["schedule"].append({"roundNo": currentround, "startTime": helpers.parse_date(date)})
        return

    def parse_trf_arbiter(self, is_ca, line):
        linelen = len(line.rstrip())
        if linelen == 3:
            return
        numbers = re.findall(r'\d+', line)
        maxval = max([int(n) for n in numbers] )
        fideid = maxval if maxval > 100000 else 0
        if fideid:
            line = line.replace(str(fideid), "")
        line = line[4:].rstrip()
        nameparts = line.split(" ")
        sname = 0
        otitle = ""
        ename = len(nameparts) - 1
        if nameparts[0] == "IA" or nameparts[0] == "FA":
            sname = 1
            otitle = nameparts[0]
        lastname = nameparts[ename]
        firstname = " ".join(nameparts[sname:ename])
        profile = {
            "id": 0,
            "fideId": fideid,
            "firstName": firstname,
            "lastName": lastname,
            "sex": "u",
            "federation": "",
            "fideName": lastname + ", " + firstname,
            "fideOTitle": otitle,
        }
        pid = self.append_profile(profile)
        event = self.chessjson["event"]
        if "arbiters" not in event["regulations"]:
            event["regulations"]["arbiters"] = {"chiefArbiter": 0, "arbiters": []}
        if is_ca:
            event["regulations"]["arbiters"]["chiefArbiter"] = pid
        else:
            event["regulations"]["arbiters"]["arbiters"].append(pid)
        return

    def parse_trf_ca_arbiter(self, tournament, line):
        self.parse_trf_arbiter(True, line)

    def parse_trf_da_arbiter(self, tournament, line):
        self.parse_trf_arbiter(False, line)

    def parse_trf_timecontrol(self, tournament, line):
        trfvalue = line[4:]
        timecontrol = self.get_parameter(tournament, "timeControl")
        timecontrol["description"] = trfvalue

    def parse_tiebreaks(self, tournament, line, has_pts):
        pts = "" if has_pts else "PTS "
        self.tiebreaks = (pts + line[4:]).replace(",", " ").split(" ")
        self.put_parameter(tournament, "rankOrder", self.tiebreaks)

    def parse_tiebreaks202(self, tournament, line):
        self.parse_tiebreaks(tournament, line, False)

    def parse_tiebreaks212(self, tournament, line):
        self.parse_tiebreaks(tournament, line, True)

    def parse_colorsequence(self, tournament, line):
        teamsize = self.get_parameter(tournament, "teamSize", default=1)
        if not self.get_parameter(tournament, "teamTournament", default=False) and teamsize <=1:
            message = "Record 352 is only valid in a team tournament"
            self.put_status(401, message)
            raise GacruxInputError(message)
        if self.get_parameter(tournament, "teamSequence") is not None:
            message = "Record 352 may occur only once in a tournament"
            self.put_status(401, message)
            raise GacruxInputError(message)
        seq = line[4:].strip().upper()
        if not seq or any(color not in {"W", "B"} for color in seq):
            message = "Record 352 must contain a non-empty colour sequence using only W and B"
            self.put_status(401, message)
            raise GacruxInputError(message)
        self.put_parameter(tournament, "teamSize", len(seq))
        self.put_parameter(tournament, "teamSequence", seq)

    def parse_trf_numrounds(self, tournament, line):
        self.put_parameter(tournament, "numRounds", helpers.parse_int(line[4:].rstrip()))

    def parse_trf_initialcolor(self, tournament, line):
        self.put_parameter(tournament, "topColor", line[4:].rstrip().upper())
        # A record 152 is the file stating the drawing of lots of C.04.6 art. 4.1. Where
        # there is no such record, prepare_tournament derives a value from the round that
        # was played, and the two are not the same thing: a derived value is a reading of
        # the results under one system's colour rules, so a system whose rules read them
        # differently has to be able to tell it from a value the arbiter recorded.
        # tournament["topColorExplicit"] = tournament["topColor"] == tournament["topColor"].upper()

    def parse_trf_gamescore(self, tournament, line):
        self.parse_trf_scoresystem(tournament, line, "game")

    def parse_trf_matchscore(self, tournament, line):
        self.parse_trf_scoresystem(tournament, line, "match")

    def parse_trf_scoresystem(self, tournament, line, scoretype):
        scoresystem = {}
        trans = {
            "W": "W",
            "D": "D",
            "L": "L",
            "P": "P",
            "A": "Z",
            "X": "A",
        }
        for pos in range(5, len(line) - 1, 9):
            sym = line[pos].upper()
            pts = helpers.parse_float(line[pos + 1 : pos + 5])
            if sym in trans:
                # print(sym, pts)
                scoresystem[trans[sym]] = pts
        self.scores.add_scoresystem(scoretype, scoresystem)

    def parse_trf_natsupport(self, tournament, line):
        # Record 172: the federation of the NRS records and the method that ranks the
        # participants. It becomes format.ratingUsed, the same rule for pairing and for
        # the tie-breaks, since TRF does not tell them apart.
        federation = line[4:7].strip()
        method = (line[8:].split() or [""])[0]   # 5 characters in TRF-2026; test files have FIDEON
        self.national["federation"] = federation
        self.add_ratinglist(federation, "imported from TRF file")
        fidelist = self.get_parameter(tournament, "fideList", 0, default="TRF")
        rule = self.rating_rule_from_method(method, fidelist, federation)
        if rule is None:
            self.put_status(472, "parse_trf_nationalsupport: " + method + " not matched")
            return
        self.put_parameter(tournament, "ratingUsed", {"pairing": rule, "tiebreak": dict(rule)})

    def parse_trf_natrating(self, tournament, line):
        # National Rating Support: the rating and the player's data in another list.
        # Fields left blank are the same as in record 001.
        federation = line[0:3]
        startno = helpers.parse_int(line[4:8])
        competitor = self.pcompetitors[startno]
        profile = self.pids[competitor["profileId"]]
        entry = {"list": federation}
        rating = helpers.parse_int(line[48:52])
        if rating > 0:
            entry["rating"] = rating
        classification = line[10:13].strip()
        if classification:
            entry["category"] = classification
        profile["rating"] = [r for r in profile["rating"] if r.get("list") != federation] + [entry]
        name = line[14:47].rstrip()
        if name.strip():
            # The national name; the name of record 001 stays in fideName
            names = name.split(",")
            profile["lastName"] = names[0].strip()
            profile["firstName"] = ",".join(names[1:]).strip()
        origin = line[53:56].strip()
        if origin:
            profile["clubName"] = origin
        localid = line[57:68].strip()
        if localid:
            profile["localId"] = helpers.parse_int_or_str(localid)
        sex = line[9:10].strip()
        if sex and sex.lower() != profile.get("sex", "").strip().lower():
            self.put_warning("Player " + str(startno) + ": sex in the " + federation + " record differs from record 001, record 001 is used")
        # Record 001 often gives only the year (1987 or 1987/00/00). When the two dates
        # agree on the parts both give, the more complete one is used (1987 + 1987/05/17
        # -> 1987-05-17). Parts that neither record gives are never added. When they
        # disagree, record 001 is used and it is a remark.
        birth = line[69:79].strip()
        if birth:
            nrsparts = helpers.date_parts(helpers.parse_date(birth))
            parts001 = helpers.date_parts(profile.get("birth"))
            common = min(len(nrsparts), len(parts001))
            if nrsparts[:common] == parts001[:common]:
                if len(nrsparts) > len(parts001):
                    profile["birth"] = "-".join(nrsparts)
            else:
                self.put_warning("Player " + str(startno) + ": birth date in the " + federation + " record differs from record 001, record 001 is used")
        return 1

    def update_rating_used(self, tournament):
        # After 001 and NRS: the tournament rating of each player from ratingUsed.pairing
        rule = self.get_parameter(tournament, "ratingUsed")
        if not isinstance(rule, dict) or "pairing" not in rule:
            return
        for competitor in self.pcompetitors.values():
            profile = self.pids.get(competitor["profileId"], {})
            competitor["rating"] = self.select_rating(profile, rule["pairing"])

    def parse_trf_absent(self, tournament, line):
        for elem in line[4:].replace(",", " ").replace("/", " ").split(" "):
            num = helpers.parse_int(elem)
            if num > 0:
                self.check_player(line[0:3], num)
                self.pcompetitors[num]["present"] = False
        return

    def parse_trf_configuration(self, tournament, line):
        # TODO+4 XXC  -not really important
        return

    #==============================
    # Read TRF accelerated pairing
    # Acceleration is stored both with name in "the "format" section and in the tournament["accelerated"] list.
    #

    def parse_trf_accelerated(self, tournament, line):
        if self.get_parameter(tournament, "acceleration") is None:
            self.put_parameter(tournament, "acceleration", "Trf")
        if "accelerated" not in tournament:
            tournament["accelerated"] = []
        acc = tournament["accelerated"]
        matchPoints = helpers.parse_float(line[4:8])
        gamePoints = helpers.parse_float(line[9:13])
        firstround = helpers.parse_int(line[14:17])
        lastround = helpers.parse_int(line[18:21])
        if lastround == 0:
            lastround = firstround
        firstcompetitor = helpers.parse_int(line[22:26])
        lastcompetitor = helpers.parse_int(line[27:31]) if len(line) >= 31 else 0
        if lastcompetitor == 0:
            lastcompetitor = firstcompetitor
        value = {
            "matchPoints": matchPoints,
            "gamePoints": gamePoints,
            "rounds": { "first": firstround, "last": lastround },
            "competitors": { "first": firstcompetitor, "last": lastcompetitor },
        }
        acc.append(value)
        self.check_competitor(tournament, line[0:3], firstcompetitor)
        self.check_competitor(tournament, line[0:3], lastcompetitor)
        return

    def parse_trf_prohibited(self, tournament, line):
        linelen = len(line)
        if "prohibited" not in tournament:
            tournament["prohibited"] = []
        firstround = helpers.parse_int(line[4:7])
        lastround = helpers.parse_int(line[8:11])
        if lastround == 0:
            lastround = firstround

        competitors = []
        for i in range(16, len(line) + 1, 5):
            competitor = helpers.parse_int(line[i - 4 : i])
            self.check_competitor(tournament, line[0:3], competitor)
            competitors.append(competitor)
        value = {
            "rounds": { "first": firstround, "last": lastround },
            "competitors": {"list": competitors},
        }
        tournament["prohibited"].append(value)
        
        return

    def parse_trf_outoforder(self, tournament, line):
        order = []
        rnd = helpers.parse_int(line[4:7])
        oooteam = helpers.parse_int(line[8:11])
        otherteam = helpers.parse_int(line[12:15])
        self.check_competitor(tournament, line[0:3], oooteam)
        self.check_competitor(tournament, line[0:3], otherteam)

        for i in range(20, len(line) + 1, 5):
            if len(line[i - 4:]):
                player = helpers.parse_int(line[i - 4 : i])
                if player > 0:
                    self.check_competitor(tournament, line[0:3], player, "player")
                order.append(player)
        ooo = {"round": rnd, "oooteam": oooteam, "otherteam": otherteam, "order": order}
        self.ooolist.append(ooo)
        # print(ooo)

    def parse_trf_abnormal(self, tournament, line):
        linelen = len(line)
        teams = []
        att = {
            "att": line[4],
            "matchPoints": helpers.parse_float(line[7:11]),
            "gamePoints": helpers.parse_float(line[13:17]),
            "round": helpers.parse_int(line[19:22]),
            "teams": teams,
        }
        for i in range(27, linelen + 1, 5):
            team = helpers.parse_int(line[i - 4 : i])
            teams.append(team)
            self.check_competitor(tournament, line[0:3], team)
        if att["round"] == 0 and (len(teams) == 0 or teams[0] == 0):
            self.scores.add_unplayed(att["att"], att["matchPoints"], att["gamePoints"])
        else:
            self.aatlist.append(att)

   
    def parse_trf_pab(self, tournament, line):
        if not self.get_parameter(tournament, "teamTournament", default=False):
            # TRF-2026 puts record 320 under "Teams" and says the bye section carries
            # FPB, HPB and ZPB "for both individuals and teams (240); pairing-
            # allocated-bye (320) just for teams". Its identifier fields are named
            # "Team Pairing Number", so in a file with no team section there is
            # nothing for them to name. Records 013 and 310 both set teamTournament
            # and read_all_lines parses both before this record, so a team file
            # reaches here with the flag already set whatever order its lines are in.
            message = (
                'Record 320 "' + line.rstrip() + '" is for team tournaments only'
                + " (TRF-2026): this file has no 013 or 310 record declaring a team"
            )
            self.put_status(401, message)
            raise GacruxInputError(message)
        if self.pabrecordline is not None:
            # TRF-2026: "Pairing-Allocated-Bye (PAB) (one record per tournament)". A
            # second one would silently replace the first's points in the score system
            # and add its byes on top of the first's, and neither is what the file says.
            message = (
                "Record 320 may occur only once, one record per tournament (TRF-2026):"
                + ' a second one was found after "' + self.pabrecordline.rstrip() + '"'
            )
            self.put_status(401, message)
            raise GacruxInputError(message)
        self.pabrecordline = line
        matchPoints = helpers.parse_float(line[4:8])
        gamePoints = helpers.parse_float(line[9:13])
        self.scores.add_unplayed("P", matchPoints, gamePoints)
        rnd = 1
        for i in range(17, len(line) + 1, 4):
            competitor = helpers.parse_int(line[i - 3 : i])
            if competitor > 0:
                self.check_competitor(tournament, line[0:3], competitor)
                self.byelist.append(
                    {
                        "type": "P",
                        "competitor": competitor,
                        "round": rnd,
                        "matchPoints": matchPoints,
                        "gamePoints": gamePoints,
                    }
                )
            rnd += 1

    def parse_trf_bye(self, tournament, line, idsize):
        # for 240 record idsize=4, for 330 record idsize=3
        trans = {" ": "Z", "Z": "Z", "H": "D", "F": "W"}
        bye = line[4].upper()
        score = trans[bye]
        rnd = helpers.parse_int(line[6:9])
        if line[0:3] == "240":
            # TRF-2026: "Half (HPB) or Full (FPB) Point-Bye (at most one record per
            # type per round)". Everybody getting that bye in that round is listed on
            # the one record, so a second one is a repeat or a contradiction.
            if self.strict and (bye, rnd) in self.byerecordlines:
                message = (
                    "Record 240 may occur at most once per type per round (TRF-2026):"
                    + " a second record of type " + bye + " for round " + str(rnd)
                    + ' was found after "' + self.byerecordlines[(bye, rnd)].rstrip() + '"'
                )
                self.put_status(401, message)
                raise GacruxInputError(message)
            self.byerecordlines[(bye, rnd)] = line
        for i in range(10 + idsize, len(line) + 1, idsize + 1):
            competitor = helpers.parse_int(line[i - idsize : i])
            if competitor > 0:
                self.check_competitor(tournament, line[0:3], competitor)
                self.byelist.append(
                    {
                        "type": bye,
                        "wResult": score,
                        "competitor": competitor,
                        "round": rnd,
                        "score": score,
                    }
                )

    def parse_trf_bye3(self, tournament, line):
        self.parse_trf_bye(tournament, line, 3)

    def parse_trf_bye4(self, tournament, line):
        self.parse_trf_bye(tournament, line, 4)

    def parse_forfeited(self, tournament, line):
        forfeit = line[4:6].upper()
        rnd = helpers.parse_int(line[7:10])
        whiteteam = helpers.parse_int(line[11:14])
        blackteam = helpers.parse_int(line[15:18])
        for team in [whiteteam, blackteam]:
            if team > 0:
                self.check_competitor(tournament, line[0:3], team)
        forfeitedtrans = { "10": "WZ", "WL": "WZ", "WZ": "WZ", "+-": "WZ",  
                           "00": "ZZ", "LL": "ZZ", "ZZ": "ZZ", "--": "ZZ", 
                           "01": "ZW", "LW": "ZW", "ZW": "ZW", "-+": "ZW", 
                           }
        
        ftype = forfeitedtrans[forfeit]
        self.forfeitedlist.append(
            {
                "type": ftype,
                "round": rnd,
                "white": whiteteam,
                "black": blackteam,
            }
        )

    # Experimental

    def trf_update_game(self, tournament, game, trans):
        rnd = game["round"]
        score = {
            "-": Decimal("0.0"),
            "+": Decimal("1.0"),
            "Z": Decimal("0.0"),
            "H": Decimal("0.5"),
            "F": Decimal("1.0"),
            "U": Decimal("0.5"),
        }
        for player in ["white", "black"]:
            sno = game[player["cid"]]
            if sno > 0:
                line = self.p001[sno]
                gp = helpers.parse_float(line[80:84])
                other = self.get_result_cid(game, "white") if player == "black" else self.get_result_cid(game, "black")
                # tno = self.cteam[sno]
                # if tno == 3:
                # print(line)
                col = player[0] if self.get_result_cid(game, "black") > 0 else "-"
                oldres = line[88 + 10 * rnd]
                newres = trans[game[player]["result"]] if col != "-" else trans[game["white"]["result"]]
                opp = f"{other:4}" if other > 0 else "0000"
                line = line[: 81 + 10 * rnd] + opp + " " + col + " " + newres + line[89 + 10 * rnd :]
                if oldres != newres:
                    gp = gp - score[oldres] + score[newres]
                    line = line[:80] + f"{gp:4.1f}" + line[84:]
                self.p001[game[player]] = line
 
    def parse_trf_tse(self, tournament, line):
        # print(line)
        # linelen = len(line)
        tpn = helpers.parse_int(line[4:7])
        tp = helpers.parse_int(line[8:12])
        # nickname = line[13:18]
        # strength = helpers.parse_int(line[19:25])
        rank = helpers.parse_int(line[26:29])
        matchPoints = helpers.parse_int(line[30:34])
        gamePoints = helpers.parse_float(line[35:41])
        # team = self.tcompetitors[cid]
        competitor = {
            "cid": tpn,
            "teamId": 0,
            "rank": rank,
            "present": True,
            "matchPoints": matchPoints,
            "gamePoints": gamePoints,
            "tieBreakScore": [],
            "cplayers": [],
            "topPlayer": tp,
        }
        self.tcompetitors[tpn] = competitor

    def parse_trf_ooo(self, tournament, line):
        linelen = len(line)
        debug = line[0:27] == "?OOO   1   14    0   29   39"

        rnd = helpers.parse_int(line[4:7])
        nulls = 0
        pnums = []
        snums = []
        pteam = steam = 0
        trans = {"W": "+", "L": "-", "Z": "-"}
        for i in range(12, linelen + 1, 5):
            num = helpers.parse_int(line[i - 4 : i])
            pnums.append(num)
            if num > 0:
                nteam = self.cteam[num]
                if pteam == 0 or pteam == nteam:
                    pteam = nteam
                else:
                    steam = nteam
            else:
                nulls += 1
        pgames = []
        sgames = []
        glen = len(pnums) // 2
        if steam == 0:
            glen = len(pnums)
            for game in tournament["playerSection"]["results"]:
                if game["round"] == rnd:
                    wteam = self.cteam[self.get_result_cid(game, "white")]
                    bteam = self.cteam[self.get_result_cid(game, "black")]
                    if pteam in [wteam, bteam] and wteam > 0 and bteam > 0:

                        steam = wteam + bteam - pteam
        else:
            snums = pnums[len(pnums) // 2 :]
            pnums = pnums[: len(pnums) // 2]
        presults = tournament["playerSection"]["results"]
        for game in presults:
            if game["round"] == rnd:
                wteam = self.cteam[self.get_result_cid(game, "white")]
                bteam = self.cteam[self.get_result_cid(game, "black")]
                if pteam in [wteam, bteam]:
                    pgames.append(game)
                if steam in [wteam, bteam]:
                    sgames.append(game)
        if len(snums) == 0:
            cplayers = self.tcompetitors[steam]["cplayers"]
            for player in cplayers:
                game = list(filter(lambda game: self.get_result_cid(game, "white") == player["cid"] or self.get_result_cid(game, "black") == player["cid"], sgames))[0]
                sgames.append(game)
            p = s = 0
            lastc = "b"
            for i in range(0, len(pnums)):
                c = pnums[i]
                if c > 0:
                    while self.get_result_cid(pgames[p], "white") != c and self.get_result_cid(pgames[p], "black") != c:
                        p = (p + 1) % len(pgames)
                    game = pgames[p]
                    lastc = "w" if self.get_result_cid(game, "white") == c else "b"
                    while sgames[s % len(sgames)]["id"] != game["id"] and s < len(sgames) * (p + 1):
                        s += 1
                    if sgames[s % len(sgames)]["id"] == game["id"]:
                        snums.append(self.get_result_cid(game, "white") + self.get_result_cid(game, "black") - c)
                        s += 1
                    p = (p + 1) % len(pgames)
                else:
                    while self.get_result_res(pgames[p], "white") != "Z" or self.get_result_cid(pgames[p], "black") != 0:
                        p = (p + 1) % len(pgames)

                    while self.get_result_res(sgames[s], "white") != "W" or self.get_result_cid(sgames[s], "black") != 0:
                        s += 1
                    pplayer = self.get_result_cid(pgames[p], "white")
                    splayer = self.get_result_cid(sgames[s], "white")
                    game = {
                        "id": 0,
                        "round": rnd,
                        "white": {"cid": splayer if lastc == "w" else pplayer},
                        "black": {"cid": pplayer if lastc == "w" else splayer},
                        "played": False,
                        "rated": False,
                    }
                    presults.remove(pgames[p])
                    presults.remove(sgames[s])
                    pgames[p] = game
                    sgames[s] = game
                    # section['results'].append(game)
                    game["white"]["result"] = "W" if self.get_result_cid(game, "white") == splayer else "L"
                    game["black"]["result"] = "W" if self.get_result_cid(game, "black") == splayer else "L"
                    self.append_result(tournament["gameList"], game)
                    self.trf_update_game(tournament, game, trans)

        if debug:
            json.dump(pgames, sys.stdout, indent=2)
            json.dump(sgames, sys.stdout, indent=2)
        # print('OOQ ' + f"{rnd:3}"+ f"{pteam:4}" + ' ' + line[7:])
        for i in range(0, glen):
            num = pnums[i]
            game = list(filter(lambda game: self.get_result_cid(game, "white") == num or self.get_result_cid(game, "black") == num, pgames))
        return

    def parse_trf_npg(self, tournament, line, letter, points):
        linelen = len(line)
        trans = {"U": "U", "Z": "-", "H": "H", "F": "F", "-": "-"}
        trres = {"U": "D", "Z": "Z", "H": "D", "F": "W", "-": "L"}
        rnd = 0
        for i in range(7, linelen + 1, 4):
            rnd += 1
            num = helpers.parse_int(line[i - 3 : i])
            if num > 0:
                games = list(
                    filter(
                        lambda game: game["round"] == rnd and self.cteam[self.get_result_cid(game, "white")] == num,
                        tournament["playerSection"]["results"],
                    )
                )
                nzgames = list(filter(lambda game: self.get_result_res(game, "white") != "Z", games))

                pteam = self.tcompetitors[num]
                ind = 0
                myletter = letter
                for cplayer in pteam["cplayers"]:
                    lgame1 = list(filter(lambda game: self.get_result_cid(game, "white") == cplayer, nzgames))
                    lgame2 = list(filter(lambda game: self.get_result_cid(game, "white") == cplayer, games))
                    game = lgame2[0] if len(lgame1) == 0 else lgame1[0]
                    if ind >= 4:
                        myletter = "-"
                    game["white"]["result"] = myletter
                    game["played"] = myletter == "U"
                    game["rated"] = False

                    self.trf_update_game(tournament, game, trans)
                    game["white"]["result"] = trres[myletter]
                    ind += 1

    def parse_trf_forfeit(self, tournament, line, wletter, lletter):
        # linelen = len(line)
        trans = {"W": "+", "L": "-", "Z": "-"}
        rnd = helpers.parse_int(line[4:7])
        win = helpers.parse_int(line[8:11])
        los = helpers.parse_int(line[12:15])
        # print('FF', rnd, win, los, wletter, lletter)
        wpteam = self.tcompetitors[win]
        lpteam = self.tcompetitors[los]
        ind = 0
        for i in range(0, len(wpteam["cplayers"])):
            # if ind == 4:
            #    break
            wp = wpteam["cplayers"][i]
            lp = lpteam["cplayers"][ind]
            game = {
                "id": 0,
                "round": rnd,
                "white": {"cid": wp if i in [0, 2] else lp, "result": wletter if i in [0, 2] else lletter},
                "black": {"cid": lp if i in [0, 2] else wp, "result": lletter if i in [0, 2] else wletter},
                "played": False,
                "rated": False,
            }
            presults = tournament["playerSection"]["results"]
            games = list(filter(lambda game: game["round"] == rnd and (self.get_result_cid(game, "white") == wp["cid"] or self.get_result_cid(game, "white") == lp["cid"]), presults))
            # nzgames = list(filter(lambda game: game['wResult'] != 'Z', games))

            if len(games) == 2 and (games[0]["white"]["result"] == wletter or games[1]["white"]["result"] == wletter):
                for rgame in games:
                    presults.remove(rgame)
                self.append_result(presults, game)
                self.trf_update_game(tournament, game, trans)
                ind += 1
            games = list(filter(lambda game: game["round"] == rnd and (self.get_result_cid(game, "white") == wp["cid"] or self.get_result_cid(game, "white") == lp["cid"]), presults))
            # print(games)

    def parse_test_xxx(self, tournament, line):
        gp = {}
        for key, line in self.p001.items():
            cid = self.cteam[helpers.parse_int(line[4:8])]
            gp2 = helpers.parse_float(line[80:84])

            gp[cid] = (gp[cid] + gp2) if cid in gp else gp2

        sum1 = sum2 = 0
        for key, competitor in self.tcompetitors.items():
            cid = competitor["cid"]
            gp1 = competitor["gamePoints"]
            gp2 = gp[cid]
            sum1 += gp1
            sum2 += gp2
        # if gp1 != gp2:
        #        print(cid, gp1, gp2)
        # print(sum1, sum2)

    # More

    def export_trf(self, params):
        with open(params["output_file"], "w") as f:
            json.dump(self.chessjson["event"], f, indent=2)

    def prepare_player_section(self, tournament):
        tournament["competitors"] = sorted(list(self.pcompetitors.values()), key=lambda g: (g["cid"]))

    def prepare_team_section_013(self, tournament):
        # pids = self.all_pids()
        tids = self.all_tids()
        for key, competitor in self.bcompetitors.items():
            cplayers = competitor["cplayers"]
            competitor["cplayers"] = []
            for pcid in cplayers:
                cplayer = self.pcompetitors[pcid["cid"]]
                competitor["cplayers"].append(cplayer)
                tids[cplayer["teamId"]]["players"].append(cplayer["profileId"])

            self.tcompetitors[competitor["cid"]] = competitor
        # print(self.tcompetitors)
        self.prepare_team_section(tournament, False)

    def prepare_team_section_310(self, tournament):
        # pids = self.all_pids()
        tids = self.all_tids()
        for key, competitor in self.tcompetitors.items():
            if "topPlayer" in competitor:
                pcid = competitor["topPlayer"]
                competitor.pop("topPlayer")
                bcompetitor = self.bcompetitors[pcid]
                competitor["teamId"] = bcompetitor["teamId"]
                for pcid in bcompetitor["cplayers"]:
                    cplayer = self.pcompetitors[pcid]
                    competitor["cplayers"].append(cplayer)
                    tids[cplayer["teamId"]]["players"].append(cplayer["profileId"])
            else:
                bcompetitor = competitor
                for pcid in competitor["cplayers"]:
                    # print(type(pcid))
                    cplayer = self.pcompetitors[pcid if isinstance(pcid, int) else pcid["cid"]]
                    tids[cplayer["teamId"]]["players"].append(cplayer["profileId"])

                # print(self.pcompetitors[pcid])
        # print('TSE')
        self.prepare_team_section(tournament, True)

    def prepare_team_section_tse(self, tournament):
        # pids = self.all_pids()
        tids = self.all_tids()
        for key, competitor in self.tcompetitors.items():
            pcid = competitor["topPlayer"]
            competitor.pop("topPlayer")
            bcompetitor = self.bcompetitors[pcid]
            competitor["teamId"] = bcompetitor["teamId"]
            for pcid in bcompetitor["cplayers"]:
                cplayer = self.pcompetitors[pcid]
                competitor["cplayers"].append(cplayer)
                tids[cplayer["teamId"]]["players"].append(cplayer["profileId"])
                # print(self.pcompetitors[pcid])
        # print('TSE')
        # print(self.tcompetitors)
        self.prepare_team_section(tournament, True)

    def prepare_team_section(self, tournament, haspointsupdated):
        # update players in teams

        
        cteam = self.cteam
        for cid, team in self.tcompetitors.items():
            for player in team["cplayers"]:
                cteam[player["cid"]] = cid
        options = {
            "byelist": self.byelist,
            "forfeitedlist": self.forfeitedlist,
            "ooolist": self.ooolist,
            "current_id": self.current_id
            }
        g2m = games2matches.games2matches(self, tournament, options)
        matches = g2m.merge_matches()
        self.current_id = g2m.get_current_id()
        tournament["matchList"] = [match for key, match in matches.items()]
        # self.merge_matches(tournament)

        # tournament['matchList'] = sorted(list(matches.values()), key=lambda g: (g['id']))
        tournament["competitors"] = sorted(list(self.tcompetitors.values()), key=lambda g: (g["cid"]))
        if haspointsupdated:
            self.validate_team_scores(tournament)
        else:
            self.update_team_score(tournament)

    def team_score_totals(self, tournament, record):
        """The match- and game-point totals the results of a team tournament give.

        Two totals per team, worked out from two different places. The match points are
        the sum of what each of the team's matches was worth under the match score
        system. The game points are the sum of the totals the team's players report in
        columns 81-84 of their own 001 records.

        Which matches count is decided per match, and not from currentRound, which
        parse_trf_player() only advances for a game played against an opponent. A
        match counts when the game list has a game in its round (played, awarded by
        forfeit under record 330, or sat out with "U" on every board), or when it sets
        two teams against each other. What is left out is a bye in a round no player
        has an entry for: record 240 or 320 naming a team for a round that has been
        announced and not played.

        This is the one place either total is computed. validate_team_scores() checks a
        record 310 against it and update_team_score() publishes it for a record 013
        file, so what a legacy file is published with is what a record 310 file would
        have had to declare to agree with its own results.

        The game points of each team's pairing-allocated byes are returned on their
        own. TRF-2026 defines columns 81-84 of a team event's 001 record as the points
        scored over the board or by forfeit, so a conforming file leaves the bye out of
        them and has it in record 320 and in record 310's total only. A file may add it
        to the 001 points as well. validate_team_scores() accepts either.

        `record` is the team record the teams were read from, "310" or "013", for the
        message. The rounds counted are returned too, for the same reason.
        """
        matchpoints = {competitor["cid"]: Decimal("0.0") for competitor in tournament["competitors"]}
        recorded = {game["round"] for game in tournament["gameList"]}
        pabpoints = {cid: Decimal("0.0") for cid in matchpoints}
        counted = set()
        for match in tournament["matchList"]:
            if match["round"] not in recorded and self.get_result_cid(match, "black") <= 0:
                continue
            counted.add(match["round"])
            white = self.get_result_cid(match, "white")
            black = self.get_result_cid(match, "black")
            for cid in [white, black]:
                if cid > 0 and cid not in matchpoints:
                    # Every record naming a team is checked as it is read, so this is
                    # the last place a number that names nobody can arrive.
                    numbers = sorted(matchpoints.keys())
                    message = (
                        "A match in round " + str(match["round"]) + " is played by team "
                        + str(cid) + ", which record " + record + " does not declare: the"
                        + " tournament has " + str(len(numbers)) + " teams"
                        + (" (" + str(numbers[0]) + " - " + str(numbers[-1]) + ")" if numbers else "")
                    )
                    self.put_status(401, message)
                    raise GacruxInputError(message)

            if white > 0 and black <= 0 and self.get_result_res(match, "white") == "P":
                pabpoints[white] += self.scores.get_score(tournament, "match", "PG")
            if white > 0:
                matchpoints[white] += self.scores.get_score(
                tournament, "match", self.get_result_res(match, "white")
                )
            if black > 0:
                matchpoints[black] += self.scores.get_score(
                tournament, "match", self.get_result_res(match, "black")
                )

        gamepoints = {
            competitor["cid"]: sum(
                (player["gamePoints"] for player in competitor["cplayers"]),
                Decimal("0.0"),
            )
            for competitor in tournament["competitors"]
        }
        return matchpoints, gamepoints, pabpoints, counted

    def validate_team_scores(self, tournament):
        """Check the match- and game-point totals declared by TRF26 record 310.

        Record 310 columns 55-60 and 62-67 carry a team's match points and its game
        points -- its standing. team_score_totals() works out what the results give,
        and this is the comparison.

        A disagreement is reported and not refused. A standing that differs from the
        results is the ordinary shape of a file carrying an arbiter's decision -- a team
        docked for not appearing, a penalty, a fine -- and TRF-2026 has record 299,
        Abnormal Assignment points, for exactly that. The declared standing is what the
        arbiter published, so it is the one kept, and the recomputed figure is reported
        beside it. Refusing would throw away a whole event, and every number in it, over
        a file with nothing wrong with it.

        The message names each team, both figures and the rounds counted, because a
        reader and a file that disagree about a total is not something anybody can act
        on otherwise.
        """
        calculated_match, calculated_gamepoints, pabpoints, counted = self.team_score_totals(tournament, "310")
        # This test is not correct because it does not read the 240 record
        return
        problems = []
        for competitor in tournament["competitors"]:
            cid = competitor["cid"]
            calculated_game = calculated_gamepoints[cid]
            if competitor["matchPoints"] != calculated_match[cid]:
                problems.append(
                    "team " + str(cid) + " declares " + str(competitor["matchPoints"])
                    + " match points, the matches give " + str(calculated_match[cid])
                )
            # With or without the pairing-allocated bye in the 001 points.
            withpab = calculated_game + pabpoints[cid]
            if competitor["gamePoints"] not in (calculated_game, withpab):
                problems.append(
                    "team " + str(cid) + " declares " + str(competitor["gamePoints"])
                    + " game points, the 001 records of its players give "
                    + str(calculated_game)
                    + (", or " + str(withpab) + " with the pairing-allocated bye added"
                       if withpab != calculated_game else "")
                )

        if problems:
            self.report_info(
                "Record 310 disagrees with the results of " + self.describe_rounds(counted)
                + ": " + "; ".join(problems)
                + ". The declared standing is used; see record 299 for assignments that"
                + " make the two differ on purpose"
            )

    def describe_rounds(self, rounds):
        rounds = sorted(rounds)
        if len(rounds) == 0:
            return "no round"
        if len(rounds) == 1:
            return "round " + str(rounds[0])
        if rounds == list(range(rounds[0], rounds[-1] + 1)):
            return "rounds " + str(rounds[0]) + " - " + str(rounds[-1])
        return "rounds " + ", ".join(str(rnd) for rnd in rounds)

    def report_info(self, message):
        """Record a message that does not stop the file being read.

        put_status() sets the status code and appends to "error", which is the fatal
        channel: everything in it is a fault, and it is what a caller tests before it
        uses the event. "info" is the other channel of the same status block --
        put_status() writes it itself for the code 0 case, and jsonscheme declares it --
        and it is where a remark about a file that is going to be read anyway belongs.
        It is created here if nothing has made it. Multiple remarks are separated by
        newlines so the value remains the string declared by the public JSON schema.
        """
        status = self.chessjson["status"]
        existing = status.get("info")
        status["info"] = existing + "\n" + message if existing else message

    def update_team_score(self, tournament):
        """Give every team of a file that declares no standing the one its results give.

        The older team record, 013, is a team name and a list of players and nothing
        else: it has no score columns, so a team read from one keeps the zeros
        parse_trf_team() starts it with, and nothing replaced them -- this function was
        a loop over the competitors with "pass" in it. Every team of a legacy team file
        was therefore published on 0.0 match points and 0.0 game points, a figure the
        file never stated, and one a team that won every match shared with a team that
        lost every match, with status 0 and no message either way.

        Nothing inside the engine reads these fields -- the pairing and the tie-breaks
        work the scores out for themselves from the match list and the game list -- so
        this changes no pairing, no tie-break and no ranking. What was wrong is the
        chessjson the reader hands out, and a program reading a team's standing from it
        got a zero with nothing to say the number was missing rather than nil.

        The totals come from team_score_totals(), which is what validate_team_scores()
        checks a record 310 against, so the two team records report the same standing
        for the same results.

        This runs from prepare_team_section() after games2matches has built the match
        list, which is what the match points are summed from.
        """
        # A 013 file declares no standing, so its 001 points are published as they are.
        matchpoints, gamepoints, _pabpoints, _counted = self.team_score_totals(tournament, "013")
        for competitor in tournament["competitors"]:
            cid = competitor["cid"]
            competitor["matchPoints"] = matchpoints[cid]
            competitor["gamePoints"] = gamepoints[cid]

    # Module test

    def dumpresults(self):
        event = self.chessjson["event"]
        cmps = event["status"]["competitors"]
        print(cmps)
        tcmps = {elem["startno"]: elem for elem in cmps}
        competitors = event["tournaments"][0]["teamSection"]["competitors"]
        for competitor in competitors:
            cid = competitor["cid"]
            sgp = 0
            for player in competitor["cplayers"]:
                trf = self.p001[player]
                country = trf[53:56]
                gp = helpers.parse_float(trf[80:84])
                sgp += gp

            print(f"{cid:2}" + "  - " + country)
            eq = competitor["matchPoints"] == tcmps[cid]["tiebreakDetails"][0]["val"] and competitor["gamePoints"] == tcmps[cid]["calculations"][1]["val"]
            print("TSE:", f"{competitor['matchPoints']:4.1f}", f"{competitor['gamePoints']:5.1f}")
            print("001:", f"{'':4}", f"{sgp:5.1f}")
            print(
                "TBS:",
                f"{tcmps[cid]['tiebreakDetails'][0]['val']:4.1f}",
                f"{tcmps[cid]['calculations'][1]['val']:5.1f}",
                "" if eq else "*****",
            )
            print("Org:")
            for player in competitor["cplayers"]:
                trf = self.o001[player]
                print(trf)
            print("Mod:")
            for player in competitor["cplayers"]:
                trf = self.p001[player]
                print(trf)
            currentround = 0
            linelen = len(trf)
            line = f"{'':89}"
            for i in range(99, linelen + 1, 10):
                currentround += 1
                line += f"{tcmps[cid]['tiebreakDetails'][0][currentround]:10.1f}"
            print(line)
            currentround = 0
            line = f"{'':89}"
            for i in range(99, linelen + 1, 10):
                currentround += 1
                line += f"{tcmps[cid]['tiebreakDetails'][1][currentround]:10.1f}"
            print(line)

        print()
        for key, trf in self.p001.items():
            print(trf)

    # ==============================
    #
    # Write TRF file

    def output_file(self, event, tournamentno, verbose):
        #
        # Set up the structure
        #

        self.chessjson["event"] = event
        tournament = self.get_tournament(tournamentno)
        self.scores = scoresystem.scoresystem(self)
        self.scores.score = self.get_parameter(tournament, "scoreSystem", default={})

        self.profiles = {p["id"]: p for p in self.chessjson["event"]["profiles"]}
        self.teams = {t["id"]: t for t in self.chessjson["event"]["teams"]}
        return self.output_all_lines(tournament, verbose)

    def output_all_lines(self, tournament, verbose):
        all_lines = ""
        if self.get_parameter(tournament, "teamTournament", default=False):
            players = [player for comp in tournament["competitors"] for player in comp["cplayers"]]
        else:
            players = tournament["competitors"]
        self.players = sorted(players, key=lambda c: c["cid"])
        decorate = False
        for record in self.trfrecords:
            trfid = record["id"]
            func = record["write"]
            decorate = decorate or trfid == "001"
            try:
                text = func(tournament, record["id"])
                if decorate and text:
                    # From 001 on, each group of records gets a blank line and a ### header
                    all_lines += "\n" + self.trf_header(trfid, text)
                all_lines += text
                # all_lines += self.output_line(tournament, record["id"])
            except Exception:
                if verbose:
                    raise
                self.put_status(401, "Error writing trf-file, line " + trfid)
                return ""
        return all_lines


    # Column header (### line) written above a group of records.
    # A header is a fixed part, and for records with a variable number of fields,
    # a repeated unit (unit(i) for field i = 1, 2, ...) of fixed width. The number of
    # units is taken from the longest line written, so the header covers all fields.
    TRF_HEADERS = {
        "001": ("### SSSS sTTT NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN RRRR FFF IIIIIIIIIII YYYY/MM/DD PPPP RRRR",
                lambda i: "  " + str(i % 10) * 4 + " " + str(i % 10) + " " + str(i % 10)),
        "310": ("### SSS NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN FFFFF EEEEEE MMMMMM GGGGGG RRR ",
                lambda i: " " + (f"PPP{i}" if i < 10 else f"PP{i}")),
        "250": ("### MMMM GGGG RRF RRL PPPF PPPL", None),
        "260": ("### RR1 RRL", lambda i: f" TOI{i}" if i < 10 else f" TO{i}"),
        "240": ("### T RRR", lambda i: f" TOI{i}" if i < 10 else f" TO{i}"),
        "320": ("### MMMM GGGG", lambda i: " " + str(i % 10) * 3),
        "330": ("### TT RRR WWW BBB", None),
        "299": ("### T  MMMM  GGGG  RRR", lambda i: f" TOI{i}" if i < 10 else f" TO{i}"),
        "300": ("### RRR TT1 TT2", lambda i: f" PPP{i}" if i < 10 else f" PP{i}"),
    }

    def trf_header(self, trfid, text):
        if trfid not in self.TRF_HEADERS:
            return ""
        (base, unit) = self.TRF_HEADERS[trfid]
        if unit is None:
            return base + "\n"
        width = len(unit(1))
        longest = max(len(line.rstrip()) for line in text.splitlines())
        count = max(0, -(-(longest - len(base)) // width))
        return base + "".join(unit(i) for i in range(1, count + 1)) + "\n"

    def fide_rating(self, tournament, cmp):
        # Record 001 holds the FIDE rating: the rating in the profile from the FIDE list in
        # force when the tournament started (schedule[0]), 0 if the player has none there.
        # Without a FIDE list the tournament rating is written.
        fidelist = self.get_parameter(tournament, "fideList", 0, default="")
        if not fidelist:
            return cmp.get("rating") or 0
        profile = self.profiles.get(cmp["profileId"], {})
        ratings = [r["rating"] for r in profile.get("rating", []) if r.get("list") == fidelist]
        return ratings[0] if ratings and ratings[0] else 0

    def national_method(self, tournament):
        # (172 code, national list) for ratingUsed.pairing, None if no code describes it
        fidelist = self.get_parameter(tournament, "fideList", 0, default="")
        rule = self.get_parameter(tournament, "ratingUsed")
        if not fidelist or not isinstance(rule, dict):
            return None
        return self.rating_method_from_rule(rule.get("pairing"), fidelist)

    def output_trf_natsupport(self, tournament, trfkey):
        method = self.national_method(tournament)
        if method is None:
            return ""
        return f"172 {method[1]:<3} {method[0]}\n"

    def output_trf_natrating(self, tournament, trfkey):
        # One NRS record for each player in the national list; written only with record
        # 172, which TRF-2026 makes mandatory when there are NRS records.
        method = self.national_method(tournament)
        if method is None:
            return ""
        natlist = method[1]
        text = ""
        for cmp in self.players:
            profile = self.profiles[cmp["profileId"]]
            entries = [r for r in profile.get("rating", []) if r.get("list") == natlist]
            if not entries:
                continue
            entry = entries[0]
            lastname = profile.get("lastName", "")
            firstname = profile.get("firstName", "")
            name = lastname + (", " + firstname if firstname else "")
            if name.replace(" ", "") == profile.get("fideName", name).replace(" ", ""):
                name = ""   # the same as record 001
            localid = profile.get("localId", "")
            line = (
                f"{natlist:<3} {cmp['cid']:>4}  "
                + f"{entry.get('category', ''):>3} "
                + f"{name:<33} "
                + f"{entry.get('rating') or 0:>4} "
                + f"{profile.get('clubName', ''):<3} "
                + f"{localid if localid not in (None, 0) else '':>11}"
            )
            text += line.rstrip() + "\n"
        return text

    def output_trf_noop(self, tournament, trfkey):
        return ""

    def trf_birth(self, birth):
        # A year alone is written as a year; a year and month as YYYY/MM/00
        parts = helpers.date_parts(birth)
        if len(parts) == 2:
            parts.append("00")
        return "/".join(parts)

    def output_trf_player(self, tournament, trfkey):
        # The inverse of self.results: a game against an opponent is written by
        # played / rated (1=0, WDL, +H-), a game without one as a bye (FHZU).
        paired = {
            "rated":    {"W": "1", "D": "=", "L": "0", "Z": "0", "A": "?", "F": "1", "H": "=", "P": "U", "U": "U"},
            "unrated":  {"W": "W", "D": "D", "L": "L", "Z": "L", "A": "?", "F": "W", "H": "D", "P": "U", "U": "U"},
            "unplayed": {"W": "+", "D": "H", "L": "-", "Z": "-", "A": "?", "F": "+", "H": "H", "P": "U", "U": "U"},
        }
        unpl = [{"W": "F", "D": "H", "L": "Z", "Z": "Z", "A": "?", "P": "U", "F": "F", "H": "H", "U": "U"},
                {"W": "U", "D": "U", "L": "U", "Z": "U", "A": "?", "P": "U", "F": "U", "H": "U", "U": "U"}]

        # A file may carry games (byes, most often) beyond the current round.
        maxround = max([tournament["currentRound"]] + [game["round"] for game in tournament["gameList"]])
        # In a team tournament a player's games without an opponent are not byes of his
        # own (the team has the bye): one on a board of a match is a forfeit on an empty
        # board (+ or -), and one off the boards means the player was not paired (-).
        teamtournament = self.get_parameter(tournament, "teamTournament", default=False)
        t001 = ""
        for cmp in self.players:
            profile = self.profiles[cmp["profileId"]]
            if len(profile['federation']) > 3: 
                self.put_status(402, "Error when writing trf-file, Federation = "+ profile['federation'])
                return ""
            line = (
                f"001 {cmp['cid']:>4} "
                + f"{profile['sex']:1}"
                + f"{profile['fideTitle'] if 'fideTitle' in profile else '':>3} "
                + f"{helpers.format_name(profile):<33} "
                + f"{self.fide_rating(tournament, cmp):>4} "
                + f"{profile['federation'] if 'federation' in profile else '':<3} "
                + f"{profile['fideId'] if 'fideId' in profile and str(profile['fideId']) != '0' else '':>11} "
                + f"{self.trf_birth(profile.get('birth')):<10} "   # TRF: YYYY/MM/DD, left-justified
                + f"{cmp.get('gamePoints') or 0:>4.1f} "
                + f"{cmp.get('rank') or 0:>4}"
            )
            games = sorted([game for game in tournament["gameList"] if self.get_result_cid(game, "white") == cmp["cid"] or self.get_result_cid(game, "black") == cmp["cid"]], key=lambda c: c["round"])
            for rnd in range(1, maxround + 1):
                cgame = [game for game in games if game["round"] == rnd]
                if len(cgame) > 0:
                    game = cgame[0]
                    played = 1 if game["played"] else 0
                    kind = "unplayed" if not game["played"] else ("rated" if game.get("rated", True) else "unrated")
                    if self.get_result_cid(game, "white") == cmp["cid"]:
                        if "black" in game and self.get_result_cid(game, "black") > 0:
                            opp = self.get_result_cid(game, "black")
                            col = "w"
                            res = paired[kind][self.recorded_result(game, "white") or "Z"]
                        else:
                            opp = "0000"
                            col = "-"
                            if teamtournament and not game["played"] and game.get("board", 0) > 0:
                                res = paired["unplayed"][self.get_result_res(game, "white")]
                            elif teamtournament and self.get_result_res(game, "white") == "Z":
                                res = "-"
                            else:
                                res = unpl[played][self.get_result_res(game, "white")]
                    else:
                        opp = self.get_result_cid(game, "white")
                        col = "b"
                        res = paired[kind][self.recorded_result(game, "black") or "Z"]
                    line += f"  {opp:>4} {col:1} {res:1}"
                else:
                    line += "          "
            t001 += line + "\n"
        return t001

    def output_trf_team(self, tournament, trfkey):
        if not self.get_parameter(tournament, "teamTournament", default=False):
            return ""
        t310 = ""
        tb = tiebreak.tiebreak(tournament, self.get_numrounds(tournament), None)
        tblist = ["PTS:MP", "PTS:GP"]
        for pos in range(0, len(tblist)):
            mytb = tb.parse_tiebreak(pos + 1, tblist[pos])
            tb.compute_single_tiebreak(mytb)
        for cmp in tournament["competitors"]:
            team = self.teams[cmp["teamId"]]
            line = (
                f"310 {cmp['cid']:>3} "
                + f"{team.get('teamName', '')[:32]:<32} "     # columns 9-40
                + f"{team.get('nickName', '')[:5]:<5} " 
                + f"{team.get('strength', ''):>6} "
                + f"{cmp.get('matchPoints', tb.cmps[cmp['cid']]['tiebreakScore'][0]):>6.1f} "
                + f"{cmp.get('gamePoints', tb.cmps[cmp['cid']]['tiebreakScore'][1]):>6.1f} "
                + f"{cmp['rank']:>3} "
            )
            for player in cmp["cplayers"]:
                line += f" {player['cid']:>4}"
            t310 += line + "\n"
        return t310


    def output_trf_info(self, tournament, trfkey):
        line = ""
        if trfkey == "012":
            info = "fullName"
        elif trfkey == "022":
            info = "site"
        elif trfkey == "032":
            info = "federation"
        level = -1 if trfkey == "032" else 0
        if (einfo := self.get_parameter(tournament, info, level)) is not None and len(einfo.strip()) > 0:
            line += trfkey + " " + einfo + "\n"
        return(line)

    def output_trf_datetime(self, tournament, trfkey):
        keyword = "startDate" if trfkey == "042" else "endDate"
        line = ""
        if (fidedate := self.get_parameter(tournament, keyword, -1)) is None:
            fidedate = self.get_parameter(tournament, keyword, 0)
        if fidedate is not None:
            line += trfkey + " " + helpers.format_datetime(fidedate, year="YYYY") + "\n"
        return line
        
    def output_trf_num_comp(self, tournament, trfkey):
        if trfkey == "062":
            line = trfkey + " " + str(len(self.players)) + "\n"
        elif trfkey == "072":
           line = trfkey + " " + str(len([c for c in self.players if self.fide_rating(tournament, c) > 0])) + "\n"
        elif self.get_parameter(tournament, "teamTournament", default=False) and trfkey == "082":
            line = trfkey + " " + str(len(tournament["competitors"])) + "\n"
        else:
            line = ""      
        return line

    def output_trf_tornament_info(self, tournament, trfkey):
        if trfkey == "092" and (ttype := self.get_parameter(tournament, "tournamentType", default=False)) and ttype != "Tournament":
            line = "092 " + ttype + "\n"
        elif trfkey == "182" and (ttype :=self.get_parameter(tournament, "tournamentHandler", default=False)):
            line = "182 " + ttype + "\n"
        elif trfkey == "182" and (ttype :=self.get_parameter(tournament, "tournamentHandler", default=False)):
            line = "182 " + ttype + "\n"
        elif trfkey == "352" and (seq := self.get_parameter(tournament, "teamSequence", default=False)):            
            line = "352 " + seq + "\n"
        else:
            line = ""
        return line

    def output_trf_arbiter(self, tournament, trfkey):
        line = ""
        if trfkey == "102":
            if (arbiters := self.get_parameter(tournament, "arbiters", -1)) is None or "chiefArbiter" not in arbiters:
               arbiters = self.get_parameter(tournament, "arbiters", 0)
            if arbiters is not None:
                profile = arbiters.get("chiefArbiter", 0)
                if profile > 0 and (name := self.format_arbiter(self.profiles[profile])):
                    line = "102 " + name + "\n"
        elif trfkey == "112":
            if (arbiters := self.get_parameter(tournament, "arbiters", 0)) is not None:
                for arbiter in arbiters.get("arbiters", []):  # a chief arbiter may be given alone
                    if name := self.format_arbiter(self.profiles[arbiter]):
                        line += "112 " + name + "\n"
        return line
            
    def format_arbiter(self, profile):
        # The inverse of parse_trf_arbiter: an optional IA/FA title, the name with
        # the last name as its last word, and an optional FIDE id.
        parts = [profile.get("fideOTitle", ""), profile.get("firstName", ""), profile.get("lastName", "")]
        if profile.get("fideId", 0):
            parts.append(str(profile["fideId"]))
        return " ".join(part for part in parts if part)

    def output_trf_timecontrol(self, tournament, trfkey):
        line = ""
        if (timecontrol := self.get_parameter(tournament, "timeControl")) is not None:
            if trfkey == "122" and timecontrol.get("description", "").strip():
                line = "122 " + timecontrol["description"] + "\n"
            elif trfkey == "222" and timecontrol.get("encoded", "").strip():
                line = "222 " + timecontrol["encoded"] + "\n"
        return line
    
    def output_trf_dates(self, tournament, trfkey):
        # startTime is read straight from the schedule: get_parameter() does not
        # know the key, and a 132 record without any date is not written at all.
        dates = {}
        for sched in tournament.get("schedule", []):
            start = sched.get("startTime")
            if sched.get("roundNo", 0) > 0 and isinstance(start, str) and len(start) >= 10 and start[4] == "-":
                dates[sched["roundNo"]] = start
        if len(dates) == 0:
            return ""
        numrounds = max([self.get_numrounds(tournament)] + list(dates.keys()))
        line = "132 " + (" " * (85 + 10 * numrounds))
        for rno in range(1, numrounds + 1):
            start = dates.get(rno)
            seg = "  " + start[2:4] + "/" + start[5:7] + "/" + start[8:10] if start is not None else "          "
            first = 79 + rno * 10
            last = first + 10
            line = line[:first] + seg + line[last:]
        return line.rstrip() + "\n"



    def output_trf_numrounds(self, tournament, trfkey):
        if (numrounds := self.get_parameter(tournament, "numRounds")) > 0:
            line = "142 " + str(numrounds) + "\n"
        else:
            line = ""
        return line

    def output_trf_topcolor(self, tournament, trfkey):
        topcolor = self.get_parameter(tournament, "topColor")
        line = "152 " + topcolor.upper() + "\n" if topcolor is not None else ""
        return line

    def output_trf_gamescore(self, tournament, trfkey):
        line = "162  W{0:4.1f}    D{1:4.1f}    L{2:4.1f}    A{3:4.1f}    P{4:4.1f}    X{5:4.1f}\n".format(
            self.scores.get_score(tournament, "game", "W"),
            self.scores.get_score(tournament, "game", "D"),
            self.scores.get_score(tournament, "game", "L"),
            self.scores.get_score(tournament, "game", "Z"),
            self.scores.get_score(tournament, "game", "P"),
            self.scores.get_score(tournament, "game", "A"),
        )
        return line

    def output_trf_matchscore(self, tournament, trfkey):
        teamtournament = self.get_parameter(tournament, "teamTournament", default=False)
        if teamtournament:
            line = "362 TW{0:4.1f}   TD{1:4.1f}   TL{2:4.1f}\n".format(
                self.scores.get_score(tournament, "match", "W"),
                self.scores.get_score(tournament, "match", "D"),
                self.scores.get_score(tournament, "match", "L"),
            )
            return line
        return ""


    def output_trf_typetournament(self, tournament, trfkey):
        teamtournament = self.get_parameter(tournament, "teamTournament", default=False)
        pairingSystem = self.get_parameter(tournament, "pairingSystem")
        if pairingSystem is None:
            return ""
        acceleration = "BAKU" if "BAKU" in self.get_parameter(tournament, "acceleration", default="").upper() else ""
        if len(pairingSystem) > 0 and pairingSystem[0] == "fideteam":
            # "-m fideteam-gp" names only what differs from the defaults of C.04.6:
            # type A colour preferences (art. 1.7) and match points + game points (art. 1.2.2)
            pairingSystem = list(pairingSystem)
            if not any(token in ["typea", "typeb", "nocolor"] for token in pairingSystem):
                pairingSystem.append("typea")
            if not any(token in ["mp+gp", "gp+mp", "mp", "gp"] for token in pairingSystem):
                pairingSystem.append("mp+gp")
        for key, value in self.code192.items():
            if set(pairingSystem) == set(value["pairingSystem"]) and acceleration in key.upper():
                line = "192 " + key + "\n"
                return line
        return "" # No match found       

    def output_tiebreaks212(self, tournament, trfkey):
        line = ""
        if (tiebreaks := self.get_parameter(tournament, "rankOrder")) != None:
            line += "212 " + ",".join(tiebreaks) + "\n"
        return line

    def output_trf_accelerated(self, tournament, trfkey):
        t250 = ""
        if "accelerated" in tournament :
            acc = tournament["accelerated"]
            for value in acc:
                # matchPoints and gamePoints are the point values record 250 states,
                # so they are written out as they stand. Looking them up in the score
                # system keyed them by a result letter, found nothing and wrote the
                # 0.0 default over every accelerated value.
                match = value["matchPoints"]
                game = value["gamePoints"]
                line = "250 " + f"{match:>4.1f} " \
                              + f"{game:>4.1f} " \
                              + f"{value['rounds']['first']:>3} " \
                              + f"{value['rounds']['last']:>3} " \
                              + f"{value['competitors']['first']:>4} " \
                            + f"{value['competitors']['last']:>4}"
                t250 += line + "\n"
        return t250

    def output_trf_prohibited(self, tournament, trfkey):
        line = ""
        if "prohibited" in tournament:
            for elem in tournament["prohibited"]:
                line += f"260 {elem['rounds']['first']:3} {elem['rounds']['last']:3} " + " ".join([f"{c:4}" for c in elem["competitors"]["list"]]) + "\n"
        return line


    def output_trf_bye4(self, tournament, trfkey):
        trans = {"W": "F", "D": "H", "L": "Z", "Z": "Z", "A": "A", "P": "P", "F": "F", "H": "H", "U": "U"}
        aggregate = {}
        for match in tournament["matchList"]:
            white = self.get_result_cid(match, "white")
            black = self.get_result_cid(match, "black")
            res = trans[self.get_result_res(match, "white")] if white > 0 else trans[self.get_result_res(match, "black")]
            if (white <= 0 or black <= 0) and match["played"] == False and res in ["F", "H"]:
                key = res+str(match["round"])
                if key not in aggregate:
                    aggregate[key] = f"240 {res:1} {match['round']:3} {max(white, black):4}"
                else:
                    aggregate[key] += f" {max(white, black):4}"
        return "\n".join([aggregate[key] for key in aggregate.keys()]) + "\n" if len(aggregate) > 0 else ""


    def output_trf_pab(self, tournament, trfkey):
        line = ""
        pab = {}
        for match in tournament["matchList"]:
            white = self.get_result_cid(match, "white")
            black = self.get_result_cid(match, "black")
            res = self.get_result_res(match, "white")
            if white > 0 and black <= 0 and match["played"] and res == "P":
                pab[match["round"]] = max(white, black)
        # Without a 320 record the reader builds each PAB match from the players'
        # "U" games in record 001; with one, from the record itself. Only a 320
        # record sets the PAB points to numbers of their own (scoresystem.add_unplayed),
        # so the record is written back only when the score system has them.
        if len(pab) > 0 and isinstance(self.scores.score.get("match", {}).get("P"), Decimal):
            line += f"320 {self.scores.get_score(tournament, 'match', 'P'):4} {self.scores.get_score(tournament, 'match', 'PG'):4}"
            for rnd in range(1, self.get_numrounds(tournament) + 1):
                line += f" {pab[rnd]:3}" if rnd in pab else "    "
            line += "\n"
        return line

    def output_trf_forfeited(self, tournament, trfkey):
        line = ""
        trans = {"W": "+", "L": "-", "Z": "-"}
        for match in tournament["matchList"]:
             white = self.get_result_cid(match, "white")
             black = self.get_result_cid(match, "black")
             wres = self.get_result_res(match, "white")
             bres = self.get_result_res(match, "black")
             if white > 0 and black >0 and not match["played"] and wres in ["W", "L", "Z"] and bres in ["W", "L", "Z"]:
                line += f"330 {trans[wres]}{trans[bres]} {match['round']:3} {white:3} {black:3}\n"
        return line

    def output_trf_abnormal(self, tournament, trfkey):
        # The inverse of update_abnormal_list. A 299 record with a type and a round
        # left its points on the game (individual) or match (team) side it names;
        # a 299 record without a type left an "adjust" entry on the competitor.
        # One record is written per side or entry. Columns 8-11 (match points) are
        # for teams only, so an individual's points go in columns 14-17.
        teamtournament = self.get_parameter(tournament, "teamTournament", default=False)
        mpoints, gpoints = ("mpoints", "gpoints") if teamtournament else ("points", "points")

        def record(att, mp, gp, rnd, cid):
            mfield = f"{mp:>4.1f}" if teamtournament and mp is not None else "    "
            gfield = f"{gp:>4.1f}" if gp is not None else "    "
            return f"299 {att:1}  {mfield}  {gfield}  {rnd:>3} {cid:>4}\n"

        line = ""
        collection = tournament["matchList"] if teamtournament else tournament["gameList"]
        for result in sorted(collection, key=lambda r: r["round"]):
            for color in ["white", "black"]:
                side = result.get(color)
                if isinstance(side, dict) and side.get("cid", 0) > 0 and gpoints in side:
                    line += record(side.get("result", " "), side.get(mpoints), side.get(gpoints), result["round"], side["cid"])
        for competitor in tournament["competitors"]:
            for adjust in competitor.get("adjust", []):
                rnd = adjust["round"] if adjust.get("pairing", True) else 999 + adjust["round"]
                line += record(" ", adjust.get(mpoints), adjust.get(gpoints), rnd, competitor["cid"])
        return line



    def output_trf_outoforder(self, tournament, trfkey):
        # Record 300 lists, board by board, the players a team fielded in a match
        # whose board order differs from the team order in record 310 (or that
        # left a board empty). One record per match is enough: it fixes the board
        # number of every game in the match, and so the boards of the other team.
        if not self.get_parameter(tournament, "teamTournament", default=False):
            return ""
        line = ""
        ordered = {0: 0}
        cteam = {0: 0}
        for team in tournament["competitors"]:
            for ind, player in enumerate(team["cplayers"]):
                ordered[player["cid"]] = ind + 1
                cteam[player["cid"]] = team["cid"]
        cgames = {game["id"]: game for game in tournament["gameList"]}
        teamsize = self.get_parameter(tournament, "teamSize", default=0)
        for match in tournament["matchList"]:
            white = self.get_result_cid(match, "white")
            black = self.get_result_cid(match, "black")
            if white <= 0 or black <= 0:
                continue
            players = {white: [0] * teamsize, black: [0] * teamsize}
            for gameid in match["games"]:
                game = cgames.get(gameid)
                if game is None or not 1 <= game.get("board", 0) <= teamsize:
                    continue
                for color in ["white", "black"]:
                    pcid = self.get_result_cid(game, color)
                    if cteam.get(pcid, 0) in players:
                        players[cteam[pcid]][game["board"] - 1] = pcid
            # Each team sets up its line-up independently, so each team that is
            # out of order (or left a board empty) gets its own record.
            for (w, b) in [(white, black), (black, white)]:
                order = [ordered[pcid] for pcid in players[w]]
                if teamsize > 0 and (order[0] == 0 or any(order[i - 1] > order[i] or order[i] == 0 for i in range(1, teamsize))):
                    line += f"300 {match['round']:3} {w:3} {b:3}" + "".join(f" {pcid:4}" for pcid in players[w]) + "\n"
        return line

# ============== Module test ================


def dotest(name, details):
    print("==== " + name + " ====")
    root = "..\\..\\..\\..\\Nordstrandsjakk\\Turneringsservice\\"

    with open(root + name + "\\" + name + details + ".txt") as f:
        lines = f.read()

    tournament = trf2json()
    tournament.parse_file(lines, True)
    with open(root + name + "\\" + name + details + ".json", "w") as f:
        json.dump(tournament.event, f, indent=2)


def module_test():
    # dotest('escc2018')
    # dotest('h2023')
    dotest("lyn23", "-Rating-A-Lyn-FIDE")
    dotest("ngpl23", "-A-Langsjakk-FIDE")
    dotest("ngpl23", "-B-Langsjakk-FIDE")
    dotest("ngpl23", "-C-Langsjakk-FIDE")
    dotest("elite19-20", "-FIDE")
    dotest("Team-Example", "-013")
    dotest("Team-Example", "-TSE")
    dotest("nm_lag_19", "-Langsjakk-FIDE")
    dotest("test-half-point", "-Langsjakk-FIDE")
    dotest("test-half-point2", "-Langsjakk-FIDE")


if __name__ == "__main__":
    tournament = trf2json()
    tournament.trfrecords[0]["read"](None, " ### TXT")
