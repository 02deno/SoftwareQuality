"""Private evaluation site. Run locally with python src/study.py."""
import argparse
import hashlib
import json
import random
import secrets
import sqlite3
import time
import webbrowser
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIRequestHandler

from report import ROOT, MANIFEST, build_case, load_benchmark

HERE = Path(__file__).parent
SCORES = {"-2", "-1", "0", "1", "2", "?"}
OPTIONS = {"clarity": SCORES, "change": SCORES, "choice": {"A", "B", "Denk", "?"}}


def allocate(ids, count, seed=625):
    if count < 2 or count % 2 or len(ids)*2 % count:
        raise ValueError("Unequal workload")
    rng = random.Random(seed)
    ids = list(ids)
    rng.shuffle(ids)
    result = [[] for _ in range(count)]
    people = list(range(count))
    for i in range(0, 2*len(ids), count):
        rng.shuffle(people)
        for j, person in enumerate(people):
            index, flip = divmod(i+j, 2)
            result[person].append((ids[index], flip))
    for group in result:
        rng.shuffle(group)
    return result


def orient(case, flip):
    if not flip:
        return case
    base, a, b = case["lines"]
    return dict(case, lines=[base, b, a], rows=[
        [i, k, j, y, x] for i, j, k, x, y in case["rows"]])


def normalize(answer, flip):
    a = dict(answer)
    for key in ("clarity", "change"):
        a[key] = None if a[key] == "?" else int(a[key]) * (-1 if flip else 1)
    if flip:
        a["choice"] = {"A": "B", "B": "A"}.get(a["choice"], a["choice"])
    return a


def validate(answer, case, final):
    if not isinstance(answer, dict) or set(answer) != {*OPTIONS, "reason", "line"}:
        raise ValueError
    if any(type(v) is not str for v in answer.values()) or len(answer["reason"]) > 3000:
        raise ValueError
    for k, options in OPTIONS.items():
        if answer[k] not in options and (final or answer[k]):
            raise ValueError
    if final and not answer["reason"].strip():
        raise ValueError
    if answer["line"]:
        col, n = answer["line"].split(":")
        if col not in ("0", "A", "B") or not 1 <= int(n) <= len(case["lines"]["0AB".index(col)]):
            raise ValueError


def initialize(db, cases, count):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE IF NOT EXISTS people(id INTEGER PRIMARY KEY,token TEXT UNIQUE,
            experience TEXT,consent INTEGER);
        CREATE TABLE IF NOT EXISTS tasks(person INTEGER,pos INTEGER,task TEXT,flip INTEGER,
            answer TEXT DEFAULT '{}',started INTEGER,finished INTEGER,rev INTEGER DEFAULT 0,
            PRIMARY KEY(person,pos));
    """)
    if "visible_ms" not in {r[1] for r in db.execute("PRAGMA table_info(tasks)")}:
        db.execute("ALTER TABLE tasks ADD COLUMN visible_ms INTEGER")
    signature = hashlib.sha256(json.dumps([count,cases],sort_keys=True).encode()).hexdigest()
    if row := db.execute("SELECT value FROM meta WHERE key='signature'").fetchone():
        if row[0] != signature:
            raise RuntimeError("Veri değişmiş. Yeni bir çalışma dizini kullanın.")
        return
    with db:
        db.executemany("INSERT INTO meta VALUES (?,?)",
                       [("signature", signature), ("admin", secrets.token_urlsafe(32))])
        for user, group in enumerate(allocate(cases, count), 1):
            db.execute("INSERT INTO people(id,token) VALUES (?,?)",(user,secrets.token_urlsafe(24)))
            db.executemany("INSERT INTO tasks(person,pos,task,flip) VALUES (?,?,?,?)",
                           [(user, i, t, f) for i,(t,f) in enumerate(group,1)])


def dashboard(db):
    users = [dict(r) for r in db.execute("""SELECT id,token,experience,COUNT(*) total,
             COUNT(finished) done FROM people JOIN tasks ON person=id GROUP BY id ORDER BY id""")]
    records, votes = [], defaultdict(list)
    for r in db.execute("""SELECT person,pos,task,flip,answer,started,finished,experience,consent,
                                  visible_ms/1000.0 AS visible_seconds
                           FROM tasks JOIN people ON id=person WHERE finished IS NOT NULL ORDER BY person,pos"""):
        item = dict(r)
        raw = json.loads(item.pop("answer"))
        item["shown"] = raw
        scores = normalize(raw, item["flip"])
        item.update({k:scores[k] for k in OPTIONS})
        item["seconds"] = item["finished"] - item["started"]
        if scores["choice"] != "?":
            votes[item["task"]].append(scores["choice"])
        records.append(item)
    valid = [v for v in votes.values() if len(v)==2]
    return dict(users=users, records=records, paired=len(valid), agree=sum(a==b for a,b in valid))


class Study:
    def __init__(self, path, cases, count):
        self.path, self.cases = path, cases
        with closing(sqlite3.connect(path)) as db:
            initialize(db, cases, count)
            self.admin = db.execute("SELECT value FROM meta WHERE key='admin'").fetchone()[0]
        template = (HERE/"viewer.html").read_text(encoding="utf8")
        template = template.replace("default-src 'none';", "default-src 'none'; connect-src 'self';")
        self.page = template.replace("__PILOT_DATA__", "[]").replace(
            "</html>", (HERE/"analytics.html").read_text(encoding="utf8")+
            (HERE/"study.html").read_text(encoding="utf8")+"</html>").encode()

    def request(self, data):
        token = data["token"]
        action = data["action"]
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            if token == self.admin and action == "load":
                db.execute("BEGIN")
                return dashboard(db)
            if action not in ("load","consent","start","draft","submit"):
                raise ValueError
            db.execute("BEGIN IMMEDIATE")
            person = db.execute("SELECT * FROM people WHERE token=?", (token,)).fetchone()
            if not person:
                raise PermissionError
            uid = person["id"]
            now = int(time.time())
            total = db.execute("SELECT count(*) FROM tasks WHERE person=?", (uid,)).fetchone()[0]
            if not person["consent"]:
                if action == "load":
                    return dict(welcome=True,total=total)
                if action != "consent" or data["experience"] not in ("0","1","2","3") or data["agree"] is not True:
                    raise ValueError
                db.execute("UPDATE people SET experience=?,consent=? WHERE id=?",
                           (data["experience"],now,uid))
            if action in ("draft","submit"):
                row = db.execute("SELECT * FROM tasks WHERE person=? AND pos=?", (uid,data["pos"])).fetchone()
                if not row or row["started"] is None or row["finished"] or row["rev"] != data["rev"]:
                    raise ValueError
                validate(data["answer"],orient(self.cases[row["task"]],row["flip"]),action=="submit")
                ms = data.get("visible_ms",row["visible_ms"])
                if ms is not None and (type(ms) is not int or not (row["visible_ms"] or 0) <= ms <= (now-row["started"]+2)*1000):
                    raise ValueError
                db.execute("UPDATE tasks SET answer=?,finished=?,visible_ms=?,rev=rev+1 WHERE person=? AND pos=?",
                           (json.dumps(data["answer"]),now if action=="submit" else None,ms,uid,row["pos"]))
                if action == "draft":
                    return dict(rev=row["rev"]+1)
            row = db.execute("SELECT * FROM tasks WHERE person=? AND finished IS NULL ORDER BY pos LIMIT 1",
                             (uid,)).fetchone()
            if not row:
                return dict(done=True,total=total)
            if row["pos"] > 1 and row["started"] is None:
                if action != "start":
                    return dict(between=True,pos=row["pos"],total=total)
                if data["pos"] != row["pos"]:
                    raise ValueError
            db.execute("UPDATE tasks SET started=coalesce(started,?) WHERE person=? AND pos=?",
                       (now,uid,row["pos"]))
            return dict(pos=row["pos"],total=total,rev=row["rev"],answer=json.loads(row["answer"]),
                        visible_ms=row["visible_ms"] or 0,
                        case=orient(self.cases[row["task"]],row["flip"]))

    def __call__(self, env, respond):
        status, kind, body = "404 Not Found","text/plain",b""
        if env["PATH_INFO"] == "/" and env["REQUEST_METHOD"] == "GET":
            status, kind, body = "200 OK","text/html",self.page
        elif env["PATH_INFO"] == "/api" and env["REQUEST_METHOD"] == "POST":
            kind = "application/json"
            try:
                size = int(env.get("CONTENT_LENGTH") or 0)
                if not 0 < size <= 32000 or env.get("CONTENT_TYPE") != "application/json":
                    raise ValueError
                result = self.request(json.loads(env["wsgi.input"].read(size)))
                status, body = "200 OK",json.dumps(result,ensure_ascii=False).encode()
            except PermissionError:
                status = "403 Forbidden"
            except (KeyError,ValueError,TypeError,sqlite3.ProgrammingError):
                status = "400 Bad Request"
        respond(status,[("Content-Type",kind+"; charset=utf-8"),("Cache-Control","no-store"),
                        ("Referrer-Policy","no-referrer"),("X-Frame-Options","DENY")])
        return [body]


class Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def create(main=False):
    mode = "main" if main else "pilot"
    folder = ROOT/"results"/"raw"/mode
    folder.mkdir(parents=True,exist_ok=True)
    rows = json.loads(MANIFEST.read_text(encoding="utf8"))["matches"]
    tasks = load_benchmark()
    cases = {p["id"]:build_case(p,tasks[p["task"]]) for p in rows
             if p["id"].startswith("S" if main else "P")}
    if len(cases) != (50 if main else 5):
        raise ValueError("Eksik görev")
    return Study(folder/"study.sqlite", cases, 10 if main else 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--main",action="store_true")
    parser.add_argument("--open",action="store_true")
    args = parser.parse_args()
    app = create(args.main)
    port = 8766 if args.main else 8765
    url = f"http://127.0.0.1:{port}/#{app.admin}"
    with make_server("127.0.0.1",port,app,handler_class=Quiet) as server:
        print("Araştırmacı paneli",url,flush=True)
        if args.open:
            webbrowser.open(url)
        server.serve_forever()
