# -*- coding: utf-8 -*-
"""
Created on Thu Oct 19 11:55:32 2023
@author: Otto Milvang, sjakk@milvang.no
"""
# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-
"""
Created on Thu Oct 19 11:55:32 2023
@author: Otto Milvang, sjakk@milvang.no
"""
import copy
import re
import xml.etree.ElementTree as ET
from decimal import Decimal

if __name__[:7] == "gacrux." or __package__ is not None and __package__ == "gacrux":
    from gacrux import chessjson
    from gacrux import games2matches
    from gacrux import helpers
    from gacrux import scoresystem
    from gacrux import version
else:
    import chessjson
    import games2matches
    import helpers
    import scoresystem
    import version


class ts2json(chessjson.chessjson):
    def __init__(self):
        super().__init__()
        self.debug = False
        self.version = "ts2json ver. " + version.__version__
        self.pcompetitors = {}  # pointer to player section competitors
        self.bcompetitors = {}  # pointer to team competitors via 1st board player
        self.tcompetitors = {}  # pointer to team section competitors
        self.baku_ga = 0  # Ga value for Baku 2016 acceleration
        self.add_ratinglist("Local", "Local rating")
        self.add_ratinglist("FIDE", "FIDE standard rating")
        self.add_ratinglist("Rapid", "FIDE rapid rating")
        self.add_ratinglist("Blitz", "FIDE blitz rating")
        self.translatetb = {
            "Points": "PTS",
            "ExpectedPoints": "ExpectedPoints",
            "Accellerated1": "Accellerated1",
            "Accellerated2": "Accellerated2",
            "StartNo": "StartNo",
            "Monrad": "Monrad",
            "Monrad-1low": "Monrad-1low",
            "Monrad-2low": "Monrad-2low",
            "Monrad-1low-1high": "Monrad-1low-1high",
            "Buchholz": "BH",
            "Buchholz-1low": "BH/C1",
            "Buchholz-2low": "BH/C2",
            "Buchholz-1low-1high": "BH/M1",
            "FB": "FB",
            "FB-1low": "FB/C1",
            "FB-2low": "FB/C2",
            "Berger": "SB",
            "Berger-1low": "SB/C1",
            "Berger-2low": "SB/C2",
            "MutualResult": "MutualResult",
            "DE": "DE",
            "MutualColor": "MutualColor",
            "FIDEtitle": "FIDEtitle",
            "FideRating": "RTNG",
            "LocalRating": "LocalRating",
            "SumProgressiveScore": "PS",
            "SumProgressiveScore-1": "PS/C1",
            "SumProgressiveScore-2": "PS/V2",
            "AvgFideRatingOpponnent": "ARO",
            "AvgFideRatingOpponnent-1low": "ARO/C1",
            "AvgLocalRatingOpponnent": "AvgLocalRatingOpponnent",
            "AvgLocalRatingOpponnent-1low": "AvgLocalRatingOpponnent-1low",
            "FIDERatingPrestation": "FIDERatingPrestation",
            "LocalRatingPrestation": "LocalRatingPrestation",
            "Alphabetically": "Alphabetically",
            "PctScoreMin75": "PctScoreMin75",
            "Cup": "Cup",
            "NumWins": "WON",
            "NumBlackWins": "NumBlackWins",
            "NumBlacks": "NumBlacks",
            "PerfectTournamentPerformance": "PTP",
            "Koya": "KS",
            "Custom1": "Custom1",
            "Custom2": "Custom2",
            "GamePoints": "GPTS",
            "TeamPointsPlusGamePoints": "TeamPointsPlusGamePoints",
            "IndividualMonrad": "IndividualMonrad",
            "IndividualMonrad-1low": "IndividualMonrad-1low",
            "IndividualMonrad-2low": "IndividualMonrad-2low",
            "IndividualMonrad-2low-2high": "IndividualMonrad-2low-2high",
            "IndividualBerger": "IndividualBerger",
            "PctScoreLeague": "PctScoreLeague",
            "REP": "REP",
        }
        self.isteam = False

    # ==============================
    #
    # Read TS file
    def parse_file(self, lines, verbose=False):
        event = ET.fromstring(lines)
        if event.tag != "Tournament":
            return 1  # Not a TS file
        self.parse_ts_tournament_attrib(event.attrib)
        for child in event:
            if child.tag == "Web":
                self.parse_ts_web(child.attrib)
            elif child.tag == "Groups":
                for key, value in child.attrib.items():
                    if key == "Num":
                        pass
                    elif key == "SeparateFile":
                        pass
                tournamentno = 0
                for group in child:
                    if group.tag == "Group":
                        tournamentno += 1
                        self.pcompetitors = {}  # reset per group
                        self.bcompetitors = {}
                        self.tcompetitors = {}
                        tournament = self.parse_ts_group(group, tournamentno)
                        if self.isteam:
                            self.prepare_team_section(tournament)
                            self.update_team_pab(tournament)
                        else:
                            self.prepare_player_section(tournament)
                        self.update_results(tournament["gameList"])
                        self.update_player_points(tournament)
                        self.update_tournament_rating(tournament)
                        self.update_tournament_teamcompetitors(tournament)
                        self.update_tournament_random(tournament, self.isteam)
                        self.add_accelerated(tournament, self.baku_ga)
                        if (topcolor := self.get_topcolor(tournament, None)) is not None:
                            self.put_parameter(tournament, "topColor", topcolor)

        return

    # Tournament Service lets the name contain <br> as a line break; use a space instead
    def plain_name(self, value):
        return re.sub(r"\s+", " ", re.sub(r"<br\s*/?>", " ", value, flags=re.IGNORECASE)).strip()

    def put_event_regulation(self, event, key, value, rnd=0):
        # Event level (rnd -1): get_parameter_dict finds the place without a tournament.
        # The tournaments are not read yet when the Tournament attributes are.
        return self.put_parameter(None, key, value, -1)

    def parse_ts_tournament_attrib(self, attrib):
        # Chief arbiter / deputy / organizer
        ca = {
            "id": -1,
            "fideId": 0,
            "firstName": "",
            "lastName": "",
            "fideName": "",
            "sex": "u",
            "federation": "",
            "fideOTitle": "",
        }
        da = {
            "id": -1,
            "fideId": 0,
            "firstName": "",
            "lastName": "",
            "fideName": "",
            "sex": "u",
            "federation": "",
            "fideOTitle": "",
        }
        org = {
            "id": -1,
            "fideId": 0,
            "firstName": "",
            "lastName": "",
            "fideName": "",
            "sex": "u",
            "federation": "",
            "fideOTitle": "",
        }
        event = self.chessjson["event"]
        other = event["regulations"]["other"] = {}
        for key, value in attrib.items():
            if key == "Dataversion":
                pass
            elif key == "Producer":
                self.chessjson["origin"] = value
            elif key == "TeamEvent":
                self.isteam = other["teamEvent"] = value == "Y"
            elif key == "Event":
                value = self.plain_name(value)
                event["name"] = value
                self.put_event_regulation(event, "fullName", value)
            elif key == "Organiser":
                self.parse_ts_arbiter(org, value)
            elif key == "Arbiter":
                self.parse_ts_arbiter(ca, value)
            elif key == "ArbiterFideId":
                if value != "":
                    ca["id"] = 0   # given (append_profile takes a nonzero id as an existing profile)
                    ca["fideId"] = int(value)
            elif key == "ArbiterEmail":
                if value != "":
                    ca["id"] = 0   # given (append_profile takes a nonzero id as an existing profile)
                    ca["email"] = value
            elif key == "DeputyArbiter":
                self.parse_ts_arbiter(da, value)
            elif key == "DeputyArbiterFideId":
                if value != "":
                    da["id"] = 0   # given (append_profile takes a nonzero id as an existing profile)
                    da["fideId"] = int(value)
            elif key == "DeputyArbiterEmail":
                if value != "":
                    da["id"] = 0   # given (append_profile takes a nonzero id as an existing profile)
                    da["email"] = value
            elif key == "Treasurer":
                pass
            elif key == "Site":
                self.put_event_regulation(event, "site", value)
            elif key == "Federation":
                self.put_event_regulation(event, "federation", value)
            elif key == "StartDate":
                self.put_event_regulation(event, "startDate", helpers.parse_date(value))
            elif key == "EndDate":
                self.put_event_regulation(event, "endDate", helpers.parse_date(value))
            elif key == "LogoFile":
                pass
            elif key == "MemberFile":
                pass
            elif key == "dflt_Available":
                pass
            elif key == "LichessVerify":
                pass
            elif key == "TStoken":
                pass
            elif key == "PaymentVipps":
                pass
            elif key == "PaymentOptional":
                pass
            elif key == "Name":
                pass
            elif key == "Phone":
                pass
            elif key == "OrgNo":
                pass
            else:
                self.print_warning("parse_ts_tournament_attrib: " + key + " not matched")

        if org["id"] == 0:
            if "organizers" not in event["regulations"]:
                event["regulations"]["organizers"] = {
                    "chiefOrganizer": self.append_profile(org),
                    "chiefSecretariat": 0,
                    "organizers": [],
                    "secretaries": [],
                }
        if ca["id"] == 0 or da["id"] == 0:
            if "arbiters" not in event["regulations"]:
                event["regulations"]["arbiters"] = {
                    "chiefArbiter": self.append_profile(ca),
                    "deputyChiefArbiters": [self.append_profile(da)],
                    "ratingOfficer": 0,
                    "arbiters": [],
                }
        return

    def parse_ts_web(self, attrib):
        event = self.chessjson["event"]
        other = event["regulations"]["other"]
        for key, value in attrib.items():
            if key == "HTMLFile":
                other["htmlFile"] = value
            elif key == "BaseURL":
                event["regulations"]["website"] = value
            elif key == "WebserverID":
                other["webserverId"] = value
            elif key == "WebPublishInterval":
                other["webPublishInterval"] = value
            elif key == "LastEnrollTime":
                other["lastEnrollTime"] = helpers.parse_date(value)
            elif key == "PublishEnrollPage":
                other["PublishEnrollPage"] = helpers.parse_int(value)
            elif key == "PublishSerial":
                other["PublishSerial"] = helpers.parse_int(value)
            elif key == "PublishRoundReports":
                other["PublishRoundReports"] = value == "Y"
            elif key == "PublishLivegames":
                other["PublishLivegames"] = value == "Y"
            elif key == "LiveGamesURL":
                other["LiveGamesURL"] = value
            elif key == "MaxNumEnrolled":
                other["MaxNumEnrolled"] = helpers.parse_int(value)
            elif key == "PublishPayedStatus":
                other["PublishPayedStatus"] = value
            elif key == "WebPublishConfidentiality":
                other["MaxNumEnrolled"] = helpers.parse_int(value)
            elif key == "ClonoToken":
                other["ClonoToken"] = value
            elif key == "ClonoT_id":
                other["ClonoT_id"] = helpers.parse_int(value)
            elif key == "ClonoPublishLevel":
                other["ClonoPublishLevel"] = helpers.parse_int(value)
            elif key == "ClonoCategory":
                other["ClonoCategory"] = helpers.parse_int(value)
            elif key == "ClonoT_uid":
                other["ClonoT_id"] = value
            elif key == "ClonoTokenDate":
                other["ClonoTokenDate"] = helpers.parse_date(value)
            elif key == "CheckinAllowed":
                other["CheckinAllowed"] = value
            else:
                self.print_warning("parse_ts_web: " + key + " not matched")
        return

    # ==============================
    #
    # Read tournament (group) in TS file
    #
    def parse_ts_group(self, group, tournamentno):
        self.scores = scoresystem.scoresystem(self)
        tournament = self.add_tournament(tournamentno, False, 0) 
        teamtournament = False
        self.parse_ts_group_attrib(group.attrib, tournament)
        for child in group:
            if child.tag == "Rounds":
                self.parse_ts_group_rounds(child, tournament)
            elif child.tag == "TieBreaksBy":
                self.parse_ts_group_order(child, tournament, "TieBreaksBy")
            elif child.tag == "IndividualTieBreaksBy":
                self.parse_ts_group_order(child, tournament, "IndividualTieBreaksBy")
            elif child.tag == "PairingGroupBy":
                self.parse_ts_group_order(child, tournament, "PairingGroupBy")
            elif child.tag == "PrizeGroups":
                self.parse_ts_group_prize(child, tournamentno)
            elif child.tag == "ColWidths":
                self.parse_ts_group_layout(child, tournamentno)
            elif child.tag == "Reportsettings":
                self.parse_ts_group_report(child, tournamentno)
            elif child.tag == "Players":
                self.parse_ts_group_players(child, tournament)
            elif child.tag == "Teams":
                teamtournament = self.put_parameter(tournament, "teamTournament", True)
                self.parse_ts_group_teams(child, tournament)
            else:
                self.print_warning("parse_ts_group tag: " + child.tag + " not matched")

        lscoresystem = self.get_parameter(tournament, "scoreSystem", default={})
        lscoresystem["game"].update(self.scores.fill_default_scoresystem("game"))
        if teamtournament:
            lscoresystem["match"].update(self.scores.fill_default_scoresystem("match"))
        return tournament

    def parse_ts_group_attrib(self, attrib, tournament):
        ca = {
            "id": -1,
            "fideId": 0,
            "firstName": "",
            "lastName": "",
            "fideName": "",
            "sex": "u",
            "federation": "",
            "fideOTitle": "",
        }
        da = {
            "id": -1,
            "fideId": 0,
            "firstName": "",
            "lastName": "",
            "fideName": "",
            "sex": "u",
            "federation": "",
            "fideOTitle": "",
        }
        scoresystem_map = self.scores.score
        info = tournament["format"]
        other = info["other"] = {}
        acc = None
        for key, value in attrib.items():
            if key == "Event":
                value = self.plain_name(value)
                tournament["name"] = value
                fullname = self.chessjson["event"]["name"].strip() + (", " if len(value.strip()) > 0 else "") + value.strip()
                self.put_parameter(tournament, "fullName", fullname)
            elif key == "Site":
                if len(value.strip()) > 0:
                    self.put_parameter(tournament, "site", value.strip())
            elif key == "Arbiter":
                self.parse_ts_arbiter(ca, value)
            elif key == "DeputyArbiter":
                self.parse_ts_arbiter(da, value)
            elif key == "StartDate":
                self.put_parameter(tournament, "startDate", helpers.parse_date(value))
            elif key == "EndDate":
                self.put_parameter(tournament, "endDate", helpers.parse_date(value))
            elif key == "ActiveRound":
                self.put_parameter(tournament, "currentRound", helpers.parse_int(value))
                self.currentround = self.get_parameter(tournament, "currentRound")
            elif key == "NumRounds":
                self.put_parameter(tournament, "numRounds", helpers.parse_int(value))
            elif key == "LocalRatingCategory":
                other["localRatingCategory"] = helpers.parse_int(value)
            elif key == "RatingFactorA":
                other["ratingFactorA"] = helpers.parse_float(value)
            elif key == "RatingFactorB":
                other["ratingFactorB"] = helpers.parse_float(value)
            elif key == "RatingFactorC":
                other["ratingFactorC"] = helpers.parse_float(value)
            elif key == "MaxMeets":
                self.put_parameter(tournament, "maxMeets", helpers.parse_int(value))
            elif key == "PairingAccellerated":
                if value == "Y":
                    acc = self.put_parameter(tournament, "acceleration", "BAKU2016")
            elif key == "AccelleratedLastGaSn":
                if acc is not None:
                    self.baku_ga = helpers.parse_int(value)
            elif key == "Pairing":
                self.put_parameter(tournament, "tournamentType", value)
            elif key == "FirstRatedRound":
                pass
            elif key in ["PointsForWin", "PointsForLoss", "BoardPointsForWin", "BoardPointsForLoss"]:
                # In a team event PointsFor* are the match points and BoardPointsFor* the
                # game points; in an individual event PointsFor* are the game points.
                if value.find(".") < 0:
                    value += ".0"
                kind = "match" if self.isteam and not key.startswith("Board") else "game"
                scoresystem_map[kind]["W" if key.endswith("Win") else "L"] = helpers.parse_float(value)
            elif key == "PointsForBye":
                # In a team event the bye is the team's pairing-allocated bye, scored
                # as a match; its game points are found from the players' games.
                kind = "match" if self.isteam else "game"
                if value == "d":
                    scoresystem_map[kind]["P"] = "D"
                if value == "+":
                    scoresystem_map[kind]["P"] = "W"
            elif key == "PostponedCalcAs":
                if value == "d" or value == "=": 
                    scoresystem_map["game"]["A"] = "D"
                if value == "+":
                    scoresystem_map["game"]["A"] = "W"
            elif key == "RankPerClass":
                pass
            elif key == "ShowRankNum":
                pass
            elif key == "Tie-breakOnStartno":
                pass
            elif key == "ActiveElo":
                self.put_parameter(tournament, "fideList", self.ts_list_name(value))
            elif key == "ShowAllTiebreaks":
                pass
            elif key == "SubmissionIndex":
                pass
            elif key == "EventCode":
                pass
            elif key == "YouthEvent":
                pass
            elif key == "NumTiebreakGames":
                pass
            elif key == "SrchLocalLists":
                pass
            elif key == "SrchFideLists":
                pass
            elif key == "ClonoRd":
                pass
            elif key == "ReportedRounds":
                pass
            elif key == "LastBulkPairing":
                pass
            elif key == "JuniorFee":
                pass
            elif key == "SeniorFee":
                pass
            elif key == "NumBoards":
                self.put_parameter(tournament, "teamSize", helpers.parse_int(value))
            elif key == "HomeGuestNaming":
                pass
            elif key == "Clr":
                pass
            else:
                self.print_warning("parse_ts_group attrib: " + key + "=" + value + " not matched")

        # Team events from older TS versions have no BoardPointsFor*: 1 for a won game
        scoresystem_map["game"].setdefault("W", Decimal("1.0"))
        scoresystem_map["game"].setdefault("L", Decimal("0.0"))
        if scoresystem_map["game"]["W"] == Decimal("1.0"):
            scoresystem_map["game"]["D"] = Decimal("0.5")
        elif scoresystem_map["game"]["W"] == Decimal("3.0") and scoresystem_map["game"]["L"] == Decimal("1.0"):
            scoresystem_map["game"]["D"] = Decimal("2.0")
        elif scoresystem_map["game"]["W"] == Decimal("3.0") and scoresystem_map["game"]["L"] == Decimal("0.0"):
            scoresystem_map["game"]["D"] = Decimal("1.0")
        scoresystem_map["game"]["Z"] = Decimal("0.0")
        scoresystem_map["game"]["F"] = "W"
        scoresystem_map["game"]["H"] = "D"
        scoresystem_map["game"]["U"] = "Z"

        if ca["id"] == 0 or da["id"] == 0:
            # The tournament's arbiters belong in schedule[0] (get_parameter_dict)
            if "arbiters" not in tournament["schedule"][0]:
                self.put_parameter(tournament, "arbiters", {
                    "chiefArbiter": self.append_profile(ca),
                    "deputyChiefArbiters": [self.append_profile(da)],
                    "ratingOfficer": 0,
                    "arbiters": [],
                })
        return

    def parse_ts_group_rounds(self, rounds, tournament):
        for key, value in rounds.items():
            self.print_warning("parse_group_rounds attrib: " + key + " not matched")
        roundno = 0
        for child in rounds:
            roundno += 1
            cround = {"roundNo": roundno, "timeControl": {"defaultTime": 0, "periods": []}}
            clast = {"moves": 0}
            periodno = 0
            increment = 0
            if child.tag == "Rd":
                for key, value in child.attrib.items():
                    if key == "StartDate":
                        cround["startTime"] = helpers.parse_date(value)
                    elif key == "IsRated":
                        cround["rated"] = value == "Y"
                    elif key == "ActiveElo":
                        cround["fideList"] = self.ts_list_name(value)
                    elif key == "TimeFirstMove":
                        cround["timeControl"]["defaultTime"] = helpers.parse_minutes(value)
                    elif key == "AdditionPerMove":
                        increment = clast["increment"] = helpers.parse_seconds(value)
                    elif key == "TimeFinish":
                        clast["baseTime"] = helpers.parse_minutes(value)
                    elif key == "PointsForWin":
                        pass  # Ignore
                    elif key == "PointsForLoss":
                        pass  # Ignore
                    else:
                        self.print_warning("parse_ts_group_rounds: " + key + " not matched")
                for tc in child:
                    if tc.tag == "TimeControls":
                        periodno = self.parse_ts_group_timecontrol(tc, cround["timeControl"]["periods"], increment)
                    else:
                        self.print_warning("parse_group_timecontrol tag: " + tc.tag + " not matched")
                clast["period"] = periodno + 1
                cround["timeControl"]["periods"].append(clast)
                tournament["schedule"].append(cround)
        if roundno > 0:
            # Each round has its own time control; schedule[0] gets the one of round 1
            for cround in tournament["schedule"][1:]:
                cround["timeControl"]["description"] = self.ts_timecontrol_description(cround["timeControl"])
            self.put_parameter(tournament, "timeControl", copy.deepcopy(tournament["schedule"][1]["timeControl"]))
        return

    def ts_timecontrol_description(self, timecontrol):
        # "90min/40+30sec/move, 30min/all+30sec/move"; empty when no time is given
        parts = []
        for period in timecontrol.get("periods", []):
            if period.get("baseTime", 0) <= 0:
                continue
            part = str(period["baseTime"]) + "min/" + (str(period["moves"]) if period.get("moves", 0) > 0 else "all")
            if period.get("increment", 0) > 0:
                part += "+" + str(period["increment"]) + "sec/move"
            parts.append(part)
        return ", ".join(parts)

    def parse_ts_group_timecontrol(self, tc, periods, increment):
        for key, value in tc.attrib.items():
            self.print_warning("parse_group_timecontrol attrib: " + key + " not matched")
        periodno = 0
        for child in tc:
            periodno += 1
            period = {"period": periodno, "increment": increment}
            if child.tag == "phase":
                for key, value in child.attrib.items():
                    if key == "moves":
                        period["moves"] = helpers.parse_int(value)
                    elif key == "Time":
                        period["baseTime"] = helpers.parse_minutes(value)
                    else:
                        self.print_warning("parse_ts_group_timecontrol: " + key + " not matched")
                periods.append(period)
            else:
                self.print_warning("parse_group_timecontrol tag: " + child.tag + " not matched")
        return periodno

    def parse_ts_group_order(self, rank, tournament, ordertype):
        grouporder = []
        for key, value in rank.items():
            if key == "NumOrdersInPgroup":
                pass
            else:
                self.print_warning("parse_group_order attrib: " + key + " not matched")
        for order in rank:
            if order.tag != "Order":
                self.print_warning("parse_group_order attrib, tag: " + order.tag + " not matched")
            tb = {}
            for key, value in order.items():
                tb[key] = value
            if "Name" in tb and tb["Name"] in self.translatetb:
                name = self.translatetb[tb["Name"]]
            else:
                self.print_warning("parse_group_order attrib, attrib: " + (list(tb.keys())[-1] if tb else "") + " not matched")
                name = "NOOP"
            if "IncludeForfeits" in tb and tb["IncludeForfeits"] == "Y":
                name += "/P"
            if "Limit" in tb:
                name += "/L"
                if helpers.parse_int(tb["Limit"]) >= 0:
                    name += "+"
                name += tb["Limit"]
            if "Factor" in tb:
                name += "/K" + tb["Factor"]
            if "Fore" in tb and tb["Fore"] == "Y":
                name += "/F"
            grouporder.append(name)
        if ordertype == "TieBreaksBy":
            self.put_parameter(tournament, "rankOrder", grouporder)
        if ordertype == "PairingGroupBy" and self.get_parameter(tournament, "teamTournament") and len(grouporder) > 0:
            scoresystem = self.get_parameter(tournament, "scoreSystem", default={})
            scoresystem["primary"] = "match" if grouporder[0] == "Points" else "game"
        return

    def parse_ts_group_prize(self, attrib, tournamentno):
        return

    def parse_ts_group_layout(self, attrib, tournamentno):
        return

    def parse_ts_group_report(self, attrib, tournamentno):
        return

    def parse_ts_group_players(self, players, tournament):
        for key, value in players.attrib.items():
            if key == "Num":
                pass
            elif key == "SeparateFile":
                pass
            else:
                self.print_warning("parse_ts_group_players attrib: " + key + "=" + value + " not matched")
        rank = 0
        for player in players:
            if player.tag == "Player":
                rank += 1
                self.parse_ts_player(player, tournament, rank)
        return

    def parse_ts_group_teams(self, teams, tournament):
        for key, value in teams.attrib.items():
            if key == "SeparateFile":
                pass
            else:
                self.print_warning("parse_ts_group_teams attrib: " + key + "=" + value + " not matched")
        rank = 0
        for team in teams:
            if team.tag == "Team":
                rank += 1
                self.parse_ts_team(team, tournament, rank)
        return

    # ==============================
    #
    # Update tournament structure
    #
    def ts_list_name(self, activeelo):
        # ActiveElo in Tournament Service names the rating list in use
        return {"Local": "Local", "FIDE": "FIDE", "FIDErapid": "Rapid", "FIDEblitz": "Blitz"}.get(activeelo, "Local")

    def update_tournament_rating(self, tournament):
        # The rating of a competitor is taken from the list in force when the tournament
        # started (schedule[0]); a new list later in the tournament changes neither the
        # initial order nor the rating-based tie-breaks.
        ratinglist = self.get_parameter(tournament, "fideList", 0, default="") or "Local"
        pids = self.all_pids()
        for key, player in self.pcompetitors.items():
            ratingentry = [r for r in pids[player["profileId"]]["rating"] if r["list"] == ratinglist]
            player["rating"] = ratingentry[0]["rating"] if ratingentry else None
        
    def build_ooolist(self, tournament):
        # Tournament Service gives each player's game the board of the match (Table).
        # The board order of every match is written as out-of-order records (TRF 300),
        # 0 on a board where the team had no player, so that games2matches places each
        # game on its board and leaves an unplayed board empty.
        teamof = {player["cid"]: team["cid"] for team in tournament["competitors"] for player in team.get("cplayers", [])}
        boards = {}     # (round, team) -> {board: player}
        unboarded = {}  # (round, team) -> [player], games without a board (Opnt=-1)
        for game in tournament["gameList"]:
            board = game.get("board", 0)
            for col in ["white", "black"]:
                cid = self.get_result_cid(game, col)
                if cid in teamof:
                    if board > 0:
                        boards.setdefault((game["round"], teamof[cid]), {})[board] = cid
                    else:
                        unboarded.setdefault((game["round"], teamof[cid]), []).append(cid)
        teamsize = self.get_parameter(tournament, "teamSize", default=0) or 0
        ooolist = []
        done = set()
        for match in tournament["matchList"]:
            rnd = match["round"]
            white = self.get_result_cid(match, "white")
            black = self.get_result_cid(match, "black")
            if white <= 0 or black <= 0:
                continue
            for team, other in [(white, black), (black, white)]:
                placed = boards.get((rnd, team), {})
                if (rnd, team) in done or len(placed) == 0:
                    continue
                done.add((rnd, team))
                size = max(teamsize, max(placed))
                # A game without a board takes the first board that is free
                free = [board for board in range(1, size + 1) if board not in placed]
                for board, cid in zip(free, sorted(unboarded.get((rnd, team), []))):
                    placed[board] = cid
                ooolist.append({"round": rnd, "oooteam": team, "otherteam": other,
                                "order": [placed.get(board, 0) for board in range(1, size + 1)]})
        return ooolist

    def build_forfeitedlist(self, tournament):
        # Tournament Service has no record of its own for a forfeited match. A team that
        # does not turn up has no games in the round, and the players of the other team
        # have forfeit wins without an opponent (Opnt=0, Res="+"). The match is written as
        # a forfeited match, as record 330 in TRF:
        #   {"type": "WZ" | "ZW" | "ZZ", "round": rnd, "white": team, "black": team}
        teamof = {player["cid"]: team["cid"] for team in tournament["competitors"] for player in team.get("cplayers", [])}
        games = {}  # (round, team) -> [(game, colour of the team's player)]
        for game in tournament["gameList"]:
            for col in ["white", "black"]:
                cid = self.get_result_cid(game, col)
                if cid in teamof:
                    games.setdefault((game["round"], teamof[cid]), []).append((game, col))
        forfeitedlist = []
        for match in tournament["matchList"]:
            rnd = match["round"]
            white = self.get_result_cid(match, "white")
            black = self.get_result_cid(match, "black")
            if white <= 0 or black <= 0:
                continue
            wgames = games.get((rnd, white), [])
            bgames = games.get((rnd, black), [])
            if any(self.get_result_cid(game, "white") > 0 and self.get_result_cid(game, "black") > 0
                   for game, col in wgames + bgames):
                continue  # at least one game was set up between the teams
            if len(wgames) == 0 and len(bgames) == 0:
                continue  # nothing is known about the match yet
            wins = {team: len(teamgames) > 0 and all(self.get_result_res(game, col) == "W" for game, col in teamgames)
                    for team, teamgames in [(white, wgames), (black, bgames)]}
            ftype = ("W" if wins[white] else "Z") + ("W" if wins[black] else "Z")
            if ftype == "WW":
                continue
            forfeitedlist.append({"type": ftype, "round": rnd, "white": white, "black": black})
        return forfeitedlist

    def update_team_pab(self, tournament):
        # Tournament Service gives a team's pairing-allocated bye (team Opnt=-1) a
        # game without an opponent (Opnt=-1) for each player, whose results add up to
        # the game points of the bye. As in TRF-2026 (record 320) the bye is a match
        # without games, and its game points go into the score system as match.PG.
        # Like TS Pts, the players' points then leave the bye out.
        pabs = {(match["round"], self.get_result_cid(match, "white"))
                for match in tournament["matchList"]
                if self.get_result_res(match, "white", None) == "P"}
        if not pabs:
            return
        teamof = {player["cid"]: team["cid"] for team in tournament["competitors"] for player in team.get("cplayers", [])}
        scoresystem = self.get_parameter(tournament, "scoreSystem", default={})
        gamepoints = {}
        games = []
        for game in tournament["gameList"]:
            cid = self.get_result_cid(game, "white")
            key = (game["round"], teamof.get(cid, 0))
            if self.get_result_cid(game, "black") <= 0 and key in pabs:
                gamepoints[key] = gamepoints.get(key, Decimal("0.0")) + self.get_score(scoresystem["game"], game, "white")
            else:
                games.append(game)
        tournament["gameList"] = games
        values = sorted(set(gamepoints.values()))
        if len(values) > 1:
            self.put_warning("The pairing-allocated byes have different game points: "
                             + ", ".join(str(value) for value in values) + ", " + str(values[-1]) + " used")
        if values:
            # The bye gets points of its own, as record 320 gives them
            match = scoresystem["match"]
            points = match.get("P", "D")
            while not isinstance(points, Decimal):
                points = match[points]
            match["P"] = points
            match["PG"] = values[-1]
        return

    def update_player_points(self, tournament):
        # A player's points are computed from his games. The TS attribute Pts is
        # only computed when TS needs it (a result list, an export), so a file saved
        # during the tournament may hold an old value. The points count the games
        # up to the current round.
        scoresystem = self.get_parameter(tournament, "scoreSystem", default={})["game"]
        currentround = tournament.get("currentRound", 0)
        points = {cid: Decimal("0.0") for cid in self.pcompetitors}
        for game in tournament["gameList"]:
            if game["round"] > currentround:
                continue
            for color in ["white", "black"]:
                cid = self.get_result_cid(game, color)
                if cid in points:
                    points[cid] += self.get_score(scoresystem, game, color)
        for cid, competitor in self.pcompetitors.items():
            competitor["gamePoints"] = points[cid]
        return

    def update_tournament_teamcompetitors(self, tournament):
        if not self.get_parameter(tournament, "teamTournament"):
            return
        self.sort_team_players(tournament)
        current = self.current_id
        matchlist =  tournament["matchList"]
        g2m = games2matches.games2matches(self, tournament, {"current_id": self.current_id,
                                                             "forfeitedlist": self.build_forfeitedlist(tournament),
                                                             "ooolist": self.build_ooolist(tournament)})
        matches = g2m.merge_matches()
        for key, tmatch in matches.items():
            if tmatch["id"] > current:
                matchlist.append(tmatch)
        self.current_id = g2m.get_current_id()
        return


    # sort_team_players
    # The players of each team are listed in the order they were read. Sort them by
    # the board order ("order", TS "Table") in their profiles, both the profile ids
    # in event.teams and the player competitors (cplayers) of each team competitor.
    # Players without an order are kept, in read order, after those with one.

    def sort_team_players(self, tournament):
        def key(pid):
            order = self.pid[pid].get("order", 0) if pid in self.pid else 0
            return (order <= 0, order)
        for team in self.chessjson["event"]["teams"]:
            team["players"].sort(key=key)
        for team in tournament["competitors"]:
            team.get("cplayers", []).sort(key=lambda player: key(player.get("profileId", 0)))
        return

    # ==============================
    #
    # Read tournament player in TS file
    #
    def parse_ts_player(self, player, tournament, rank):
        profile = {"id": 0, "rating": [
            {"list": "Local", "rating": 0, "kFactor": 0, "category": ""},
            {"list": "FIDE", "rating": 0, "kFactor": 0, "category": ""},
            {"list": "Rapid", "rating": 0, "kFactor": 0, "category": ""},
            {"list": "Blitz", "rating": 0, "kFactor": 0, "category": ""}
            ], 
            "other": {}
        }
        competitor = {"cid": 0}
        self.parse_ts_player_attrib(player.attrib, profile, competitor)
        profileid = competitor["profileId"] = self.append_profile(profile)
        if competitor.get("teamName", "") != "":
            competitor["teamId"] = self.append_team(competitor["teamName"], profileid)
        elif "rank" not in competitor or competitor.get("rank", 0) == 0:
            competitor["rank"] = rank
        results = player[0]
        playerno = competitor["cid"] if "cid" in competitor else 0
        if playerno == 0:
            playerno = len(self.pcompetitors) + 1
        self.pcompetitors[playerno] = competitor
        for game in results:
            if game.tag == "Game":
                self.parse_ts_game(game, tournament["gameList"], playerno, False)
            else:
                self.print_warning("parse_ts player, result key: " + game.tag + " not matched")
        return

    def parse_ts_player_attrib(self, attrib, profile, competitor):
        for key, value in attrib.items():
            if key == "StartNo":
                competitor["cid"] = helpers.parse_int(value)
            elif key == "Available":
                competitor["present"] = value == "Y"
            elif key == "Teamname":
                competitor["teamName"] = helpers.ascii_name(value)
            elif key == "Group":
                profile["other"]["group"] = value
            elif key == "Federation":
                profile["federation"] = value
            elif key == "Pts":
                competitor["gamePoints"] = helpers.parse_float(value)
            elif key == "Rank":
                trank = helpers.parse_int(value)
                if trank > 0:
                    competitor["rank"] = trank
            elif key == "Pmt":
                profile["other"]["pmt"] = value
            elif key == "Rcpt":
                pass
            elif key == "EnrSt":
                pass
            elif key == "EnrollDate":
                competitor["enrolled"] = helpers.parse_date(value)
            elif key == "Custom1":
                pass
            elif key == "Custom2":
                pass
            elif key == "Info":
                profile["other"]["info"] = value
            elif key == "Title":
                profile["fideTitle"] = value
            elif key == "Gn":
                profile["firstName"] = value
            elif key == "Ln":
                profile["lastName"] = value
            elif key == "Table":
                profile["order"] = helpers.parse_int(value)
            elif key == "GPgroup":
                pass
            elif key == "Born":
                birth = helpers.parse_date(value)
                profile["birth"] = birth if (len(birth) > 2 and birth[0:2] != "18") else ""
            elif key == "Club":
                profile["clubName"] = value
            elif key == "LocalID":
                profile["localId"] = helpers.parse_int(value)
            elif key == "LocalRating":
                profile["rating"][0] = {"list": "Local", "rating": helpers.parse_int(value)}
            elif key == "LocalGames":
                pass
            elif key == "FideId":
                profile["fideId"] = helpers.parse_int(value)
            elif key == "FideRating":
                profile["rating"][1] = {"list": "FIDE", "rating": helpers.parse_int(value)}
            elif key == "FideRapidRating":
                profile["rating"][2] = {"list": "Rapid", "rating": helpers.parse_int(value)}
            elif key == "FideBlitzRating":
                profile["rating"][3] = {"list": "Blitz", "rating": helpers.parse_int(value)}
            elif key == "FideGames":
                pass
            elif key == "FideRapidGames":
                pass
            elif key == "FideBlitzGames":
                pass
            elif key == "RatingFactor":
                profile["rating"][0]["kFactor"] = helpers.parse_int(value)
            elif key == "RapidRatingFactor":
                profile["rating"][2]["kFactor"] = helpers.parse_int(value)
            elif key == "BlitzRatingFactor":
                profile["rating"][3]["kFactor"] = helpers.parse_int(value)
            elif key == "BornYear":
                profile["yearBirth"] = helpers.parse_int(value)
            elif key == "MemberAsOf":
                pass
            elif key == "sex":
                profile["sex"] = (value + " ")[0:1]
            elif key == "Phone":
                profile["phone"] = value
            elif key == "Email":
                profile["email"] = value
            else:
                self.print_warning("parse_ts_player attrib: " + key + " not matched")
        profile["rating"] = [r for r in profile["rating"] if r["rating"] > 0]
        profile["fideName"] = helpers.ascii_name(profile["lastName"]) + ", " + helpers.ascii_name(profile["firstName"])  
        return

    def parse_ts_game(self, game, cresults, playerno, isteam):
        result = {"id": 0, "isTeam": isteam}
        myclr = "W"
        opponent = 0
        gres = "?"
        for key, value in game.attrib.items():
            if key == "Rd":
                result["round"] = helpers.parse_int(value)
            elif key == "Clr":
                myclr = value
            elif key == "Opnt":
                opponent = helpers.parse_int(value)
            elif key == "Res":
                gres = value
            elif key == "Table":
                result["board"] = helpers.parse_int(value)
            elif key == "PublishSerial":
                pass
            elif key == "Flt":
                pass
            elif key == "PGNdata":
                pass
            else:
                self.print_warning("parse_ts_game attrib: " + key + " not matched")

        res = self.parse_result(gres, opponent, isteam)
        if isteam and opponent == -1:
            res = "P"   # a team without an opponent has the pairing-allocated bye
        if myclr == "B":
            wr = {"cid": max(0, opponent)}
            br = {"cid": playerno, "result": res}
        else:
            wr = {"cid": playerno, "result": res}
            br = {"cid": max(0, opponent)}
        if "white" in result: 
            result["white"].update(wr)
        else:
            result["white"] = wr
        if "black" in result:
            result["black"].update(br)
        else:
            result["black"] = br
        result["played"] = ((gres == "1" or gres == "=" or gres == "0" or gres == "A") and opponent > 0) or (opponent == -1)
        if res != "U" and result["round"] <= self.currentround:
            self.append_result(cresults, result)
        return

    def parse_result(self, result, opponent, isteam):
        # if opponent == -1:
        #     if isteam == self.isteam:
        #         return 'P'
        if result in ("1", "+"):
            return "W"
        elif result in ("=", "d"):
            return "D"
        elif result == "0":
            return "L"
        elif result == "-":
            return "Z"
        elif result == "A":
            return "A"
        elif result == "?":
            return "U" if opponent == 0 else "A"
        return "U"

    # ==============================
    #
    # Read tournament team in TS file
    #
    def parse_ts_team(self, team, tournament, rank):
        teamProfile = {"id": 0, "other": {}}
        competitor = {"cid": 0, "rank": rank, "cplayers": []}
        self.parse_ts_team_attrib(team.attrib, teamProfile, competitor)
        tournament["competitors"].append(competitor)
        self.tcompetitors[teamProfile["teamName"]] = competitor
        results = team[0]
        for game in results:
            if game.tag == "Game":
                teamno = competitor["cid"]
                self.parse_ts_game(game, tournament["matchList"], teamno, True)
            else:
                self.print_warning("parse_ts team, result key: " + game.tag + " not matched")
        return

    def parse_ts_team_attrib(self, attrib, teamProfile, competitor):
        for key, value in attrib.items():
            if key == "StartNo":
                competitor["cid"] = helpers.parse_int(value)
            elif key == "Available":
                competitor["present"] = value == "Y"
            elif key == "Teamname":
                teamProfile["teamName"] = helpers.ascii_name(value)
            elif key == "Group":
                pass
            elif key == "Federation":
                teamProfile["federation"] = value
            elif key == "Pts":
                competitor["matchPoints"] = helpers.parse_float(value)
            elif key == "Rank":
                trank = helpers.parse_int(value)
                if trank > 0:
                    competitor["rank"] = trank
            elif key == "Pmt":
                pass
            elif key == "Rcpt":
                pass
            elif key == "EnrSt":
                pass
            elif key == "EnrollDate":
                pass
            elif key == "Custom1":
                pass
            elif key == "Custom2":
                pass
            elif key == "Info":
                teamProfile["other"]["info"] = value
            elif key == "TeamLeader":
                captain = {
                    "id": -1,
                    "fideId": 0,
                    "firstName": "",
                    "lastName": "",
                    "fideName": "",
                    "sex": "u",
                    "federation": "",
                    "fideOTitle": "",
                }
                if value != "":
                    self.parse_ts_arbiter(captain, value)
                teamProfile["captain"] = self.append_profile(captain)
            else:
                self.print_warning("parse_ts_team attrib: " + key + " not matched")
        return

    # ==============================
    #
    # Converters
    #
    def parse_ts_arbiter(self, arbiter, name):
        line = name.rstrip()
        if line[0:3] == "IA " or line[0:3] == "FA ":
            arbiter["fideOTitle"] = line[0:2]
            arbiter["arbiter"] = line[0:2]
            line = line[3:]
        nameparts = line.split(",", 1)
        if len(nameparts) > 1:
            arbiter["lastName"] = nameparts[0].strip()
            arbiter["firstName"] = nameparts[1].strip()
        else:
            nameparts = line.split(" ")
            arbiter["lastName"] = " ".join(nameparts[-1:])
            arbiter["firstName"] = " ".join(nameparts[0:-1])
        arbiter["id"] = 0
        return

    def prepare_player_section(self, tournament):
        tournament["competitors"] = sorted(list(self.pcompetitors.values()), key=lambda g: (g["cid"]))

    def prepare_team_section(self, tournament):
        for key, competitor in self.pcompetitors.items():
            team = self.tcompetitors[competitor["teamName"]]
            team["cplayers"].append(competitor)
            # The team competitor refers to the team (event.teams) of its players
            if "teamId" not in team and "teamId" in competitor:
                team["teamId"] = competitor["teamId"]
            competitor.pop("teamName", None)

    def add_accelerated(self, tournament, baku_ga):
        if self.get_parameter(tournament, "acceleration", default="") == "BAKU2016":
            if "accelerated" not in tournament:
                tournament["accelerated"] = []
            acc = tournament["accelerated"]
            numrounds = self.get_parameter(tournament, "numRounds")
            accDrounds = (numrounds + 1)//2
            accWrounds = (accDrounds + 1)//2
            scoresystem = self.get_parameter(tournament, "scoreSystem", default={})
            for (res, start, stop) in [("W", 1, accWrounds), ("D", accWrounds+1, accDrounds)]:
                gamepoints = scoresystem["game"][res]
                value = {
                    "matchPoints": scoresystem["match"].get(res, gamepoints),
                    "gamePoints": gamepoints,
                    "rounds": {"first": start, "last": stop},
                    "competitors": {"first": 1, "last": baku_ga},
                }
                acc.append(value)

    

# ============ Module test ==============
def dotest(name):
    print("==== " + name + " ====")
    root = "..\\..\\..\\..\\Nordstrandsjakk\\Turneringsservice\\"
    with open(root + name + "\\" + name + ".trx") as f:
        lines = f.read()
    tournament = ts2json()
    tournament.parse_file(lines)
    helpers.json_output(root + name + "\\" + name + ".jch", tournament.chessjson["event"])


def module_test():
    dotest("escc2018")
    dotest("h2023")
    dotest("hur22")
    dotest("ngpl23")
    dotest("elite19-20")
    dotest("nm_lag_19")
    dotest("nm_lag2022")
    dotest("test-half-point")
 
    
if __name__ == "__main__":
    module_test()
     
    