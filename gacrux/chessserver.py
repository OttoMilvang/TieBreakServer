#! /usr/bin/python3
# -*- coding: utf-8 -*-
"""
Created on Mon Oct 25 08:16:13 2024
@author: Otto Milvang, sjakk@milvang.no
"""
import json
import os
import sys

if __name__[:7] == "gacrux." or __package__ is not None and __package__ == "gacrux":
    from gacrux.convert import convert2jch
    from gacrux import helpers
    from gacrux.pairingchecker import pairingchecker
    from gacrux.tiebreakchecker import tiebreakchecker
    from gacrux import version
    from gacrux.commonmain import commonmain
else:
    from convert import convert2jch
    import helpers
    from pairingchecker import pairingchecker
    from tiebreakchecker import tiebreakchecker
    import version
    from commonmain import commonmain

"""
==============================
Request:
{
    "filetype": "convert request" | "tiebreak request" ,
    "version": "1.0",
    "origin": "<Free text>",
    "published": "<date on format 2018-08-14 05:07:44>",
    "options": {
        "service" : "convert" | tiebreak,
        "input_filename" : "<original file name>",
        "input_filetype": "TRF" | "TS" | < other known format >,
        "data": ["<lines with base 64 encoded file>"],
        "tournament_number": <0 or tournamentno to convert>,
        "current_round": <int>,
        "number_of_rounds": <int>,
        // parameters for tiebreaks
            "tiebreak" : [string list],
            "pre-determined" : true | false,
            "swiss" : true | false, 
            "unrated" : <rating for unrated players>,
        // parameters for pairing   
            "pairing" : true | false,
            "method" : "dutch",
            "top_color" : "white" | "black",
            "maxmeets" : <int>,
            "unpaired" : [<cid>, …],
            "analysis" : true | false,  }

    }
}

Response:
{
    "filetype": "convert response" | "tiebreak response",
    "version": "1.0",
    "origin": "chessserver ver. 1.04",
    "published": "2024-10-01 14:32:16",
    "status": {
        "code": 0,
        "error": []
    },
    "convertResult": {
        <Json chess file>
    }
    "tiebreakResult": {
        "check": false,
        "tiebreaks": [ … ],
        "competitors": [ {
            "cid": <cid>,
            "rank": <rank>,
            "tiebreakScore": [ … ],
            "boardPoints": { … },
            "tiebreakDetails": [{ … }, … ]
    }
}


"""


# Largest tournament (players or teams) the pairing service takes on a public web server.
# gacrux.webserver sets GACRUX_LOCAL for its own chessserver, and then there is no limit.
ONLINE_MAX_COMPETITORS = 60


class chessserver(commonmain):
    """Read one JSON request on stdin and run the service it names.

    The request is {"command": {...}} (or {"options": {...}}, as documented above).
    The service class (convert, tiebreak or pairing) does the whole run itself:
    it gets the same parameters as from its own command line, with the defaults
    of its own argument parser, and then the values from the request on top.
    """

    methods = {
         "convert":  convert2jch,
         "tiebreak": tiebreakchecker,
         "pairing":  pairingchecker
         }

    # names in the documented request format -> parameter names
    aliases = {
        "input_filename": "input_file",
        "input_filetype": "input_format",
    }

    def __init__(self):
        super().__init__()
        self.resultjson["origin"] = self.origin = "chessserver ver. " + version.version()["version"]
        self.tournamentno = 0
        self.baseclass = None

    def read_request(self):
        sys.stdin.reconfigure(encoding="utf-8")
        jsondata = json.loads(sys.stdin.read())
        command = jsondata.get("command", jsondata.get("options", {}))
        params = {}
        for key, value in command.items():
            key = key.replace("-", "_")
            params[self.aliases.get(key, key)] = value
        # documented format: the file as a list of base64 lines
        if "data" in params and "base64" not in params:
            data = params.pop("data")
            params["base64"] = "".join(data) if isinstance(data, list) else data
        return params

    def read_command_line(self):
        command = self.read_request()
        service = command.get("service", "convert")
        base = self.baseclass = self.methods.get(service, convert2jch)()

        # Defaults from the service's own argument parser, as for a command line with no options
        argv = sys.argv
        try:
            sys.argv = argv[:1]
            base.read_command_line()
        finally:
            sys.argv = argv
        params = base.params
        params.update(command)

        if "input_file" not in command:
            params["input_file"] = "request"
        if "input_format" not in command:
            params["input_format"] = helpers.getFileFormat(params["input_file"])
        elif params["input_format"].upper() in ["JCH", "JSON"]:
            params["input_format"] = "JSON"
        else:
            params["input_format"] = params["input_format"].upper()
        params["output_file"] = "-"
        # The command line gives these as text
        for key in ["tournament_number", "maxmeets", "top_color"]:
            if key in params and not isinstance(params[key], str):
                params[key] = str(params[key])
        for key in ["tiebreak", "method", "unpaired", "exchange", "experimental"]:
            if isinstance(params.get(key), str):
                params[key] = params[key].split()
        for key in ["check", "verbose", "pairing", "analysis"]:
            if isinstance(params.get(key), bool):
                params[key] = int(params[key])
        # This answer always goes to a web client, so it is never a traceback
        params["verbose"] = 0
        # Size limit for pairing on a public web server; never taken from the request
        params["max_competitors"] = 0 if os.environ.get("GACRUX_LOCAL") else ONLINE_MAX_COMPETITORS
        base.resultjson["options"] = params
        self.params = params
        return params

    def common_main(self):
        try:
            self.read_command_line()
        except Exception as fault:
            # No service to report through: answer with a status of our own
            self.resultjson["status"]["code"] = 500
            self.resultjson["status"]["error"].append("Bad request: " + str(fault))
            sys.stdout.write("Content-Type: application/json; charset=utf-8\r\n\r\n")
            helpers.json_output(sys.stdout, self.resultjson)
            return 500
        return self.baseclass.run_stages()


# run program
if __name__ == "__main__":
    jch = chessserver()
    code = jch.common_main()
    sys.exit(code)
