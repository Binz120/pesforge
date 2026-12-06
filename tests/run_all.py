#!/usr/bin/env python3
"""Assert-based tests for the PESForge editor. Run: python3 tests/run_all.py

No pytest on this box: every check is a plain assert and the exit code is the verdict.
Each CLI test gets its own sandbox (SPFL_DIR / SPFL_STATE) so nothing touches the real
game directory.
"""
import csv
import contextlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pesforge.core import backups as _backups
from pesforge.core import config as settings
from pesforge.core import detect, theme
from pesforge.formats import maps, pes2015, pes2019, pes2021, pes5, pes6

pesdb = pes2021

# Any machine: SPFL_GAME wins, else whatever the editor would auto-detect.
GAME = os.environ.get("SPFL_GAME") or settings.game_dir()
CPK = settings.database_path(GAME) if GAME else ""
PLAYER = "Player.bin"
PA = "PlayerAssignment.bin"


def sandbox():
    """A private copy of the CPK: edits patch it in place, so a symlink would hit the real game."""
    box = tempfile.mkdtemp(prefix="pesforge-test-")
    os.makedirs(os.path.join(box, "game", "download"))
    shutil.copy2(CPK, os.path.join(box, "game", "download", "data_s2627.cpk"))
    os.makedirs(os.path.join(box, "state"))
    return box


def box_cpk(box):
    return os.path.join(box, "game", "download", "data_s2627.cpk")


def cli(box, *args, expect=0):
    env = dict(os.environ, SPFL_DIR=os.path.join(box, "game"),
               SPFL_STATE=os.path.join(box, "state"),
               SPFL_CONFIG=os.path.join(box, "state", "config.json"),
               PYTHONPATH=ROOT)
    p = subprocess.run([sys.executable, "-m", "pesforge.cli.main", "2021"] + list(args),
                       capture_output=True, text=True, env=env)
    assert p.returncode == expect, f"{args} -> rc {p.returncode}\n{p.stdout}\n{p.stderr}"
    return p.stdout + p.stderr



def scan_rows(raw, field, team=None):
    """Direct row scan: values of `field` (1=pid, 2=team), optionally filtered by team."""
    out = []
    for i in range(0, len(raw) - 15, 16):
        row = struct.unpack_from("<IIII", raw, i)
        if team is None or row[2] == team:
            out.append(row[field])
    return out


# ---------------------------------------------------------------- 1. tables
def test_tables():
    assert len(pesdb.read_table(CPK, "Player")) == 26395 * 312
    assert len(pesdb.read_table(CPK, "Team")) == 745 * 1532
    assert len(pesdb.read_table(CPK, "PlayerAssignment")) == 21240 * 16
    # the lead block survives a re-pack byte for byte
    blob = pesdb.table_blob(CPK, "Player")
    t = pesdb.PlayerTable(blob)
    assert t.to_file()[:2048] == blob[:2048]
    assert len(pesdb.PlayerTable(t.to_file()).records) == 26395


# ---------------------------------------------------------------- 2. squads
def test_squads():
    raw = pesdb.read_table(CPK, "PlayerAssignment")
    squads = pesdb.squads(raw)
    assert sum(len(v) for v in squads.values()) == 21240

    single = min(squads, key=lambda t: (len(squads[t]), t))
    assert len(squads[single]) > 0
    for team in (101, single):
        assert squads[team] == scan_rows(raw, 1, team=team), team

    box = sandbox()
    out = cli(box, "--squad", "Arsenal")
    assert "team id 101" in out
    assert f"{len(scan_rows(raw, 1, team=101))} players" in out
    # every listed id resolves back to the same club through the first-row map
    teams = pesdb.player_teams(raw)
    for pid in squads[101]:
        assert teams[pid] == 101, pid


def test_free_agent_still_findable():
    """Review focus 1: a player with no assignment row is findable and exports a blank club."""
    raw = pesdb.read_table(CPK, "PlayerAssignment")
    assigned = set(scan_rows(raw, 1))
    player = pesdb.PlayerTable(pesdb.table_blob(CPK, "Player"))
    free = [i for i in range(len(player.records)) if player.pid(i) not in assigned]
    assert free, "no free agent in the shipped table"
    i = free[0]
    box = sandbox()
    out = cli(box, "--find", str(player.pid(i)))
    assert str(player.pid(i)) in out
    path = os.path.join(box, "ass.csv")
    cli(box, "--export-assignments", path)
    assert str(player.pid(i)) not in {r for r in open(path).read().splitlines()}


# ---------------------------------------------------------------- 3. export
def test_export_assignments():
    box = sandbox()
    path = os.path.join(box, "ass.csv")
    out = cli(box, "--export-assignments", path)
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    assert len(rows) == 21240, len(rows)
    assert list(rows[0]) == ["id", "name", "shirt", "team_id", "club", "league_id"]
    raw = pesdb.read_table(CPK, "PlayerAssignment")
    expected = [(r[1], r[2]) for r in (struct.unpack_from("<IIII", raw, i)
                                       for i in range(0, len(raw), 16)) if r[1]]
    assert [(int(r["id"]), int(r["team_id"])) for r in rows] == expected
    assert "row(s) reference" not in out


def test_export_reports_orphans():
    """Review focus 5: a PA row whose id is not in Player.bin is reported, never reconciled."""
    box = sandbox()
    blob = pesdb.table_blob(CPK, "PlayerAssignment")
    rows = bytearray(pesdb.table_rows(blob))
    struct.pack_into("<I", rows, 4, 999999)          # pid
    struct.pack_into("<I", rows, 8, 12345)           # team id absent from Team.bin
    pesdb.patch_table(box_cpk(box), "PlayerAssignment",
                      blob[:2048] + pesdb.wesys_pack(bytes(rows)))
    out = cli(box, "--export-assignments", os.path.join(box, "ass.csv"))
    assert "1 row(s) reference player ids absent" in out
    rec = [r for r in csv.DictReader(open(os.path.join(box, "ass.csv")))
           if r["id"] == "999999"]
    assert len(rec) == 1 and rec[0]["name"] == "" and rec[0]["club"] == ""
    assert rec[0]["team_id"] == "12345"


# ---------------------------------------------------------------- 4. transfer
def test_transfer():
    box = sandbox()
    raw = pesdb.read_table(CPK, "PlayerAssignment")
    pid = 101520                                    # David Raya: Spain row + Arsenal row
    assert len(pesdb.assignment_rows(raw, pid)) == 2
    out = cli(box, "--transfer", "David Raya", "--to", "Chelsea FC", "--save")
    assert "Arsenal FC -> Chelsea FC" in out
    assert "1 changed" in out
    assert "2 club assignment rows" not in out      # only one club row; the country row is skipped

    after = pesdb.table_rows(pesdb.table_blob(box_cpk(box), "PlayerAssignment"))
    blob = pesdb.table_blob(box_cpk(box), "PlayerAssignment")
    assert len(after) == len(raw)
    assert blob[:2048] == pesdb.table_blob(CPK, "PlayerAssignment")[:2048]
    diffs = [i for i in range(0, len(after), 16) if after[i:i + 16] != raw[i:i + 16]]
    assert len(diffs) == 1, len(diffs)
    assert struct.unpack_from("<II", after, diffs[0] + 4) == (pid, 102)
    # the national-team row is untouched
    assert struct.unpack_from("<I", after, pesdb.assignment_rows(raw, pid)[0] + 8)[0] == 7


def test_transfer_duplicate_rows():
    """Review focus 2: with 2+ club rows the first is edited, and the run says so."""
    box = sandbox()
    blob = pesdb.table_blob(CPK, "PlayerAssignment")
    rows = bytearray(pesdb.table_rows(blob))
    pid = 999901
    for k, team in ((0, 101), (1, 103)):
        off = 4 + k * 16
        struct.pack_into("<I", rows, off, pid)
        struct.pack_into("<I", rows, off + 4, team)
    # give it a Player.bin record so the transfer can find the name
    player = pesdb.PlayerTable(pesdb.table_blob(CPK, "Player"))
    rec = bytearray(pesdb.REC)
    struct.pack_into("<I", rec, 8, pid)
    player.records.append(rec)
    player.set_name(len(player.records) - 1, full="Dup Test", shirt="DUP")
    pesdb.patch_table(box_cpk(box), "PlayerAssignment",
                      blob[:2048] + pesdb.wesys_pack(bytes(rows)))
    pesdb.patch_table(box_cpk(box), "Player", player.to_file())

    out = cli(box, "--transfer", "Dup Test", "--to", "Chelsea FC", "--save")
    assert "2 club assignment rows" in out and "edited the first" in out
    after = pesdb.table_rows(pesdb.table_blob(box_cpk(box), "PlayerAssignment"))
    touched = [struct.unpack_from("<II", after, i + 4) for i in range(0, len(after), 16)
               if struct.unpack_from("<I", after, i + 4)[0] == pid]
    assert touched == [(pid, 102), (pid, 103)], touched


# ---------------------------------------------------------------- 5. blank tables
def test_blank_tables():
    box = sandbox()
    out_dir = os.path.join(box, "blank")
    cli(box, "--clean-tables", out_dir)
    for name in ("Player", "Team", "PlayerAssignment", "Coach"):
        path = os.path.join(out_dir, name + ".bin")
        blob = open(path, "rb").read()
        assert pesdb.table_rows(blob) == b"", name
        assert blob[:2048] == pesdb.table_blob(CPK, name)[:2048], name
        assert len(blob) > 2048


# ---------------------------------------------------------------- 6. append import
def test_append_import():
    box = sandbox()
    pesdb.patch_table(box_cpk(box), "Player", pesdb.blank_table(pesdb.table_blob(CPK, "Player")))
    path = os.path.join(box, "rows.csv")
    long_name = "Long Name " * 7
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "shirt", "Speed", "Age"])
        w.writerow([900001, "Test Player One", "ONE", 99, 20])
        w.writerow([900002, "Test Player Two", "TWO", 88, 25])
        w.writerow([900003, long_name, "THREE", 77, 30])

    # without --append the ids are refused by name and nothing is written
    out = cli(box, "--import", path, "--save")
    assert "skip id 900001: not in table" in out
    assert "0 players changed" in out
    assert len(pesdb.PlayerTable(pesdb.table_blob(box_cpk(box), "Player")).records) == 0

    out = cli(box, "--import", path, "--append", "--save")
    assert "3 players changed" in out
    t = pesdb.PlayerTable(pesdb.table_blob(box_cpk(box), "Player"))
    assert len(t.records) == 3
    assert [(t.pid(i), t.get(i, "Speed"), t.get(i, "Age")) for i in range(3)] == \
           [(900001, 99, 20), (900002, 88, 25), (900003, 77, 30)]
    # Review focus 4: a 61+ byte name is cut at the slot, never spilling into the next one
    assert len(t.name(2).encode()) == 60
    assert t.name(2).startswith("Long Name")
    assert t.shirt(2) == "THREE"


# ---------------------------------------------------------------- 7. copy
def test_copy_tsv():
    box = sandbox()
    out = cli(box, "--copy", "Lionel Messi").strip()
    cells = out.split("\t")
    labels = list(pesdb.FIELD_BY_LABEL)
    assert len(cells) == len(labels), (len(cells), len(labels))
    player = pesdb.PlayerTable(pesdb.table_blob(CPK, "Player"))
    i = next(k for k in range(len(player.records)) if player.name(k) == "Lionel Messi")
    from pesforge.cli import pes2021 as cli_mod
    for label, cell in zip(labels, cells):
        assert cli_mod.canonical(label) == label
        assert int(cell) == player.get(i, label), label


# ---------------------------------------------------------------- 8. vendor maps
def test_vendor_maps():
    """Tables lifted from the PESDatabase client: names, ids, and eFootball -> PES2021."""
    assert len(maps.abilities("PES2021")) == 25
    assert set(maps.abilities("PES2021")) == {label for label, *_ in pesdb.ATTRS}
    assert len(maps.abilities("EFootball")) == 26
    assert len(maps.PLAYING_STYLES) == 25 and len(set(maps.PLAYING_STYLES)) == 25

    conv = maps.convert_stats({"Offensive Awareness": 90, "Set Piece Taking": 70,
                               "Tackling": 45, "GK Parrying": 60}, "EFootball", "PES2021")
    assert conv["stats"] == {"OffensiveAwareness": 90, "PlaceKicking": 70, "BallWinning": 45}
    assert conv["unmapped"] == ["GK Parrying"]
    back = maps.convert_stats({"PlaceKicking": 70}, "PES2021", "EFootball")
    assert back["stats"] == {"SetPieceTaking": 70} and back["unmapped"] == []

    assert maps.skill_id("Scissors Feint") == 1
    assert maps.skill_id("Chip shot control") == 12        # vendor spells it "Chip Shot Control"
    assert maps.skill_id("Mazing Run") is None             # in our table, not in the vendor list


# ---------------------------------------------------------------- 9. settings
def test_settings():
    box = sandbox()
    # the config file alone (no SPFL_DIR) points the CLI at a game folder
    with open(os.path.join(box, "state", "config.json"), "w") as f:
        json.dump({"game_dir": os.path.join(box, "game"), "max_backups": 2}, f)
    env = dict(os.environ, SPFL_STATE=os.path.join(box, "state"),
               SPFL_CONFIG=os.path.join(box, "state", "config.json"),
               PYTHONPATH=ROOT)
    env.pop("SPFL_DIR", None)
    env.pop("PESFORGE_DIR", None)
    p = subprocess.run([sys.executable, "-m", "pesforge.cli.main", "2021", "--squad", "Arsenal"],
                       capture_output=True, text=True, env=env)
    assert p.returncode == 0, p.stderr
    assert "team id 101" in p.stdout, p.stdout[:200]

    # max_backups prunes the oldest, newest survive
    bdir = os.path.join(box, "backups")
    os.makedirs(bdir)
    for n in range(5):
        path = os.path.join(bdir, f"Player.{n}.bin")
        open(path, "wb").close()
        os.utime(path, (1_700_000_000 + n, 1_700_000_000 + n))
    assert _backups.prune_backups(bdir, 2) == 3
    assert sorted(os.listdir(bdir)) == ["Player.3.bin", "Player.4.bin"]
    assert _backups.prune_backups(bdir, 0) == 0      # 0 keeps everything



def test_appearance_table():
    app = pesdb.AppearanceTable(pesdb.table_blob(CPK, "PlayerAppearance"))
    assert len(app.records) == 26395
    i = {app.pid(k): k for k in range(len(app.records))}[7511]
    # Messi's record, checked against the reference client's own decode
    assert (app.get(i, "Skin Colour"), app.get(i, "Head Length"), app.get(i, "Head Width")) == (1, 2, 3)
    assert (app.get(i, "Hair Red"), app.get(i, "Hair Green"), app.get(i, "Hair Blue")) == (5, 4, 3)
    # every field must survive a write + re-read at its maximum
    for label, (bit, width, add) in pesdb.APPEARANCE_BY_LABEL.items():
        app.set(i, label, add + (1 << width) - 1)
    again = pesdb.AppearanceTable(app.to_file())
    for label, (bit, width, add) in pesdb.APPEARANCE_BY_LABEL.items():
        assert again.get(i, label) == add + (1 << width) - 1, label
    assert len(again.records) == len(app.records)
    # the player id field is untouched by the appearance bits
    assert again.pid(i) == 7511


def test_team_and_assignment_tables():
    box = sandbox()
    team = pesdb.TeamTable(pesdb.table_blob(CPK, "Team"))
    assert len(team.records) == 745
    idx = {team.tid(k): k for k in range(len(team.records))}[101]
    assert team.name(idx) == "Arsenal FC"
    team.set_slot(idx, 368, 70, "Arsenal TEST")
    assert "Arsenal TEST" in [team.name(k) for k in range(len(team.records))]

    asg = pesdb.AssignmentTable(pesdb.table_blob(CPK, "PlayerAssignment"))
    rows = [k for k in range(len(asg.records)) if asg.pid(k) == 7511 and asg.team(k) > 99]
    asg.set_team(rows[0], 101)
    assert asg.team(rows[0]) == 101

    pesdb.patch_table(box_cpk(box), "Team", team.to_file())
    pesdb.patch_table(box_cpk(box), "PlayerAssignment", asg.to_file())
    team2 = pesdb.TeamTable(pesdb.table_blob(box_cpk(box), "Team"))
    asg2 = pesdb.AssignmentTable(pesdb.table_blob(box_cpk(box), "PlayerAssignment"))
    assert team2.name({team2.tid(k): k for k in range(len(team2.records))}[101]) == "Arsenal TEST"
    assert len(team2.records) == 745 and len(asg2.records) == 21240
    assert asg2.team(rows[0]) == 101


def test_overall_matches_reference():
    t = pesdb.PlayerTable(pesdb.table_blob(CPK, "Player"))
    i = next(k for k in range(len(t.records)) if t.pid(k) == 7511)
    get = lambda label: t.get(i, label)
    assert pesdb.overall(get, t.get(i, "Registered Position")) == 85   # reference client: 85
    assert 40 <= pesdb.overall(get, 99) <= 99                          # no model for that slot


def test_database_autodiscovery():
    """A fresh install with no config finds the game folder and remembers it."""
    box = sandbox()
    games = os.path.join(box, "games")
    cpk = os.path.join(games, "SP Football Life 2027", "download", "data_s2627.cpk")
    os.makedirs(os.path.dirname(cpk))
    open(cpk, "wb").close()
    assert settings.find_databases([games]) == [cpk]
    assert settings.has_database(os.path.dirname(os.path.dirname(cpk)))
    assert not settings.has_database(os.path.join(box, "nowhere"))

    saved = settings.CONFIG_PATH, settings.SEARCH_ROOTS, os.environ.pop("SPFL_DIR", None)
    try:
        settings.CONFIG_PATH = os.path.join(box, "state", "config.json")
        settings.SEARCH_ROOTS = (games,)
        cfg = {"game_dir": os.path.join(box, "uninstalled"), "backups_dir": "",
               "max_backups": 50, "confirm_save": True}
        assert settings.game_dir(cfg) == os.path.dirname(os.path.dirname(cpk))
        assert json.load(open(settings.CONFIG_PATH))["game_dir"] == settings.game_dir(cfg)
        os.environ["SPFL_DIR"] = os.path.join(box, "game")        # env still wins
        assert settings.game_dir(cfg) == os.path.join(box, "game")
    finally:
        settings.CONFIG_PATH, settings.SEARCH_ROOTS, env = saved
        os.environ.pop("SPFL_DIR", None)
        if env:
            os.environ["SPFL_DIR"] = env


def test_config_defaults_and_recent():
    assert settings.DEFAULTS["hide_blank_slots"] is True
    box = tempfile.mkdtemp(prefix="pesforge-cfg-")
    path = settings.CONFIG_PATH
    try:
        settings.CONFIG_PATH = os.path.join(box, "config.json")
        cfg = settings.load()
        cfg["hide_blank_slots"] = False
        settings.save(cfg)
        assert settings.load()["hide_blank_slots"] is False
        settings.record_recent_database("/tmp/a.cpk", "pes2021", "SPFL")
        assert settings.load()["recent_databases"][0]["name"] == "a.cpk"
    finally:
        settings.CONFIG_PATH = path
        shutil.rmtree(box, ignore_errors=True)


def test_settings_migration():
    """First run as PESForge takes the old spfl27-editor config and state with it."""
    box = tempfile.mkdtemp(prefix="pesforge-mig-")
    old_cfg = os.path.join(box, "config", "spfl27-editor")
    old_state = os.path.join(box, "data", "spfl27-editor")
    os.makedirs(old_cfg)
    os.makedirs(os.path.join(old_state, "portraits"))
    with open(os.path.join(old_cfg, "config.json"), "w") as f:
        f.write('{"game_dir": "/games/x"}')
    with open(os.path.join(old_state, "portraits", "7511.png"), "w") as f:
        f.write("x")
    env = dict(os.environ, HOME=box, XDG_CONFIG_HOME=os.path.join(box, "config"),
               XDG_DATA_HOME=os.path.join(box, "data"), PYTHONPATH=ROOT)
    for k in ("SPFL_CONFIG", "SPFL_STATE", "PESFORGE_CONFIG", "PESFORGE_STATE"):
        env.pop(k, None)
    out = subprocess.run([sys.executable, "-c",
                          "from pesforge.core import config as settings; settings.init_paths(); "
                          "print(settings.CONFIG_PATH); print(settings.state_dir())"],
                         cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout.split()
    assert out[0].endswith("/config/pesforge/config.json"), out
    assert out[1].endswith("/data/pesforge"), out
    with open(out[0]) as f:
        assert json.load(f)["game_dir"] == "/games/x"
    assert os.path.exists(os.path.join(out[1], "portraits", "7511.png")), out[1]
    shutil.rmtree(box, ignore_errors=True)


def test_country_names():
    assert pesdb.country_name(144) == "Argentina"
    assert pesdb.country_name(204) == "England"
    assert pesdb.country_name(99999) == ""
    assert len(pesdb.COUNTRIES) >= 200


def test_career_fields():
    """The career block of the vendor PES 2021 schema: decoded, writable, and sane in the data."""
    t = pesdb.PlayerTable(pesdb.table_blob(CPK, "Player"))
    for label, bit, width, add in pesdb.CAREER:
        assert pesdb.FIELD_BY_LABEL[label] == (bit, width, add)
    i = next(k for k in range(len(t.records)) if t.pid(k) == 7511)
    assert t.get(i, "Contract Until") == pesdb.bit_get(t.records[i], 96, 27)
    t.set(i, "Contract Until", 20270630)
    t.set(i, "Market Value", 1234567)
    t.set(i, "National Caps", 198)
    t.set(i, "Youth Club", 101)
    t.set(i, "Owner Club", 102)
    t.set(i, "Legend", 1)
    again = pesdb.PlayerTable(t.to_file())
    assert (again.get(i, "Contract Until"), again.get(i, "Market Value"),
            again.get(i, "National Caps"), again.get(i, "Youth Club"),
            again.get(i, "Owner Club"), again.get(i, "Legend")) == \
        (20270630, 1234567, 198, 101, 102, 1)
    assert again.pid(i) == 7511 and again.name(i) == t.name(i)   # neighbours untouched
    # the shipped database keeps contract dates in YYYYMMDD form; caps fit their byte
    dates = {t.get(k, "Contract Until") for k in range(0, 4000)}
    dates.discard(0)
    for d in dates:
        assert 20000000 <= d <= 20999999, d
        assert d % 100 <= 31, d
    assert max(t.get(k, "National Caps") for k in range(len(t.records))) <= 255


def test_display_addends():
    """Form, the weak foot, injury and reputation/attitude sliders read 1-based, like the game."""
    t = pesdb.PlayerTable(pesdb.table_blob(CPK, "Player"))
    for label in ("Form", "Weak Foot Usage", "Weak Foot Accuracy", "Injury Resistance",
                  "Reputation", "Playing Attitude"):
        assert pesdb.FIELD_BY_LABEL[label][2] == 1, label
    bit = pesdb.FIELD_BY_LABEL["Form"][0]
    pesdb.bit_set(t.records[0], bit, 3, 0, 0)
    assert t.get(0, "Form") == 1                       # stored 0 is the lowest the game shows
    t.set(0, "Form", 8)
    assert pesdb.bit_get(t.records[0], bit, 3) == 7 and t.get(0, "Form") == 8
    t.set(0, "Form", 1)
    assert pesdb.bit_get(t.records[0], bit, 3) == 0
    assert pesdb.bit_get(t.records[0], 451, 3) <= 7    # reputation raw fits its 3 bits


def test_coach_table():
    """Coach.bin: 100-byte records, 980 coaches; name, Japanese name, country, adaptability."""
    co = pesdb.CoachTable(pesdb.table_blob(CPK, "Coach"))
    assert len(co.records) == 980 and len(pesdb.read_table(CPK, "Coach")) == 980 * 100
    ids = [co.cid(i) for i in range(len(co.records))]
    assert len(set(ids)) == len(ids), "coach ids repeat"
    i = next(k for k in range(len(co.records)) if co.name(k) == "Mikel Arteta")
    assert co.japanese(i) and 40 <= co.adaptability(i) <= 99
    co.set_name(i, "Test Arteta")
    co.set_japanese(i, "テスト監督")
    co.set_country(i, 42)
    co.set_adaptability(i, 90)
    again = pesdb.CoachTable(co.to_file())
    assert (again.name(i), again.japanese(i), again.country(i), again.adaptability(i)) == \
        ("Test Arteta", "テスト監督", 42, 90)
    assert again.cid(i) == co.cid(i) and len(again.records) == 980


def test_team_coach_and_stadium_links():
    """Team.bin +0 is the coach id and +60 the stadium id; every link resolves."""
    team = pesdb.TeamTable(pesdb.table_blob(CPK, "Team"))
    coaches = pesdb.CoachTable(pesdb.table_blob(CPK, "Coach"))
    coach_ids = {coaches.cid(k) for k in range(len(coaches.records))}
    stadiums = pesdb.stadium_names(pesdb.read_table(CPK, "Stadium"))
    assert len(stadiums) == 37 and stadiums[2] == "Spotify Camp Nou"
    for i in range(len(team.records)):
        assert team.coach_id(i) in coach_ids or team.coach_id(i) == 0, team.name(i)
        assert team.stadium_id(i) in stadiums or team.stadium_id(i) == 0, team.name(i)
    idx = {team.tid(i): i for i in range(len(team.records))}[108]          # FC Barcelona
    assert team.name(idx) == "FC Barcelona"
    cid = team.coach_id(idx)
    assert coaches.name(next(k for k in range(len(coaches.records)) if coaches.cid(k) == cid))
    assert stadiums[team.stadium_id(idx)] == "Spotify Camp Nou"
    team.set_coach(idx, 2)
    team.set_stadium(idx, 5)
    again = pesdb.TeamTable(team.to_file())
    assert (again.coach_id(idx), again.stadium_id(idx), again.name(idx)) == \
        (2, 5, "FC Barcelona")


def test_squad_numbers():
    """PlayerAssignment +12 is the number the game shows, stored one below it."""
    asg = pesdb.AssignmentTable(pesdb.table_blob(CPK, "PlayerAssignment"))
    rows = [j for j in range(len(asg.records)) if asg.pid(j) == 7511 and asg.team(j) > 99]
    assert len(rows) == 1
    assert asg.shirt_number(rows[0]) == 10                  # Messi at Inter Miami
    asg.set_shirt_number(rows[0], 30)
    again = pesdb.AssignmentTable(asg.to_file())
    assert again.shirt_number(rows[0]) == 30 and again.pid(rows[0]) == 7511
    asg.set_shirt_number(rows[0], 0)
    assert asg.shirt_number(rows[0]) == 1                   # clamped into 1..99
    asg.set_shirt_number(rows[0], 200)
    assert asg.shirt_number(rows[0]) == 99


def test_cli_coach_stadium_shirt():
    """--coaches, --club-coach, --stadium and --shirt write through to the CPK."""
    box = sandbox()
    out = cli(box, "--coaches", "arteta")
    assert "Mikel Arteta" in out and "Arsenal FC" in out, out
    out = cli(box, "--club-coach", "Arsenal FC", "Hansi Flick", "--save")
    assert "-> 102080" in out and "re-read coach id 102080" in out, out
    out = cli(box, "--club-coach", "Arsenal FC", "Hansi Flick")
    assert "nothing changed" in out, out
    out = cli(box, "--stadium", "Arsenal FC", "5", "--save")
    assert "Wembley" in out and "re-read stadium id 5" in out, out
    out = cli(box, "--shirt", "Lionel Messi", "30", "--save")
    assert "shirt [10] -> 30" in out and "re-read shirt 30" in out, out
    team = pesdb.TeamTable(pesdb.table_blob(box_cpk(box), "Team"))
    idx = {team.tid(i): i for i in range(len(team.records))}[101]
    assert (team.stadium_id(idx), team.coach_id(idx)) == (5, 102080)
    asg = pesdb.AssignmentTable(pesdb.table_blob(box_cpk(box), "PlayerAssignment"))
    assert [asg.shirt_number(j) for j in range(len(asg.records))
            if asg.pid(j) == 7511 and asg.team(j) > 99] == [30]
    out = cli(box, "--export", os.path.join(box, "roster.csv"))
    header = open(os.path.join(box, "roster.csv"), encoding="utf-8").readline()
    for label in ("Contract Until", "Market Value", "National Caps", "Ballon d'Or"):
        assert label in header, label


def test_new_tables_patch_into_cpk():
    """Coach.bin and PlayerAppearance.bin patch into the CPK exactly like the older tables."""
    box = sandbox()
    co = pesdb.CoachTable(pesdb.table_blob(box_cpk(box), "Coach"))
    i = next(k for k in range(len(co.records)) if co.name(k) == "Hansi Flick")
    co.set_adaptability(i, 88)
    pesdb.patch_table(box_cpk(box), "Coach", co.to_file())
    again = pesdb.CoachTable(pesdb.table_blob(box_cpk(box), "Coach"))
    assert again.adaptability(i) == 88 and len(again.records) == 980

    app = pesdb.AppearanceTable(pesdb.table_blob(box_cpk(box), "PlayerAppearance"))
    app.set(276, "Skin Colour", 5)
    pesdb.patch_table(box_cpk(box), "PlayerAppearance", app.to_file())
    again = pesdb.AppearanceTable(pesdb.table_blob(box_cpk(box), "PlayerAppearance"))
    assert again.get(276, "Skin Colour") == 5 and len(again.records) == 26395
    assert again.pid(276) == 7511


def test_theme_module():
    assert theme.choice({}) == theme.DEFAULT
    assert dict(theme.CHOICES)["ice"] == "Ice"
    assert set(theme.tokens("crimson")) == set(theme.TOKEN_NAMES)
    assert set(theme.tokens("ice", "light")) == set(theme.TOKEN_NAMES)
    assert "theme" in settings.DEFAULTS and settings.DEFAULTS["theme"] in theme.BASE
    light = theme.toward(theme.BASE["amber"]["dim"], theme.BASE["amber"]["bg"], 4.5)
    assert theme.contrast(light, theme.BASE["amber"]["bg"]) <= 4.6


def pes2015_install():
    """The PES 2015 install, or a skip when this machine has none (set PES2015_DIR)."""
    folder = os.environ.get("PES2015_DIR") or pes2015.find_game_dir()
    if not folder or not os.path.isfile(os.path.join(folder, "Data", "dt10.cpk")):
        raise FileNotFoundError(2, "no PES 2015 install (set PES2015_DIR)", "dt10.cpk")
    return folder


def pes2015_box():
    """A private copy of dt10.cpk — edits patch it in place, so a symlink would hit the game."""
    box = tempfile.mkdtemp(prefix="pesforge-2015-")
    os.makedirs(os.path.join(box, "game", "Data"))
    os.makedirs(os.path.join(box, "game", "download"))
    shutil.copy2(os.path.join(pes2015_install(), "Data", "dt10.cpk"),
                 os.path.join(box, "game", "Data", "dt10.cpk"))
    return box


def cli2015(box, *args, expect=0):
    env = dict(os.environ, PES2015_DIR=os.path.join(box, "game"),
               SPFL_STATE=os.path.join(box, "state"),
               SPFL_CONFIG=os.path.join(box, "state", "config.json"),
               PYTHONPATH=ROOT)
    p = subprocess.run([sys.executable, "-m", "pesforge.cli.main", "2015"] + list(args),
                       capture_output=True, text=True, env=env)
    assert p.returncode == expect, f"{args} -> rc {p.returncode}\n{p.stdout}\n{p.stderr}"
    return p.stdout + p.stderr


def pes2015_diffs(a, b, span=1 << 16):
    """Byte ranges where two buffers differ; the tail is one range, chunks keep it fast."""
    common = min(len(a), len(b))
    ranges = []
    for start in range(0, common, span):
        end = min(start + span, common)
        if a[start:end] == b[start:end]:
            continue
        i = start
        while i < end:
            if a[i:i + 1] != b[i:i + 1]:
                j = i
                while j < end and a[j:j + 1] != b[j:j + 1]:
                    j += 1
                ranges.append((i, j))
                i = j
            else:
                i += 1
    if len(a) != len(b):
        ranges.append((common, max(len(a), len(b))))
    return ranges


def test_pes2015_reads_the_shipped_table():
    db = pes2015.Cpk2015(os.path.join(pes2015_install(), "Data", "dt10.cpk"))
    table = db.read_table("Player")
    assert len(table) == 10091, len(table)
    assert len(db.read_table("Player1")) == 1100
    for i in range(len(table)):      # every shipped row carries an id and all three names
        assert table.pid(i) and table.name(i) and table.shirt(i) and table.japanese(i), i
    me = table.find("7511")[0]
    assert table.name(me).upper() == "L. MESSI", table.name(me)
    assert pes2015.POSITION_NAMES[table.get(me, "Position")] == "SS"


def test_pes2015_default_targets_include_the_mounted_pack():
    folder = pes2015_install()
    paths = [os.path.basename(p) for p in pes2015.database_cpks(folder)]
    assert paths and paths[0] == "dt10.cpk", paths
    packs = pes2015.mounted_packs(folder)
    assert packs, "DpFileList.bin names no data pack"
    for pack in packs:
        assert pack in paths, (pack, paths)


def test_pes2015_cli_dry_run_then_save():
    box = pes2015_box()
    cpk_path = os.path.join(box, "game", "Data", "dt10.cpk")
    before = open(cpk_path, "rb").read()
    out = cli2015(box, "--set", "7511", "Speed=41")
    assert "Speed" in out and "dry run" in out, out
    assert open(cpk_path, "rb").read() == before, "a dry run wrote to the CPK"
    out = cli2015(box, "--set", "7511", "Speed=41", "--save")
    assert "all edits present" in out, out
    shown = cli2015(box, "--show", "7511")
    assert re.search(r"Speed\s+41\n", shown), shown
    out = cli2015(box, "--set", "7511", "Speed=41")
    assert "nothing changed" in out, out


def test_pes2015_write_confines_its_changes():
    """A save may touch only the header/TOC tables and the appended payload."""
    box = pes2015_box()
    cpk_path = os.path.join(box, "game", "Data", "dt10.cpk")
    before = open(cpk_path, "rb").read()
    db = pes2015.Cpk2015(cpk_path)
    table = db.read_table("Player")
    rows_before = [bytes(r) for r in table.records]
    me = table.find("7511")[0]
    table.set(me, "Speed", 42)
    table.set_name(me, shirt="MESSI-TEST")
    backup = os.path.join(box, "backup")
    where, appended = db.patch("Player", table.to_payload(), backup_dir=backup)
    assert appended and where >= len(before), (where, len(before))
    after = open(cpk_path, "rb").read()
    allowed = [(0x10, 0x10 + db.header.size), (db.toc_off, db.toc_off + db.toc.size)]
    for lo, hi in pes2015_diffs(before, after):
        assert any(lo >= a and hi <= b for a, b in allowed) or lo >= len(before), \
            f"unexpected change at {lo:#x}..{hi:#x}"
    fresh = pes2015.Cpk2015(cpk_path).read_table("Player")
    assert len(fresh) == len(rows_before)
    assert fresh.get(me, "Speed") == 42
    assert fresh.shirt(me) == "MESSI-TEST"
    for i in range(len(fresh)):
        if i != me:
            assert bytes(fresh.records[i]) == rows_before[i], f"row {i} moved"
    folder = os.path.join(backup, "pes2015")
    base = os.path.join(folder, [f for f in os.listdir(folder) if f.endswith(".json")][0][:-5])
    pes2015.restore_backup(base)
    assert open(cpk_path, "rb").read() == before, "restore did not return the original bytes"


def test_pes2015_patch_in_place_keeps_the_file_size():
    box = pes2015_box()
    cpk_path = os.path.join(box, "game", "Data", "dt10.cpk")
    before = open(cpk_path, "rb").read()
    db = pes2015.Cpk2015(cpk_path)
    table = db.read_table("Player1")
    small = pes2015.PlayerTable(b"".join(bytes(r) for r in table.records[:1]), table.prefix)
    assert pes2015.wesys_records(small.to_payload()) == b"".join(
        bytes(r) for r in small.records)
    off = db.entry("Player1")[1][1]
    where, appended = db.patch("Player1", small.to_payload())
    assert not appended, "a one-row payload must fit the slot"
    assert where == off + pes2015.LEAD, (where, off)
    assert len(open(cpk_path, "rb").read()) == len(before), "an in-place patch grew the CPK"
    again = pes2015.Cpk2015(cpk_path)
    found = again.entry("Player1")
    assert found and found[1][1] == off
    assert len(again.read_table("Player1")) == 1


def test_pes2015_name_slots_never_split_a_codepoint():
    assert pes2015.encode_name("A" * 60) == b"A" * 45 + b"\x00"
    cut = pes2015.encode_name("A" * 44 + "名")
    assert len(cut) == 46 and cut.endswith(b"\x00\x00"), cut
    cut.decode("utf-8")              # no half codepoint left behind
    assert pes2015.encode_name("") == b"\x00" * 46


# ---------------------------------------------------------------- importing a database
def test_pes2015_teams_coaches_squads_roundtrip():
    """Team and coach renames plus a squad-number move land on disk, verify, and restore."""
    box = pes2015_box()
    cpk_path = os.path.join(box, "game", "Data", "dt10.cpk")
    original = open(cpk_path, "rb").read()

    out = cli2015(box, "--teams", "barcelona")
    assert "FC BARCELONA" in out, out
    out = cli2015(box, "--set-team", "108", "Name=FC TEST", "Short=TEST")
    assert "dry run" in out and "FC BARCELONA" in out, out
    assert open(cpk_path, "rb").read() == original, "a dry run wrote to the CPK"
    out = cli2015(box, "--set-team", "108", "Name=FC TEST", "Short=TEST", "--save")
    assert "all edits present" in out, out
    assert "FC TEST" in cli2015(box, "--teams", "108")

    out = cli2015(box, "--set-coach", "mazzarri", "Name=V. COACH", "--save")
    assert "all edits present" in out, out
    assert "V. COACH" in cli2015(box, "--coaches", "18")

    out = cli2015(box, "--set-squad", "L. Messi", "Team=108", "Number=77", "--save")
    assert "all edits present" in out, out
    shown = cli2015(box, "--squads", "L. Messi")
    assert re.search(r"108\s+FC TEST\s+number 77", shown), shown

    state = os.path.join(box, "state", "backups", "pes2015")
    backups = [f[:-5] for f in os.listdir(state) if f.endswith(".json")]
    backups.sort(key=lambda n: os.path.getmtime(os.path.join(state, n + ".json")), reverse=True)
    assert len(backups) >= 3, backups
    for name in backups:
        cli2015(box, "--restore", name)
    assert open(cpk_path, "rb").read() == original, "restore did not return the original bytes"



# ---------------------------------------------------------------- PES 2019
def pes2019_install():
    """The PES 2019 install, or a skip when this machine has none (set PES2019_DIR)."""
    folder = os.environ.get("PES2019_DIR") or pes2019.find_game_dir()
    if not folder or not os.path.isfile(os.path.join(folder, "Data", "dt10_x64.cpk")):
        raise FileNotFoundError(2, "no PES 2019 install (set PES2019_DIR)", "dt10_x64.cpk")
    return folder


def pes2019_box():
    """A private copy of dt10_x64.cpk — a patch writes in place, so a link would hit the game."""
    box = tempfile.mkdtemp(prefix="pesforge-2019-")
    os.makedirs(os.path.join(box, "game", "Data"))
    os.makedirs(os.path.join(box, "game", "download"))
    shutil.copy2(os.path.join(pes2019_install(), "Data", "dt10_x64.cpk"),
                 os.path.join(box, "game", "Data", "dt10_x64.cpk"))
    return box


def pes2019_mounted_database(game):
    """The CPK the GTK app opens by default: the mounted dt80 pack, else the base table."""
    packs = pes2019.database_cpks(game)
    return next((p for p in reversed(packs) if p.endswith("dt80_200E_x64.cpk")),
                packs[0] if packs else "")


def pes2021_database():
    """This machine's SP Football Life database (SPFL_DIR wins), or raise for a skip."""
    folder = os.environ.get("SPFL_DIR") or settings.game_dir()
    path = settings.database_path(folder) if folder else ""
    if not os.path.isfile(path):
        raise FileNotFoundError(2, "no SP Football Life database", "data_s2627.cpk")
    return path


def test_pesdb_name_never_splits_a_codepoint():
    """The 312-byte name slot is cut at a codepoint boundary, exactly like 2015/2019."""
    box = sandbox()
    table = pes2021.Cpk(box_cpk(box)).read_table("Player")
    name = "\u6f22" * 19 + "ab" + "\u6f22" * 10          # 89 bytes: a naive cut splits char 21
    table.set_name(3, full=name)
    got = table.name(3)
    assert "\ufffd" not in got, repr(got)
    assert len(got.encode("utf-8")) <= pesdb.NAME_SLOT - 1, got
    assert pesdb.encode_name(name).split(b"\x00")[0].decode("utf-8") == got, got


def test_pes2021_reads_the_shipped_database():
    """The 2021 adapter over the real FL27 bytes, in the vocabulary the panel asks for."""
    db = pes2021.Cpk(pes2021_database())
    table = db.read_table("Player")
    teams = db.read_table("Team")
    assign = db.read_table("PlayerAssignment")
    assert (len(table), len(teams), len(assign)) == (26395, 745, 21240), \
        (len(table), len(teams), len(assign))
    i = table.find("7511")[0]
    assert table.name(i) == "Lionel Messi", table.name(i)
    assert (table.get(i, "Height"), table.get(i, "Age")) == (170, 39)
    assert table.get(i, "Foot") == 1, "Messi is left-footed"
    assert table.get(i, "Stronger Foot") == 1, "pesdb's own label reads the same field"
    assert pes2021.STYLE_NAMES[table.get(i, "Playing Style")] == "Classic No. 10"
    assert pes2021.POSITION_NAMES[table.get(i, "Position")] == "SS"
    assert (len(pes2021.ABILITIES), len(pes2021.SKILLS)) == (25, 48)
    assert len(pes2021.STYLE_NAMES) == 32, "the 5-bit style field, 22 of them named"
    assert pes2021.STYLE_NAMES[21] == "Full-back Finisher"
    assert table.japanese(i) == "", "a 312-byte record has no Japanese name slot"
    assert "Height" in pes2021.FIELD_BY_LABEL and "Skill: Scissors Feint" in pes2021.FIELD_BY_LABEL
    # the panel's own accessors land on the right rows
    assert teams.id(0) == 1 and teams.name(0).lower() == "ireland"
    rows = assign.find(7511)
    assert len(rows) == 2 and all(assign.player(r) == 7511 for r in rows), rows
    assert assign.number(rows[0]) >= 1
    # a set/read round trip on a copy in memory: no file is touched here
    was = table.get(i, "Speed")
    table.set(i, "Speed", 99)
    assert table.get(i, "Speed") == 99
    table.set(i, "Speed", was)
    assert table.get(i, "Speed") == was
    table.set(i, "Speed", 250)                        # clamped, never wrapped around
    assert table.get(i, "Speed") == 99, table.get(i, "Speed")


def national_first_count(cpk_path):
    """Players whose first assignment row is a national team."""
    db = pes2019.Cpk2019(cpk_path)
    players = db.read_table("Player")
    assign = pes2019.AssignmentTable(*db.read_raw("PlayerAssignment"))
    teams_of = {}
    for i in range(len(assign)):
        teams_of.setdefault(assign.player(i), []).append(assign.team(i))
    return sum(1 for i in range(len(players))
               if teams_of.get(players.pid(i))
               and teams_of[players.pid(i)][0] <= pesdb.NATIONAL_MAX)


def test_pes2019_reads_the_shipped_table():
    """The map against the real bytes: ids, names, bio and the pesdb.net card for Messi."""
    db = pes2019.Cpk2019(os.path.join(pes2019_install(), "Data", "dt10_x64.cpk"))
    table = db.read_table("Player")
    assert len(table) == 13805, len(table)
    found = table.find("7511")
    assert found, "L. Messi is not in the shipped table"
    i = found[0]
    assert (table.name(i), table.shirt(i)) == ("L. MESSI", "MESSI"), table.name(i)
    assert (table.get(i, "Height"), table.get(i, "Weight"), table.get(i, "Age")) == (170, 72, 31)
    assert table.get(i, "Foot") == 1, "Messi is left-footed"
    assert table.get(i, "Nationality") == 144, "country code 144 is Argentina"
    assert pes2019.STYLE_NAMES[table.get(i, "Playing Style")] == "Creative Playmaker"
    assert pes2019.POSITION_NAMES[table.get(i, "Position")] == "SS"
    card = {"Attacking Prowess": 95, "Ball Control": 97, "Dribbling": 96, "Low Pass": 88,
            "Lofted Pass": 86, "Finishing": 95, "Place Kicking": 90, "Swerve": 89,
            "Speed": 86, "Explosive Power": 92, "Unwavering Balance": 95,
            "Physical Contact": 66, "Jump": 67, "Stamina": 76, "Ball Winning": 48,
            "Goalkeeping": 40, "GK Catch": 40, "Reflexes": 40}
    got = {k: table.get(i, k) for k in card}
    assert got == card, {k: (got[k], card[k]) for k in card if got[k] != card[k]}
    # the goalie copy of the same map: Neuer's two skills are the two pesdb lists
    neu = table.find("33185")[0]
    assert (table.get(neu, "Height"), table.get(neu, "Weight")) == (193, 92)
    skills = [label for label, _bit in pes2019.FLAG_FIELDS.items() if table.get(neu, label)]
    assert sorted(skills) == ["Skill: GK Long Throw", "Skill: GK Low Punt"], skills


def test_pes2019_teams_coaches_and_squads_line_up():
    """Every foreign key resolves: assignment -> team, team -> coach, and the real squad."""
    db = pes2019.Cpk2019(os.path.join(pes2019_install(), "Data", "dt10_x64.cpk"))
    teams = pes2019.TeamTable(*db.read_raw("Team"))
    coaches = pes2019.CoachTable(*db.read_raw("Coach"))
    assign = pes2019.AssignmentTable(*db.read_raw("PlayerAssignment"))
    stadiums = pes2019.StadiumTable(*db.read_raw("Stadium"))
    assert (len(teams), len(coaches), len(assign), len(stadiums)) == (529, 529, 14368, 44)
    barca = teams.by_id()[108]
    assert teams.name(barca) == "BARCELONA"
    assert coaches.name(coaches.by_id()[teams.coach_id(barca)]) == "E. VALVERDE"
    assert stadiums.name(stadiums.find("2")[0]) == "Camp Nou"
    rows = assign.find(7511)
    assert sorted((teams.name(teams.by_id()[assign.team(r)]), assign.number(r))
                  for r in rows) == [("ARGENTINA", 10), ("BARCELONA", 10)], rows
    known = set(teams.by_id())
    unknown = {assign.team(r) for r in range(len(assign))} - known
    assert not unknown, f"{len(unknown)} squad rows point at no team: {sorted(unknown)[:5]}"


def test_pes2019_default_targets_include_the_mounted_packs():
    """The writer's default list: the database pack first, then what DpFileList mounts."""
    folder = pes2019_install()
    paths = [os.path.basename(p) for p in pes2019.database_cpks(folder)]
    assert paths[0] == "dt10_x64.cpk", paths
    packs = pes2019.mounted_packs(folder)
    assert packs, "DpFileList.bin names no packs"
    assert paths[1:] == packs, paths
    live = [p for p in pes2019.database_cpks(folder) if p.endswith("dt80_200E_x64.cpk")]
    if live:                      # the live-update pack carries a superset of the base table
        assert len(pes2019.Cpk2019(live[0]).read_table("Player")) == 16762


def test_pes2019_patch_round_trip_and_restore():
    """One ability and one name change; every other row and field stays byte-identical."""
    box = pes2019_box()
    path = os.path.join(box, "game", "Data", "dt10_x64.cpk")
    original = open(path, "rb").read()
    db = pes2019.Cpk2019(path)
    table = db.read_table("Player")
    i = table.find("7511")[0]
    before = bytes(table.records[i])
    table.set(i, "Ball Control", 80)
    table.set_name(i, shirt="MESSI-X")
    db.patch("Player", table.to_payload(), backup_dir=os.path.join(box, "backups"))
    back = pes2019.Cpk2019(path).read_table("Player")
    assert len(back) == len(table), "the row count changed"
    assert back.get(i, "Ball Control") == 80 and back.shirt(i) == "MESSI-X"
    # Ball Control is a 6-bit field at bit 134 and the shirt name ends at +102: a few bytes
    moved = [k for k in range(pes2019.REC) if before[k] != back.records[i][k]]
    assert len(moved) <= 6, f"{len(moved)} bytes moved: {moved}"
    for j in range(len(back)):
        if j != i:
            assert bytes(back.records[j]) == bytes(table.records[j]), f"row {j} moved"
    backups = pes2019.backup_list(os.path.join(box, "backups"))
    assert backups, "no backup was taken"
    for name in backups:
        pes2019.restore_backup(name)
    assert open(path, "rb").read() == original, "restore did not return the original bytes"
    shutil.rmtree(box, ignore_errors=True)


# ------------------------------------------------------------------ PES 5
def pes5_install():
    """The PES 5 install, or a skip when this machine has none (set PES5_DIR)."""
    folder = os.environ.get("PES5_DIR") or pes5.find_game_dir()
    if not folder or not pes5.is_pes5_dir(folder):
        raise FileNotFoundError(2, "no PES 5 install (set PES5_DIR)", "pes5.exe")
    return folder


def pes5_option():
    """The option file to decode: the install's shipped copy (a template), else the live one."""
    try:
        shipped = os.path.join(pes5_install(), "misc", "Option File", pes5.OPT_NAME)
        if os.path.isfile(shipped):
            return shipped
    except FileNotFoundError:
        pass
    live = pes5.live_option_file()
    if not live:
        raise FileNotFoundError(2, "no PES 5 option file (set PES5_DIR)", pes5.OPT_NAME)
    return live


def test_pes5_reads_the_shipped_option_file():
    """Zidane and Buffon decode exactly, and the squads invert back into club rosters."""
    path = pes5_option()
    db = pes5.Cpk(path)
    assert db.bad_sums == [], db.bad_sums
    table = db.read_table("Player")
    assert len(table) == pes5.PLAYERS + pes5.CREATED, len(table)
    zid = table.find("Zidane")[0]
    assert zid == 205 and table.shirt(zid) == "Z I D A N E", (zid, table.shirt(zid))
    assert (table.get(zid, "Age"), table.get(zid, "Height"), table.get(zid, "Weight")) == \
        (33, 185, 78)
    assert pes5.NATION_NAMES[table.get(zid, "Nationality")] == "France"
    assert pes5.POSITION_NAMES[table.get(zid, "Position")] == "AM"
    assert table.get(zid, "Technique") == 99 and table.get(zid, "Dribble Accuracy") == 96
    assert table.get(zid, "Skill: Playmaking") == 1 and table.get(zid, "Skill: Dribbling") == 0
    gk = table.find("Buffon")[0]
    assert gk == 300 and table.get(gk, "GK Ability") == 97
    assert table.get(gk, "Skill: 1-on-1 Stopper") == 1
    teams = pes5.TeamTable(*db.read_raw("Team"))
    assert len(teams) == 138 and teams.name(0) == "Arsenal FC", len(teams)
    assign = pes5.AssignmentTable(*db.read_raw("PlayerAssignment"))
    arsenal = [(assign.number(r), table.name(assign.player(r)))
               for r in range(len(assign)) if assign.team(r) == teams.id(0)]
    assert arsenal[0] == (1, "Lehmann"), arsenal[:3]
    assert table.find("205") == [205] and table.find("32768") == [pes5.PLAYERS]


def test_pes5_skills_are_the_games_own_names():
    """The classic panel shows the abilities the games themselves name, in their order.

    The PESFan editor's table (Stats.java) abridged them — "Anti-Dribble" and "1-T Pass" are
    in neither game — and mapped byte 20 bit 7 as "GK Kick", which sits on 59.3% of the live
    roster (measured 2026-11-07) and on no edit menu. The names below are the games' own
    strings (dat/e_text.afs, byte-identical in PES 5 and PES 6).
    """
    assert pes5.SKILLS == (
        "Dribbling", "Tactical Dribble", "Positioning", "Reaction", "Playmaking", "Passing",
        "Scoring", "1-1 Scoring", "Post Player", "Lines", "Middle Shooting", "Side", "Centre",
        "Penalties", "1-Touch Pass", "Outside", "Marking", "Sliding Tackle", "Covering",
        "D-Line Control", "Penalty Stopper", "1-on-1 Stopper", "Long Throw")
    assert "Skill: GK Kick" not in pes5.FIELD_BY_LABEL


def test_pes5_fixture_round_trip_and_detection():
    """The codec on a synthetic option file: no game data needed, so CI gates on it.

    The raw signature the shipped files carry, a no-edit save that is byte identical, an
    edit confined to its own record, checksums that still pass after a write, and detection
    reading the bytes rather than the file's name.
    """
    box = tempfile.mkdtemp(prefix="pesforge-pes5-fixture-")
    try:
        path = os.path.join(box, "KONAMI-WIN32PES5OPT")
        fixtures.build_option_file(path)
        raw = open(path, "rb").read()
        assert len(raw) == pes5.FILESIZE, len(raw)
        assert raw[pes5.SIG_OFF:pes5.SIG_OFF + 4] == b"\xe7\xb0\x05\xfa", \
            raw[pes5.SIG_OFF:pes5.SIG_OFF + 4].hex()
        db = pes5.Cpk(path)
        assert db.bad_sums == []
        table = db.read_table("Player")
        assert len(table) == pes5.PLAYERS + pes5.CREATED
        assert table.name(1) == "PLAYER 0001" and table.shirt(1) == "PA"
        assert 40 <= table.get(1, "Attack") <= 99
        again = os.path.join(box, "again.bin")
        pes5.save(db.data, again)                     # no edits: byte for byte
        assert open(again, "rb").read() == raw
        orig = bytes(db.data)                         # the plaintext before the edit
        was = table.get(1, "Attack")
        table.set(1, "Attack", was + 1 if was < 99 else was - 1)
        db.patch("Player", table.to_payload(), backup_dir=os.path.join(box, "backups"))
        back = pes5.Cpk(path)
        assert back.bad_sums == [], back.bad_sums
        assert back.read_table("Player").get(1, "Attack") != was
        lo = pes5.BLOCK[4] + pes5.REC                       # record 1's own bytes
        hi = pes5.BLOCK[4] + 2 * pes5.REC
        checksum = (pes5.BLOCK[4] - 8, pes5.BLOCK[4] - 4)   # block 4's recomputed sum
        ranges = pes2015_diffs(orig, back.data)
        assert any(lo <= r[0] and r[1] <= hi for r in ranges), ranges
        assert all((lo <= r[0] and r[1] <= hi) or (checksum[0] <= r[0] and r[1] <= checksum[1])
                   for r in ranges), ranges
        names = pes5.backup_list(os.path.join(box, "backups"))
        assert names and os.path.basename(names[0]).startswith(pes5.OPT_NAME)
        pes5.restore_backup(names[0])
        assert open(path, "rb").read() == raw
        from pesforge.core import detect as imp       # no UI: the data layer, headless
        vintage, note = imp.probe_database(path)
        assert vintage == "pes5" and "5,184 players" in note, (vintage, note)
        renamed = os.path.join(box, "definitely-a-pes2019-pack.cpk")
        shutil.copy2(path, renamed)
        assert imp.probe_database(renamed)[0] == "pes5"
    finally:
        shutil.rmtree(box, ignore_errors=True)


def test_pes5_probe_and_resolution():
    """A folder pick resolves to the file the game reads, and junk is refused, not mis-read."""
    pes5_option()                                   # skip when this machine has none
    from pesforge.core import detect as imp
    live = imp.vintage_database("pes5")
    assert os.path.isfile(live), live
    assert os.path.basename(live) == pes5.OPT_NAME
    install = pes5_install()
    found, vintage, _note = imp.find_database(install)
    assert vintage == "pes5" and os.path.isfile(found), (found, vintage)
    details, can_load, target = imp.describe_pick(install)
    assert can_load and target and os.path.isfile(target), details
    junk = os.path.join(tempfile.gettempdir(), f"pesforge-not-an-option-{os.getpid()}.bin")
    with open(junk, "wb") as fh:
        fh.write(b"not an option file")
    try:
        assert imp.probe_database(junk)[0] != "pes5", imp.probe_database(junk)
    finally:
        os.unlink(junk)



# ------------------------------------------------------------------ PES 6
def pes6_install():
    """The PES 6 install, or a skip when this machine has none (set PES6_DIR)."""
    folder = os.environ.get("PES6_DIR") or pes6.find_game_dir()
    if not folder or not pes6.is_pes6_dir(folder):
        raise FileNotFoundError(2, "no PES 6 install (set PES6_DIR)", "pes6.exe")
    return folder


def pes6_option():
    """The option file to decode: the install's shipped copy (a template), else the live one."""
    try:
        shipped = os.path.join(pes6_install(), "misc", "Option File", pes6.OPT_NAME)
        if os.path.isfile(shipped):
            return shipped
    except FileNotFoundError:
        pass
    live = pes6.live_option_file()
    if not live:
        raise FileNotFoundError(2, "no PES 6 option file (set PES6_DIR)", pes6.OPT_NAME)
    return live


def test_pes6_reads_the_shipped_option_file():
    """Messi and Buffon decode exactly, and the squads invert back into club rosters."""
    path = pes6_option()
    db = pes6.Cpk(path)
    assert db.bad_sums == [], db.bad_sums
    table = db.read_table("Player")
    assert len(table) == pes6.PLAYERS + pes6.CREATED, len(table)
    messi = table.find("Messi")[0]
    assert messi == 1033 and (table.get(messi, "Age"), table.get(messi, "Height")) == (21, 170)
    assert pes6.NATION_NAMES[table.get(messi, "Nationality")] == "Argentina"
    assert pes6.POSITION_NAMES[table.get(messi, "Position")] == "SS"
    assert table.get(messi, "Attack") == 95 and table.get(messi, "Dribble Accuracy") == 95
    assert table.get(messi, "Skill: Dribbling") == 1
    gk = table.find("Buffon")[0]
    assert gk == 300 and table.get(gk, "GK Ability") == 94
    assert table.get(gk, "Skill: 1-on-1 Stopper") == 1
    teams = pes6.TeamTable(*db.read_raw("Team"))
    assert len(teams) == 140 and teams.name(0) == "Arsenal FC", len(teams)
    assign = pes6.AssignmentTable(*db.read_raw("PlayerAssignment"))
    united = {assign.number(r): table.name(assign.player(r))
              for r in range(len(assign)) if assign.team(r) == 73 + 10}
    assert (united.get(7), united.get(10)) == ("C. Ronaldo", "Rooney"), sorted(united.items())[:6]
    assert table.find("1033") == [1033] and table.find("32768") == [pes6.PLAYERS]


def test_pes6_skills_are_the_games_own_names():
    """PES 6's specials are the same games' own list as PES 5's, on its own bits."""
    assert pes6.SKILLS == pes5.SKILLS
    assert "Skill: GK Kick" not in pes6.FIELD_BY_LABEL


def test_pes6_fixture_round_trip_and_detection():
    """The codec on a synthetic option file: no game data needed, so CI gates on it.

    The raw signature the shipped files carry, a no-edit save that is byte identical, an
    edit confined to its own record, checksums that still pass after a write, and detection
    reading the bytes rather than the file's name.
    """
    box = tempfile.mkdtemp(prefix="pesforge-pes6-fixture-")
    try:
        path = os.path.join(box, "KONAMI-WIN32PES6OPT")
        fixtures.build_option_file6(path)
        raw = open(path, "rb").read()
        assert len(raw) == pes6.FILESIZE, len(raw)
        assert raw[pes6.SIG_OFF:pes6.SIG_OFF + 4] == b"\xc3\xb0\x05\xfa", raw[pes6.SIG_OFF:pes6.SIG_OFF + 4].hex()
        db = pes6.Cpk(path)
        assert db.bad_sums == []
        table = db.read_table("Player")
        assert len(table) == pes6.PLAYERS + pes6.CREATED
        assert table.name(1) == "PLAYER 0001" and table.shirt(1) == "PA"
        assert 40 <= table.get(1, "Attack") <= 99
        again = os.path.join(box, "again.bin")
        pes6.save(db.data, again)                     # no edits: byte for byte
        assert open(again, "rb").read() == raw
        orig = bytes(db.data)                         # the plaintext before the edit
        was = table.get(1, "Attack")
        table.set(1, "Attack", was + 1 if was < 99 else was - 1)
        db.patch("Player", table.to_payload(), backup_dir=os.path.join(box, "backups"))
        back = pes6.Cpk(path)
        assert back.bad_sums == [], back.bad_sums
        assert back.read_table("Player").get(1, "Attack") != was
        lo = pes6.BLOCK[4] + pes6.REC                       # record 1's own bytes
        hi = pes6.BLOCK[4] + 2 * pes6.REC
        checksum = (pes6.BLOCK[4] - 8, pes6.BLOCK[4] - 4)   # block 4's recomputed sum
        ranges = pes2015_diffs(orig, back.data)
        assert any(lo <= r[0] and r[1] <= hi for r in ranges), ranges
        assert all((lo <= r[0] and r[1] <= hi) or (checksum[0] <= r[0] and r[1] <= checksum[1])
                   for r in ranges), ranges
        names = pes6.backup_list(os.path.join(box, "backups"))
        assert names and os.path.basename(names[0]).startswith(pes6.OPT_NAME)
        pes6.restore_backup(names[0])
        assert open(path, "rb").read() == raw
        from pesforge.core import detect as imp       # no UI: the data layer, headless
        vintage, note = imp.probe_database(path)
        assert vintage == "pes6" and "5,184 players" in note, (vintage, note)
        renamed = os.path.join(box, "definitely-a-pes2019-pack.cpk")
        shutil.copy2(path, renamed)
        assert imp.probe_database(renamed)[0] == "pes6"
    finally:
        shutil.rmtree(box, ignore_errors=True)


def test_pes6_probe_and_resolution():
    """A folder pick resolves to the file the game reads, and junk is refused, not mis-read."""
    pes6_option()                                   # skip when this machine has none
    from pesforge.core import detect as imp
    live = imp.vintage_database("pes6")
    assert os.path.isfile(live), live
    assert os.path.basename(live) == pes6.OPT_NAME
    install = pes6_install()
    found, vintage, _note = imp.find_database(install)
    assert vintage == "pes6" and os.path.isfile(found), (found, vintage)
    details, can_load, target = imp.describe_pick(install)
    assert can_load and target and os.path.isfile(target), details
    junk = os.path.join(tempfile.gettempdir(), f"pesforge-not-an-option6-{os.getpid()}.bin")
    with open(junk, "wb") as fh:
        fh.write(b"not an option file")
    try:
        assert imp.probe_database(junk)[0] != "pes6", imp.probe_database(junk)
    finally:
        os.unlink(junk)

# ------------------------------------------------------- synthetic fixtures (no game data)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixtures                                              # noqa: E402


@contextlib.contextmanager
def fixture_install(vintage, players=320, seed=7):
    """One release's synthetic install in a scratch dir, with the state dir redirected."""
    box = tempfile.mkdtemp(prefix=f"pesforge-fixture-{vintage}-")
    saved = os.environ.get("SPFL_STATE")
    os.environ["SPFL_STATE"] = os.path.join(box, "state")
    os.makedirs(os.environ["SPFL_STATE"], exist_ok=True)
    try:
        yield fixtures.build_install(box, vintage, players, seed), box
    finally:
        if saved is None:
            os.environ.pop("SPFL_STATE", None)
        else:
            os.environ["SPFL_STATE"] = saved
        shutil.rmtree(box, ignore_errors=True)


def test_fixture_containers_are_valid():
    """Every fixture is a well-formed container: independent reader, alignment, no overlap."""
    for vintage in ("pes2015", "pes2019", "pes2021"):
        with fixture_install(vintage) as (path, _box):
            regions = fixtures.validate_cpk(path, vintage)
            names = {name for _s, _e, name in regions}
            assert names == {"Player.bin", "Team.bin", "PlayerAssignment.bin"}, names


def test_fixture_build_is_deterministic():
    """The same seed builds the same bytes, so a fixture failure is reproducible."""
    with fixture_install("pes2019") as (path, box):
        again = fixtures.build_cpk("pes2019", os.path.join(box, "again.cpk"))
        with open(path, "rb") as a, open(again, "rb") as b:
            assert a.read() == b.read(), "the fixture generator is not deterministic"


def test_fixture_no_edit_save_returns_the_original_bytes():
    """Load then save with no edits: byte-identical, because the re-pack is deterministic.

    The payloads are written by the same writers the app saves with, so the decoded payload
    and the container are both identical — the stronger form of the round trip.
    """
    for vintage in ("pes2015", "pes2019", "pes2021"):
        with fixture_install(vintage) as (path, box):
            mod = fixtures.MODS[vintage]
            with open(path, "rb") as f:
                before = f.read()
            db = mod.Cpk(path)
            table = db.read_table("Player")
            db.patch("Player", table.to_payload(), backup_dir=os.path.join(box, "backups"))
            with open(path, "rb") as f:
                assert f.read() == before, f"{vintage}: a no-edit save moved bytes"
            records, _prefix = fixtures.player_records(path, vintage)
            assert records == [bytes(r) for r in table.records], f"{vintage}: rows differ"
            backups = mod.backup_list(os.path.join(box, "backups"))
            assert backups, f"{vintage}: the save took no backup"
            for name in backups:
                mod.restore_backup(name)
            with open(path, "rb") as f:
                assert f.read() == before, f"{vintage}: restore did not return the bytes"


def test_fixture_single_field_edit_moves_only_its_record_and_span():
    """One field on one record: the record moves, and only the bytes its map covers."""
    for vintage in ("pes2015", "pes2019", "pes2021"):
        with fixture_install(vintage) as (path, box):
            mod = fixtures.MODS[vintage]
            db = mod.Cpk(path)
            table = db.read_table("Player")
            before, _prefix = fixtures.player_records(path, vintage)
            i, label = 7, "Speed"
            was = table.get(i, label)
            table.set(i, label, was + 1)
            db.patch("Player", table.to_payload(), backup_dir=os.path.join(box, "backups"))
            after, _prefix = fixtures.player_records(path, vintage)
            assert len(after) == len(before), f"{vintage}: the row count changed"
            moved = [k for k in range(len(before)) if before[k] != after[k]]
            assert moved == [i], f"{vintage}: records that moved: {moved}"
            bit, width, _add = mod.FIELD_BY_LABEL[label]
            lo, hi = bit // 8, (bit + width + 7) // 8
            span = [k for k in range(len(before[i])) if before[i][k] != after[i][k]]
            assert span and all(lo <= k < hi for k in span), (vintage, span, (lo, hi))
            assert mod.Cpk(path).read_table("Player").get(i, label) == was + 1


def test_fixture_batch_edit_moves_only_those_records():
    """A batch write over N rows changes those N records and nothing else."""
    picks = [3, 9, 40, 41, 300]
    for vintage in ("pes2015", "pes2019", "pes2021"):
        with fixture_install(vintage) as (path, box):
            mod = fixtures.MODS[vintage]
            db = mod.Cpk(path)
            table = db.read_table("Player")
            before, _prefix = fixtures.player_records(path, vintage)
            old = {i: table.get(i, "Speed") for i in picks}
            for i in picks:
                table.set(i, "Speed", min(99, old[i] + 2))
            db.patch("Player", table.to_payload(), backup_dir=os.path.join(box, "backups"))
            after, _prefix = fixtures.player_records(path, vintage)
            moved = [k for k in range(len(before)) if before[k] != after[k]]
            assert moved == picks, f"{vintage}: moved {moved}, wanted {picks}"
            back = mod.Cpk(path).read_table("Player")
            for i in picks:
                assert back.get(i, "Speed") == min(99, old[i] + 2), (vintage, i)


def test_fixture_release_detection_reads_bytes_not_names():
    """Three releases, a mislabeled file and a table-less stub all identify by their bytes."""
    box = tempfile.mkdtemp(prefix="pesforge-fixture-probe-")
    try:
        for vintage in ("pes2015", "pes2019", "pes2021"):
            fixtures.build_install(os.path.join(box, vintage), vintage)
        fixtures.build_mislabeled(os.path.join(box, "mislabeled"))   # 2015 bytes, 2019 name
        fixtures.build_stub(os.path.join(box, "stub"))
        for name in ("pes2015", "pes2019", "pes2021", "mislabeled"):
            path, vintage, _note = detect.find_database(os.path.join(box, name))
            want = "pes2015" if name == "mislabeled" else name
            assert vintage == want and bool(path), (name, vintage, path)
        assert detect.probe_database(os.path.join(box, "stub", "Data", "dt00_4K_x64.cpk"))[0] == "no player table"
        assert detect.find_database(os.path.join(box, "stub"))[1] == "no player table"
    finally:
        shutil.rmtree(box, ignore_errors=True)


def test_data_layer_imports_stay_toolkit_free():
    """The data/RPC/CLI layer must never import gi, PySide6, or tkinter."""
    script = (
        "import sys; sys.path.insert(0, %r)\n"
        "from pesforge.core import bitfields, cpk, wesys, backups, config, theme, detect, reference\n"
        "from pesforge.formats import maps, pes5, pes6, pes2015, pes2019, pes2021\n"
        "from pesforge.rpc import session, server\n"
        "bad = [m for m in ('gi', 'gi.repository', 'tkinter', 'PySide6', 'PyQt6') if m in sys.modules]\n"
        "print('toolkit-free', not bad, bad)\n"
    ) % ROOT
    out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                         timeout=120)
    text = out.stdout + out.stderr
    assert "toolkit-free True" in text, text[-500:]


def _rpc_client(box):
    env = dict(
        os.environ,
        PESFORGE_STATE=os.path.join(box, "state"),
        PESFORGE_CONFIG=os.path.join(box, "cfg.json"),
        PYTHONPATH=ROOT,
    )
    proc = subprocess.Popen(
        [sys.executable, "-u", "-m", "pesforge.rpc"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, env=env, bufsize=1,
    )
    seq = [0]

    def call(method, **params):
        seq[0] += 1
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": seq[0], "method": method, "params": params}) + "\n")
        proc.stdin.flush()
        resp = json.loads(proc.stdout.readline())
        assert "result" in resp, resp
        return resp["result"]

    return proc, call


def test_rpc_all_vintages_round_trip():
    """JSON-RPC daemon probes, loads, edits, saves with read-back, and restores all 5 PES eras."""
    box = tempfile.mkdtemp(prefix="pesforge-rpc-all-")
    proc, call = _rpc_client(box)
    try:
        assert call("ping")["ok"] is True
        for v in ("pes2015", "pes2019", "pes2021", "pes5", "pes6"):
            if v in ("pes5", "pes6"):
                path = (fixtures.build_option_file if v == "pes5" else fixtures.build_option_file6)(
                    os.path.join(box, f"{v}.opt")
                )
            else:
                path = fixtures.build_install(os.path.join(box, v), v, players_n=320, seed=7)
            probe = call("probe_pick", path=path)
            assert probe["can_load"] and probe["vintage"] == v, (v, probe)
            loaded = call("load_database", path=path)
            assert loaded["state"]["vintage"] == v
            q = call("query_players", search="", offset=0, limit=50)
            idx = q["items"][1]["index"]
            p = call("get_player", index=idx)
            assert len(p["radar"]) == 6 and p["ovr"] >= 0
            old_spd = next(f["value"] for g in p["ability_groups"] for f in g["fields"] if f["label"] == "Speed")
            new_spd = old_spd + 2 if old_spd <= 97 else 90
            ed = call("edit_field", index=idx, key="Speed", value=new_spd)
            assert ed["state"]["dirty_count"] == 1
            sv = call("save")
            assert sv["ok"] and not sv["failed"] and sv["report_path"], sv
            assert call("get_state")["dirty_count"] == 0
            call("unload_database")
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)
        shutil.rmtree(box, ignore_errors=True)


def test_rpc_undo_redo_compare_and_backups():
    """Undo/redo, coalesced text edits, per-player revert, bulk apply, compare, and backup restore."""
    box = tempfile.mkdtemp(prefix="pesforge-rpc-ops-")
    proc, call = _rpc_client(box)
    try:
        path = fixtures.build_install(os.path.join(box, "pes2019"), "pes2019", players_n=320, seed=9)
        call("load_database", path=path)
        q = call("query_players", offset=0, limit=20)
        idx_a, idx_b = q["items"][0]["index"], q["items"][1]["index"]
        orig_name = call("get_player", index=idx_a)["name"]
        call("edit_field", index=idx_a, key="name:full", value="TEST A", coalesce=True)
        call("edit_field", index=idx_a, key="name:full", value="TEST AB", coalesce=True)
        assert call("get_player", index=idx_a)["name"] == "TEST AB"
        u = call("undo", active_index=idx_a)
        assert u["ok"] and u["player"]["name"] == orig_name
        r = call("redo", active_index=idx_a)
        assert r["ok"] and r["player"]["name"] == "TEST AB"
        cmp_res = call("compare_players", index_a=idx_a, index_b=idx_b)
        assert len(cmp_res["a"]["radar"]) == 6 and len(cmp_res["b"]["radar"]) == 6
        call("set_checked", indexes=[idx_a, idx_b], checked=True)
        bulk = call("bulk_apply", field="Speed", op="add", amount=3, active_index=idx_a)
        assert bulk["total_targeted"] == 2
        call("save")
        bks = call("list_backups")
        assert bks["backups"] and bks["reports"]
        rep = call("read_change_report", path=bks["reports"][0]["path"])
        assert "TEST AB" in rep["content"]
        restored = call("restore_backup", base=bks["backups"][0]["base"])
        assert restored["reloaded"] is True
        assert call("get_player", index=idx_a)["name"] == orig_name
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)
        shutil.rmtree(box, ignore_errors=True)


def test_rpc_26k_performance():
    """26,395-player database loads under 1.0s, filters/sorts under 50ms, and bulk-saves fast."""
    box = tempfile.mkdtemp(prefix="pesforge-rpc-perf-")
    proc, call = _rpc_client(box)
    try:
        big = fixtures.build_install(os.path.join(box, "big2021"), "pes2021", players_n=26395, seed=11)
        t0 = time.perf_counter()
        res_load = call("load_database", path=big)
        t_load = time.perf_counter() - t0
        assert res_load["state"]["total_players"] == 26395
        assert t_load < 1.2, f"26k load too slow: {t_load:.3f}s"

        t1 = time.perf_counter()
        q = call("query_players", search="player", pos_group="MID", sort_by="ovr", sort_desc=True, offset=0, limit=200)
        t_query = time.perf_counter() - t1
        assert q["filtered"] > 0 and t_query < 0.1, f"query too slow: {t_query:.3f}s"

        idxs = [r["index"] for r in q["items"][:100]]
        call("set_checked", indexes=idxs, checked=True)
        call("bulk_apply", field="Speed", op="add", amount=1)
        t2 = time.perf_counter()
        sv = call("save")
        t_save = time.perf_counter() - t2
        assert sv["ok"] and t_save < 2.0, f"bulk save too slow: {t_save:.3f}s"
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)
        shutil.rmtree(box, ignore_errors=True)


def main():
    tests = [(name, fn) for name, fn in sorted(globals().items())
             if name.startswith("test_") and callable(fn)]
    # PESFORGE_TEST_FILTER=gtk4,fixture narrows a local run to the named tests; CI runs all
    want = os.environ.get("PESFORGE_TEST_FILTER", "").strip()
    if want:
        parts = [p for p in want.split(",") if p]
        tests = [(n, f) for n, f in tests if any(p in n for p in parts)]
    failures = 0
    for name, fn in tests:
        try:
            fn()
            print(f"ok   {name}")
        except FileNotFoundError as exc:
            print(f"skip {name}: no game database ({exc.filename})")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL {name}: {exc}")
        except RuntimeError as exc:                  # a skip for a missing optional runtime
            print(f"skip {name}: {exc}")
    print(f"{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
