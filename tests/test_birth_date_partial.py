# -*- coding: utf-8 -*-
"""
Birth dates are often partial: record 001 commonly carries only the year (1990 or
1990/00/00). A part that is not given must never be filled in -- dateutil fills a
missing month and day from today's date, so "1990" became "1990-12-07" on 7 December.

When both record 001 and a national rating record (NRS) give a birth date, the more
complete of the two is used, provided they agree on the parts both give. When they
disagree, record 001 is used and a warning is given.
"""
import pytest

from gacrux import helpers, trf2json


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1990", "1990"),
        ("1990/00/00", "1990"),
        ("1990/05/00", "1990-05"),
        ("1990/05/17", "1990-05-17"),
        ("1990-05", "1990-05"),
        ("May 1990", "1990-05"),
        ("17.05.1990", "1990-05-17"),
        ("1990      ", "1990"),
    ],
)
def test_parse_date_adds_no_missing_parts(text, expected):
    assert helpers.parse_date(text) == expected


def player_line(startno, birth):
    line = "001 %4d m    %-33s %4d %-3s %11d %-10s %4s %4d" % (
        startno, "Player, No%d" % startno, 2000, "ITA", 0, birth, "0.0", startno)
    assert line[69:79] == "%-10s" % birth
    return line


def nrs_line(startno, birth):
    line = "ITA %4d %-38s %4d %-3s %11s %-10s" % (startno, "", 1800, "", "", birth)
    assert line[69:79] == "%-10s" % birth
    return line


def convert(birth001, birthnrs):
    lines = [
        "012 Birth date test",
        "042 2027/04/24",
        "052 2027/04/26",
        "062 1",
        "072 1",
        "142 5",
        "172 ITA NRO",
        player_line(1, birth001),
    ]
    if birthnrs is not None:
        lines.append(nrs_line(1, birthnrs))
    chessfile = trf2json.trf2json()
    chessfile.parse_file("\n".join(lines), 0)
    profile = chessfile.chessjson["event"]["profiles"][0]
    warnings = chessfile.chessjson["status"].get("warning") or []
    return profile.get("birth", "").strip(), [w for w in warnings if "birth" in w]


@pytest.mark.parametrize(
    "birth001, birthnrs, expected",
    [
        ("1990", None, "1990"),                 # year only, nothing added
        ("1990/00/00", None, "1990"),
        ("1990", "1990/05/17", "1990-05-17"),   # NRS completes 001
        ("1990/00/00", "1990/05/00", "1990-05"),
        ("1990/05/17", "1990", "1990-05-17"),   # 001 is already more complete
        ("1990/05/00", "1990/05/17", "1990-05-17"),
        ("", "1990/05/17", "1990-05-17"),       # only NRS has it
        ("1990", "", "1990"),
    ],
)
def test_the_most_complete_birth_date_is_used(birth001, birthnrs, expected):
    birth, warnings = convert(birth001, birthnrs)
    assert birth == expected
    assert warnings == []


@pytest.mark.parametrize(
    "birth001, birthnrs",
    [
        ("1990", "1991/05/17"),
        ("1990/04/00", "1990/05/17"),
        ("1990/05/16", "1990/05/17"),
    ],
)
def test_conflicting_birth_dates_keep_record_001_and_warn(birth001, birthnrs):
    birth, warnings = convert(birth001, birthnrs)
    assert birth == helpers.parse_date(birth001)
    assert len(warnings) == 1


@pytest.mark.parametrize("birth001", ["1990", "1990/05/00", "1990/05/17"])
def test_trf_output_writes_the_birth_date_left_justified(birth001):
    chessfile = trf2json.trf2json()
    chessfile.parse_file("\n".join(["012 Birth date test", "062 1", "072 1", "142 5",
                                    player_line(1, birth001)]), 0)
    lines = chessfile.output_file(chessfile.chessjson["event"], 1, 0).splitlines()
    header = next(line for line in lines if line.startswith("### SSSS"))
    player = next(line for line in lines if line.startswith("001 "))
    assert header[69:79] == "YYYY/MM/DD"
    assert player[69:79] == "%-10s" % birth001


def test_trf_output_writes_no_invented_parts():
    out = trf2json.trf2json()
    assert out.trf_birth("1990") == "1990"
    assert out.trf_birth("1990-05") == "1990/05/00"
    assert out.trf_birth("1990-05-17") == "1990/05/17"
    assert out.trf_birth(None) == ""
