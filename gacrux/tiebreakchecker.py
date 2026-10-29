# -*- coding: utf-8 -*-
"""
Created on Mon Aug  7 16:48:53 2023
@author: Otto Milvang, sjakk@milvang.no
"""
import sys


if __name__[:7] == "gacrux." or __package__ is not None and __package__ == "gacrux":
    from gacrux import helpers
    from gacrux import version
    from gacrux.commonmain import commonmain
    from gacrux.trf2json import trf2json
    from gacrux.tiebreak import tiebreak
else:
    import helpers
    import version
    from commonmain import commonmain
    from trf2json import trf2json
    from tiebreak import tiebreak

# ==============================


class tiebreakchecker(commonmain):

    def __init__(self):
        super().__init__()
        ver = version.version()
        self.resultjson["origin"] =  self.origin = "tiebreakchecker ver. " + ver["version"]
        self.resultjson["filetype"] =  self.filetype = "Tiebreak"
        self.resulttype = "tiebreakResult"



    # read_command_line
    #   options:
    #   -c = check
    #   -i = input-file
    #   -o = output-file
    #   -f = file-format
    #   -b = encoding
    #   -e = tournament-number
    #   -n = number-of-rounds
    #   -p = use rules for tournament with pre-determined pairing (Round Robin)
    #   -s = use rules for swiss tournament
    #   -g = game-score
    #   -m = match-score
    #   -d = delimiter
    #   -r = sort on rank order
    #   -u = set rating for unrated players
    #   -t = tiebreak
    #   -v = verbose and debug
    #   -x = experimental

    def read_command_line(self):
        self.parser.add_argument(
            "-p",
            "--pre-determined",
            required=False,
            action="store_true",
            help="Use rules for tournament with pre-determined pairing",
        )
        self.parser.add_argument("-s", "--swiss", required=False, action="store_true", help="Use rules for swiss tournament")
        self.parser.add_argument("-u", "--unrated", required=False, default=None, help="rating for unrated players")
        self.parser.add_argument(
            "-t",
            "--tiebreak",
            required=False,
            nargs="*",
            default=[],
            # default=['PTS', 'DE'],
            help="Delimiter in output text",
        )
        self.read_common_command_line(self.origin, True)

        # Parse game-score and match-score
        for scoretype in ["game", "match"]:
            if scoretype + "_score" in self.params and self.params[scoretype + "_score"] is not None:
                scoresystem = {}
                for arg in self.params[scoretype + "_score"]:
                    for param in arg.split(","):
                        param = param.replace("=", ":")
                        args = param.split(":")
                        scoresystem[args[0]] = helpers.parse_float(args[1])
                self.params[scoretype + "_score"] = scoresystem


    def write_text_file(self, f, result, delimiter, decimal_point):
        if self.params["rank"]:
            sortorder = sorted(result["competitors"], key=lambda cmp: (cmp["rank"], cmp["cid"]))
            header = ["Rank", "StartNo"]
            field = ["rank", "cid"]
        else:
            sortorder = result.get("competitors", [])
            header = ["StartNo", "Rank"]
            field = ["cid", "rank"]
        line = header[0] + delimiter + header[1]
        for arg in self.params["tiebreak"]:
            line += delimiter + arg
        f.write(line + "\n")
        for competitor in sortorder:
            line = str(competitor[field[0]]) + delimiter + str(competitor[field[1]])
            for val in competitor["tiebreakScore"]:
                if decimal_point and "." in str(val):
                    line += delimiter + str(val).replace(".", decimal_point)
                else:
                    line += delimiter + str(val).replace("None", "-0")
            f.write(line + "\n")
        if self.params["check"]:
            f.write(f"Check: {result.get('check', True)}\n")

    def write_trf_file(self, result, tournamentno, verbose):
        trf = trf2json()
        event = self.chessfile.chessjson["event"]
        tournament = self.chessfile.get_tournament(self.tournamentno)
        # self.chj.put_regulation(tournament, "rankOrder", [tiebreak["desc"] for tiebreak in result["tiebreaks"]])
        # for (tb, comp) in zip(result["competitors"], tournament["competitors"]):
        #     comp["rank"] = tb["rank"]
        tb = {comp["cid"]: comp["rank"] for comp in result["competitors"]}
        for comp in tournament["competitors"]:
            comp["rank"] = tb.get(comp["cid"], None)
        data = trf.output_file(self.chessfile.chessjson["event"], tournamentno, verbose)
        return data


    def do_checker(self):
        params = self.params
        chessfile = self.chessfile
        if chessfile.get_status() == 0:
            tournament = chessfile.get_tournament(self.tournamentno)
            if self.tournamentno > 0:
                tb = tiebreak(tournament, params["current_round"], params)
                chessfile.result = tb.compute_tiebreaks(tournament, params)
            else:
                chessfile.result = {}
                tb = None
 

    def apply_result(self):
        params = self.params
        chessfile = self.chessfile
        if chessfile.get_status() == 0:
            if params["check"]:
                ok = chessfile.result.get("check", True)
                self.resultjson["status"]["code"] = 0 if ok else 1
        self.core = self.resultjson



# run program
if __name__ == "__main__":
    tbc = tiebreakchecker()
    code = tbc.common_main()
    sys.exit(code)
