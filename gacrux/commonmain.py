# -*- coding: utf-8 -*-
"""
Created on Mon Aug  7 16:48:53 2023
@author: Otto Milvang, sjakk@milvang.no
"""
import argparse
import base64
import datetime
import io
import json
import os
import subprocess
import sys
import shutil

if __name__[:7] == "gacrux." or __package__ is not None and __package__ == "gacrux":
    from gacrux.gacruxexeptions import GacruxInputError, GacruxNoLegalPairing
    from gacrux import helpers
    from gacrux.chessjson import chessjson
    from gacrux.trf2json import trf2json
    from gacrux.ts2json import ts2json
else:
    from gacruxexeptions import GacruxInputError, GacruxNoLegalPairing
    import helpers
    from chessjson import chessjson
    from trf2json import trf2json
    from ts2json import ts2json

# ==============================


class commonmain:

    # constructor function
    def __init__(self):
        self.parser = argparse.ArgumentParser(epilog="Manual: https://www.gacrux.no/doc/GacruxSoftware.pdf")
        self.params = None
        self.filetype = "resultjson"
        self.resulttype = "chessjsonResult"
        self.origin = "checker, version 1.00"
        self.tournamentno = 1
        self.exit = False
        self.resultjson = {
            "filetype": self.filetype,
            "version": "1.0",
            "published": str(datetime.datetime.now())[0:19],
            "origin": self.origin,
            "options": self.params,
            "status": {"code": 0, "info": [], "error": []},
        }
        
        


    def printhelp(self):
        print("checker [options]")

    # error
    #   print error and exit

    def error(self, code, txt):
        resultjson = self.resultjson
        resultjson["status"]["code"] = code
        if isinstance(txt, list):
            resultjson["status"]["error"] = resultjson["status"]["error"] + txt 
        else:   
            resultjson["status"]["error"].append(txt)
        # if code >= 400 and code < 500:
        #     raise
        if code >= 400:
            if self.params["verbose"]:
                raise
            self.exit = True

    # read_command_line
    #   options:
    #   -@ = program
    #   -c = check
    #   -i = input-file
    #   -o = output-file
    #   -f = file-format
    #   -b = encoding
    #   -e = tournament-number
    #   -n = number-of-rounds
    #   -g = game-score
    #   -m = match-score
    #   -d = delimiter
    #   -v = verbose and debug
    #   -x = experimental

    helptxt = {
        "-c": "check mode",
        "-i": "path to input file",
        "-o": "path to output file",
        "-f": "filetype, JSON/TRF/TS, default use file-extention and then TRF",
        "-b": "encoding ascii, utf-8, cp1252 ...",
        "-e": "tournament number in file, start at 1",
        "-n": "current round, overrides file value",
        "-N": "Number of rounds, overrides file value",
        "-r": "Sort on rank order",
        "-d": "Delimiter in output text, T=tab, B=blank, S=semicolon, C=comma, txt=txt",
        "-D": "Decimal poinit in output text, P=period, C=comma, txt=txt",
        "-G" : "Point system for matches, default W:2.0,D:1.0,L:0.0,Z:0,P:1.0,U:1.0",
        "-M" : "Point system for games, default W:1.0,D:0.5,L:0.0,Z:0,P:1.0,U:0.5",
        "-x": "Add experimental stuff",
        "-v": "Verbose and debug",
        "-V": "Version",
    }

    def read_common_command_line(self, version, strict):
        parser = self.parser
        parser.add_argument("-c", "--check", required=False, action="count", default=0, help=self.helptxt["-v"])
        parser.add_argument("-i", "--input-file", required=False, default="-", help=self.helptxt["-i"])
        parser.add_argument("-o", "--output-file", required=False, default="-", help=self.helptxt["-o"]),
        parser.add_argument("-f", "--input-format", required=False, default="TRF", help=self.helptxt["-f"])
        parser.add_argument("-F", "--output-format", required=False, default="JSON", help=self.helptxt["-f"])
        parser.add_argument("-b", "--encoding", required=False, default="", help=self.helptxt["-b"])
        parser.add_argument("-e", "--tournament-number", required=False, default=str(self.tournamentno), help=self.helptxt["-e"])
        parser.add_argument("-n", "--current-round", type=int, default=-1, help=self.helptxt["-n"])
        parser.add_argument("-N", "--number-of-rounds", type=int, default=0, help=self.helptxt["-N"])
        parser.add_argument("-r", "--rank", required=False, action="store_true", help=self.helptxt["-r"])
        parser.add_argument("-G", "--game-score", required=False, nargs="*", help=self.helptxt['-G'])
        parser.add_argument("-M", "--match-score", required=False, nargs="*", help=self.helptxt['-M'])
        parser.add_argument("-d", "--delimiter", required=False, help=self.helptxt["-d"])
        parser.add_argument("-D", "--decimal-point", required=False, help=self.helptxt["-D"])
        parser.add_argument("-x", "--experimental", required=False, nargs="*", default=[], help=self.helptxt["-x"])
        parser.add_argument("-v", "--verbose", required=False, action="count", default=0, help=self.helptxt["-v"])
        parser.add_argument("-V", "--version", required=False, action="count", default=0, help=self.helptxt["-V"])

        if strict:
            self.params = params = vars(parser.parse_args())
        else:
            self.params = params = vars(parser.parse_known_args())
        # print(params)
        # JCH (Json Chess file) is the documented name of the JSON event format
        for key in ["input_format", "output_format"]:
            if isinstance(params.get(key), str) and params[key].upper() in ["JCH", "JSON"]:
                params[key] = "JSON"
        self.resultjson["options"] = self.params


        # Parse game-score and match-score
        for scoretype in ["game", "match"]:
            if scoretype + "_score" in params and params[scoretype + "_score"] is not None:
                scoresystem = {}
                for arg in params[scoretype + "_score"]:
                    for param in arg.split(","):
                        param = param.replace("=", ":")
                        args = param.split(":")
                        scoresystem[args[0]] = helpers.parse_float(args[1]) if args[1].replace('.','',1).isdigit() else args[1]
                params[scoretype + "_score"] = scoresystem
        if params.get("version", 0) > 0 or params.get("verbose", 0) > 0:
            print(version)
            if params["version"] > 0:
                sys.exit(0)
        return params


    def read_input_file(self):
        # Read an input file
        try:
            fileformat = self.params["input_format"]
            if fileformat == "JSON":
                    chessfile = chessjson()
                    charset = "utf-8"
            elif fileformat == "TRF":
                    chessfile = trf2json()
                    if "experimental" in self.params and "strict" in self.params["experimental"]:
                        chessfile.strict = True
                    charset = "latin1"

            elif fileformat == "TS":
                    chessfile = ts2json()
                    charset = "ascii"
            else:
                    chessfile = chessjson()
                    chessfile.put_status(403, "Error in file format: " + self.params["input_format"])

            self.chj = chessfile
            if len(self.params["encoding"]) > 0:
                charset = self.params["encoding"]

            if "input_file" not in self.params:
                self.error(402, "Missing parameter --input-file")
            if "output_file" not in self.params:
                self.error(403, "Missing parameter --output-file")
            if "base64" in self.params:
                base64code = base64.b64decode(self.params["base64"])
                lines = base64code.decode(charset)
            elif "jch" in self.params:
                lines = self.params["jch"]
            elif self.params["input_file"] == "-":
                sys.stdin.reconfigure(encoding=charset)
                f = sys.stdin
                lines = f.read()
                f.close()
            else:
                try:
                    with io.open(self.params["input_file"], mode="r", encoding=charset) as f:
                        lines = f.read()
                except:
                    chessfile.put_status(405, "Can't open file: " + self.params["input_file"])


            if lines[0] == "\xef" and lines[1] == "\xbb" and lines[2] == "\xbf":
                lines = lines[3:]
            chessfile.parse_file(lines, self.params["verbose"])
            if chessfile.chessjson["status"]["code"] > 400:
                self.error(chessfile.chessjson["status"]["code"], chessfile.chessjson["status"]["error"])
        except:
            filename = "(stdin)" if self.params["input_file"] == "-" else self.params["input_file"]
            chessfile.put_status(401, 'Error reading file: "' + filename + '"')
            raise


    def write_output_file(self):
        fileopen = False
        try:
            params = self.params
            chj = self.chj
            status = self.resultjson["status"]
            code = status["code"] if "code" in status else 501
            if code <= 2 and hasattr(chj, "result"):
                result = chj.result
            else:
                result = None

            if params["output_file"] == "-":
                f = sys.stdout
                if "base64" in params or "jch" in params:
                    f.write("Content-Type: application/json; charset=utf-8\r\n\r\n")
            else:
                f = open(params["output_file"], "w")
                fileopen = True
            # if params["check"] and self.core is not None:
            if result is not None:
                resultjson = self.resultjson
                resultjson[self.resulttype] = result
                fileformat = params["output_format"]
                if fileformat == "TXT" or "delimiter" in params and params["delimiter"] is not None:
                    delimiter = params["delimiter"] if params["delimiter"] is not None and len(params["delimiter"]) else "T"
                    printcheckstatus = 1 if delimiter[0] == "@" else 0
                    delimiter = delimiter       [printcheckstatus:]
                    tr = {"B": " ", "T": "\t", "C": ",", "S": ";", "P": "."}
                    if delimiter.upper() in tr:
                        delimiter = tr[delimiter.upper()]
                    decimal_point = params.get("decimal_point", None)
                    if decimal_point and decimal_point.upper() in ["C", "P"]:
                        decimal_point = tr[decimal_point.upper()]
                    if printcheckstatus:
                        f.write(str(code) + (delimiter + str(check) if len(delimiter) > 0 else "") + "\n")
                    if (code == 0 or code == 1 or code == 2) and len(delimiter) > 0:
                        self.write_text_file(f, result, delimiter, decimal_point)
                else:
                    if fileformat == "TRF":
                            data = self.write_trf_file(result, self.tournamentno, params["verbose"])
                            f.write(data)
                    elif fileformat == "JSON":
                            helpers.json_output(f, resultjson)
            else:
                fileformat = params["output_format"]
                if fileformat == "TRF":
                        trf = trf2json()
                        data = trf.output_file(chj.chessjson["event"], max(1, self.tournamentno), self.params["verbose"])
                        f.write(data)
                elif fileformat == "JSON":
                        helpers.json_output(f, chj.chessjson)
            if not params["output_file"] == "-":
                fileopen = False
                f.close()
        except:
            if fileopen:
                f.close()
            raise
        return chj.chessjson["status"]["code"]

    def write_trf_file(self, result, tournamentno, verbose):
        trf = trf2json()
        data = trf.output_file(result, tournamentno, verbose)
        return data

    def write_error_file(self):
        fileopen = False
        params = self.params if self.params is not None else []
        chessfile = self.chj
        try:
            status = chessfile.chessjson["status"]
            if params["output_file"] == "-":
                f = sys.stdout
                if "base64" in params or "jch" in params:
                    f.write("Content-Type: application/json; charset=utf-8\r\n\r\n")
            else:
                f = open(params["output_file"], "w")
                fileopen = True
        except:
            f = sys.stdout
            if "base64" in params or "jch" in params:
                f.write("Content-Type: application/json; charset=utf-8\r\n\r\n")
            
            # if params["check"] and self.core is not None:
        resultjson = self.resultjson
        #if "info" in chessfile.chessjson["status"]:
        #    resultjson["status"]["info"] =  resultjson["status"]["info"] + chessfile.chessjson["status"]["info"]
        #if "error" in chessfile.chessjson["status"]:
        #    resultjson["status"]["error"] =  resultjson["status"]["error"] + chessfile.chessjson["status"]["error"]
        delimiter = params.get("delimiter", "JSON") 
        if delimiter is None and params["output_format"] != "TXT":
            helpers.json_output(f, resultjson)
        else:
            f.write("### Error " + str(resultjson["status"]["code"]) + "\n\r")
            for elem in ["info", "error"]:
                if elem in resultjson["status"]:
                   for line in resultjson["status"][elem]:
                        f.write(line + "\r\n")
                

    def prepare_tournament(self):
        params = self.params
        if "tournament_number" not in self.params:
                raise
        self.tournamentno = helpers.parse_int(self.params["tournament_number"])
        if self.tournamentno < 0 or self.tournamentno > len(self.chj.chessjson["event"]["tournaments"]):
                raise
        for score in ["game", "match"]:
            if score + "_score" in params and params[score + "_score"] is not None:
                for arg in params[score + "_score"]:
                    self.chj.parse_score_system(score, arg)

        if self.tournamentno > 0:
            tournament = self.chj.get_tournament(self.tournamentno)
            methodlist = params["methodlist"] = [item for sublist in [ s.lower().split("-") for s in params.get("method", [""])] for item in sublist]
            if len(methodlist) > 0:
                self.chj.put_parameter(tournament, "pairingSystem", methodlist)
            if self.chj.get_parameter(tournament, "pairingSystem") is None:
                teamtournament = self.chj.get_parameter(tournament, "teamTournament", default=False)
                self.chj.put_parameter(tournament, "pairingSystem", ["fideteam"] if teamtournament else ["dutch"])
            methodlist = self.chj.get_parameter(tournament, "pairingSystem")
            if params["verbose"] > 0 and len(methodlist) > 0 and methodlist[0] != "":
                print("Pairing system: " + "-".join(methodlist))

            primary = [arg for arg in methodlist if arg in ["mp", "gp", "match", "game"]]
            if len(primary) > 0:
                self.chj.get_parameter(tournament, "scoreSystem", default={})["primary"] = primary[0]

            self.chj.put_parameter(tournament, "maxMeets", 
                                   max(1, int(self.params.get("maxmeets", "1")), 
                                       self.chj.get_parameter(tournament, "maxMeets", default=1)))
            if "double" in methodlist:
                self.chj.put_parameter(tournament, "maxMeets", 
                                       max(2, self.chj.get_parameter(tournament, "maxMeets", default=1)))

            if params.get("number_of_rounds", 0) > 0:
                self.chj.put_parameter(tournament, "numRounds", params["number_of_rounds"])
                # A command-line round count is an explicit schedule, just like
                # record 142, so the rules that need to know which round is the last one may read it.
            if "berger" in methodlist:
                numrounds = ((len(tournament["competitors"]) + 1) // 2 ) * 2 - 1
                if "double" in methodlist:
                    numrounds = numrounds * 2
                self.chj.put_parameter(tournament, "numRounds",  max(self.chj.get_numrounds(tournament), numrounds))

    def report_fault(self, code, txt):
        """Record one status for a fault, on both the chess file and the result object.

        common_main returns the chess file's status code, while a caller over HTTP reads
        the one on the result object. A fault written to only one of them is answered two
        different ways by the same run, so both are written here.
        """
        self.chj.put_status(code, txt)
        self.error(code, txt)

    def do_command(self, func, errcode, errtxt):
        """Run one stage of common_main and give a failure the status it deserves.

        Every command-line entry point drives its stages through here, so this mapping is
        the contract they all report by. gacruxexeptions.py sets out three conditions that
        are not variations of one another, and each one gets its own outcome:

        GacruxNoLegalPairing -> 505. This round of this tournament has no admissible
            pairing. That is a state of the tournament and not a defect of the engine: the
            rules do not guarantee that a field can be paired, and both C.04.3 art. 1.9.3
            and C.04.6 art. 3.3.3 leave the decision of what to do about it to the arbiter.
            505 stands beside 504, the other status meaning the round asked for cannot be
            paired. The exception names which bracket ran out, so its message is carried.

        GacruxInputError -> the status the reader already recorded for the malformation if
            there is one, and 401 otherwise -- the code trf2json itself records beside the
            GacruxInputError it raises, so one code carries one meaning wherever the fault
            is found. The exception carries a message written for the user (which article
            the file breaks, say), and that message is what is reported.

        GacruxInvariantError, and any exception nobody foresaw -> 510 "Program error",
            which is precisely what those are: an invariant violation is a bug in the
            engine, and an unclassified exception may be one.

        Two paths bypass the mapping. errcode 500 is read_command_line, which runs before
        there is a chess file to record a status on, so it re-raises; and --verbose
        re-raises everything, so that a developer gets the traceback instead of a code.
        """
        if self.exit:
            return
        params = self.params
        try:
            func()
        except GacruxNoLegalPairing as fault:
            if errcode == 500 or params["verbose"] > 0:
                raise
            self.report_fault(505, "This round cannot be paired: " + str(fault))
        except GacruxInputError as fault:
            if errcode == 500 or params["verbose"] > 0:
                raise
            # gacruxexeptions.py: "The reader will normally have recorded a status code
            # for it as well". Where it has, that status names the malformation more
            # precisely than the class of the exception can, and it comes with the
            # reader's own list of what was wrong with the file, so it is preferred.
            recorded = self.chj.chessjson["status"]
            if recorded["code"] > 0:
                self.error(recorded["code"], recorded["error"])
            else:
                # 401 wherever the malformation is found, and not the stage's own errcode:
                # GacruxInputError means the file is wrong, and a caller testing for that
                # should not have to know which stage noticed. See the reasoning in
                # tests/test_cli_fault_reporting.py.
                self.report_fault(401, str(fault))
        except Exception:
            # Exception, and not a bare except: KeyboardInterrupt and SystemExit are not
            # "an exception nobody foresaw" in a stage of the run, they are the user or
            # the interpreter stopping it, and they have to get out.
            if errcode == 500 or params["verbose"] > 0:
                raise
            if errcode < 500:
                self.chj.put_status(errcode, errtxt)
                self.error(510, "Program error")
            else:    
                stat = self.chj.chessjson["status"]
                if stat["code"] > 0:
                    self.error(stat["code"], stat["error"])
                self.error(errcode, errtxt)



    def log_command_line(self):
        # If GACRUX_LOGFILE is set, append "<ISO date-time> <command line>" to that file.
        # Logging must never stop the program, so any error here is ignored.
        logfile = os.environ.get("GACRUX_LOGFILE", "")
        if len(logfile) == 0:
            return
        try:
            stamp = datetime.datetime.now().isoformat(timespec="seconds")
            with open(logfile, "a", encoding="utf-8") as f:
                f.write(stamp + " " + subprocess.list2cmdline(sys.argv) + "\n")
        except Exception:
            pass

    def copy_inout_file(self, GACRUX_INOUT, filename):
        # If GACRUX_INPUT or GACRUX_OUTPUT is set, write "content" to that file.
        # Logging must never stop the program, so any error here is ignored.
        if GACRUX_INOUT != "GACRUX_INPUT" and GACRUX_INOUT != "GACRUX_OUTPUT":
            return
        inoutfile = os.environ.get(GACRUX_INOUT, "")
        if len(inoutfile) == 0 or inoutfile == "-":
            return
        try:
            shutil.copyfile(filename, inoutfile)
        except Exception:
            pass


    def common_main(self):
        self.log_command_line()
        # Read command line
        self.do_command(self.read_command_line, 500, "Bad command line")
        res = self.run_stages()
        params = self.params
        self.copy_inout_file("GACRUX_INPUT", params["input_file"])
        self.copy_inout_file("GACRUX_OUTPUT", params["output_file"])
        return res

    def run_stages(self):
        # Every stage after the command line, for a caller that has set self.params itself
        params = self.params
        self.do_command(self.read_input_file, 502, "Error when reading file: " + params["input_file"])
        self.do_command(self.prepare_tournament, 501, "Invalid parameter --tournament-number")
        self.do_command(self.do_checker, 481, 'Program error: "' + "unknown error" + '"')
        self.do_command(self.apply_result, 482, 'Program error: "' + "unknown error" + '"')
        self.do_command(self.write_output_file, 503, "Error when writing file: " + params["output_file"])
        if "DUMP" in params["experimental"]:
            self.chj.dumpresults()
        if self.exit:
            self.write_error_file()
        return self.chj.chessjson["status"]["code"]
