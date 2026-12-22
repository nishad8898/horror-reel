"""Offline project journal for horror-reel. Only the host submits generation jobs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
from datetime import datetime, timezone
from contextlib import closing

VERSION = 1
BASE = ["topic", "research", "script", "script-review"]
ORDER = BASE + ["audition", "dialogue", "continuity", "motion-test", "shots",
                "mix", "captions", "master", "film-review", "covers", "cover-review",
                "posting", "delivery"]
ROUTES = {"archive": [], "full": ORDER, "story": BASE, "topics": ["topic"],
          "covers": ["covers", "cover-review"], "seo": ["posting"],
          "voice": ["audition", "dialogue"], "review": ["master", "film-review"]}
REVIEWS = {"script-review": ["story"], "film-review": ["picture","sound","sync","retention"],
           "cover-review": ["instagram","shorts"]}
DEPENDENCIES = {"topic": ["research"], "research":["script"], "script":["script-review"],
    "script-review":["audition","continuity","posting"], "audition":["dialogue"],
    "dialogue":["motion-test","mix","captions"], "continuity":["motion-test","covers"],
    "motion-test":["shots"], "shots":["master","covers"], "mix":["master"],
    "captions":["master"], "master":["film-review"], "covers":["cover-review"],
    "cover-review":["delivery"], "posting":["delivery"], "film-review":["delivery"]}

def require(ok, why):
    if not ok:
        raise ValueError(why)

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def slug(s):
    require(isinstance(s, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", s),
            "Use a short lowercase slug without path components")
    return s

def encoded(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False)

def project_dir(root, project):
    p = root / slug(project)
    require(p.resolve().parent == root and not p.is_symlink(), "Invalid project path")
    return p

def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as src:
        for block in iter(lambda: src.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def artifact(folder, name):
    require(isinstance(name, str) and name and not Path(name).is_absolute()
            and ".." not in Path(name).parts and ":" not in name, "Use project-relative files")
    p = (folder / name).resolve()
    require(p.is_relative_to(folder) and p.is_file() and p.stat().st_size,
            f"Missing, empty or external asset: {name}")
    return {"path":p.relative_to(folder).as_posix(), "sha256":digest(p), "bytes":p.stat().st_size}

def bad_files(folder, items):
    bad = []
    for record in items:
        try:
            if artifact(folder, record["path"]) != record:
                bad.append(record["path"])
        except (ValueError, OSError):
            bad.append(record["path"])
    return bad

def impact(stage):
    seen, todo = set(), [stage]
    while todo:
        s = todo.pop()
        if s not in seen:
            seen.add(s)
            todo.extend(DEPENDENCIES.get(s, []))
    return seen

def todo(state):
    return next((s for s in ROUTES[state["mode"]] if s not in state["done"]), "complete")

def missing(state, folder):
    return {k: problems for k, v in state["done"].items()
            if (problems := bad_files(folder, v["files"]))}

def unresolved(state):
    return {k:v for k,v in state["jobs"].items() if v["status"] in ("reserved","submitted")}

def status(state, folder, db):
    issues = missing(state, folder)
    recover = {k:bad for k,j in state["jobs"].items() if j["status"]=="saved"
               and (bad := bad_files(folder,j["files"]))}
    changed_notes = [p for n in state["notes"] for p in bad_files(folder,n["files"])]
    waiting = unresolved(state)
    if waiting:
        action = "Recover or poll existing jobs first. Never resubmit on uncertainty."
    elif issues:
        action = "Restore files or reopen the affected stage. No automatic regeneration."
    elif recover or changed_notes:
        action = "Check missing or changed partial assets and restore needed files before further work."
    elif state["mode"]=="archive":
        action = "Prior history only. No production or approval inferred."
    elif todo(state) == "topic":
        action = "Wait for the user's choice." if state["menu"] else "Research and offer topics."
    elif todo(state) == "complete":
        action = "Scope complete. Do not repeat completed work."
    else:
        action = "Continue at " + todo(state)
    return dict(changed_notes=changed_notes,project=state["id"], revision=state["revision"], mode=state["mode"],
        parts=state["parts"], brief=state["brief"], choice=state["choice"],
        menu=state["menu"] if not state["choice"] else [], done=state["done"],
        bookmarks=state["notes"], jobs=state["jobs"], unresolved=list(waiting),
        damaged=issues, recover_saved_assets=recover, stage=todo(state), action=action, lessons=lessons(db))

def lessons(db):
    return [json.loads(x[0]) for x in db.execute("SELECT data FROM lessons ORDER BY rowid")]

def check_review(s, e, stage, files):
    if stage not in REVIEWS:
        return
    target = {"script-review":"script","film-review":"master","cover-review":"covers"}[stage]
    refs = s["done"][target]["files"]
    require(files and not {x["path"] for x in refs}.intersection(x["path"] for x in files),
            "Provide a separate evidence report")
    require(e.get("independent") is True and e.get("verified") is True,
            "Unverified review. Use a note for a failed review.")
    require(e.get("reviewed") == [x["sha256"] for x in refs], "Wrong reviewed version")
    rows = e.get("scores")
    count = 1 if stage == "cover-review" else s["parts"]
    require(isinstance(rows,list) and len(rows) == count, "Missing part scores")
    for row in rows:
        require(row == dict.fromkeys(REVIEWS[stage],10), "Only all tens pass. Record a failure as a note.")

def apply(db, root, s, e):
    a = e["op"]
    base = project_dir(root, s["id"])
    stage = todo(s)
    require(s["mode"]!="archive" or a in ("lesson","note"),"Archive is only for historical notes")
    if a == "menu":
        require(stage == "topic", "A topic is already selected")
        items = e["items"]
        require(isinstance(items, list) and items, "Empty menu")
        titles = [x["title"].strip().casefold() for x in items]
        require(len(set(titles)) == len(items), "Repeated title")
        for x in items:
            require(all(isinstance(x[k],str) and x[k].strip() for k in ("title","region","hook","source")),
                    "Incomplete menu entry")
        s["menu"] = items
    elif a == "pick":
        require(stage == "topic", "Selection already recorded")
        if "number" in e:
            n = e["number"]
            require(type(n) is int and 1 <= n <= len(s["menu"]), "Choice outside current menu")
            choice = s["menu"][n-1]
        else:
            require(isinstance(e.get("premise"),str) and e["premise"].strip(),"Missing explicit premise")
            choice = {"title":e["premise"]}
        s["choice"] = choice
        s["done"]["topic"] = {"files":[], "note":choice["title"]}
    elif a == "scope":
        mode = e["mode"]
        require(mode in ROUTES and not unresolved(s), "Invalid scope or unresolved job")
        require(mode == s["mode"] or (s["mode"], mode) in
                {("topics","story"),("topics","full"),("story","full")}, "Start a separate project for a different job")
        s["mode"] = mode
        if "parts" in e:
            require("script" not in s["done"] and type(e["parts"]) is int and 1 <= e["parts"] <= 3,
                    "Set part count before script completion")
            s["parts"] = e["parts"]
    elif a == "note":
        require(isinstance(e.get("note"),str) and e["note"].strip(), "Missing next action")
        files = [artifact(base, n) for n in e.get("files",[])]
        s["notes"].append({"stage":stage,"note":e["note"],"files":files,"at":now()})
        s["notes"] = s["notes"][-10:]
    elif a == "advance":
        require(stage == e["stage"] and stage not in ("complete","topic"),"Unexpected stage: "+stage)
        require(not unresolved(s) and not missing(s, base), "Resolve jobs and asset changes first")
        files = [artifact(base,n) for n in e.get("files",[])]
        require(files and len({r["path"] for r in files})==len(files), "Need distinct artifacts")
        require(not ({r["path"] for r in files} & {x["path"] for entry in s["done"].values() for x in entry["files"]}),
                "Use a distinct file for each stage, e.g. an asset index")
        if stage in ("master","script","covers"):
            suffix = {"master":".mp4","script":".txt","covers":".jpg"}[stage]
            count = 2 if stage == "covers" else s["parts"]
            require(len(files)==count and all(x["path"].lower().endswith(suffix) for x in files),
                    f"Require {count} {suffix} files")
            if stage == "covers":
                require(len({v["sha256"] for v in files})==2, "Covers must differ")
        check_review(s,e,stage,files)
        s["done"][stage] = {"files":files, "note":e.get("note",""),"at":now()}
        if stage in REVIEWS:
            s["done"][stage]["scores"]=e["scores"]
    elif a == "reopen":
        require(e["stage"] in s["done"] and e.get("reason") and not unresolved(s), "Check stage, reason and jobs")
        require(e["stage"] != "topic","Use a new project for a new topic")
        for k in impact(e["stage"]):
            s["done"].pop(k, None)
    elif a == "reserve":
        require(stage in ("audition","dialogue","continuity","motion-test","shots","mix","captions","covers")
                and stage==e["stage"] and
                s["mode"] not in ("topics","story","seo","review"),"Generation not in scope")
        require(not unresolved(s) and not missing(s,base), "Pending jobs or damaged inputs must be reconciled")
        key = slug(e["key"])
        require(key not in s["jobs"], "Existing job key. Inspect status before any generation.")
        request = e["request"]
        require(isinstance(request,dict) and request.get("provider") and request.get("asset")
                and request.get("inputs"), "Specify provider, asset and exact input/settings digest")
        signature=hashlib.sha256(encoded({k:request[k] for k in ("provider","asset","inputs")}).encode()).hexdigest()
        require(not any(j["signature"]==signature and j["status"]!="failed" for j in s["jobs"].values()),
                "Duplicate generation. Reuse or recover the existing result.")
        if stage == "audition" and s["mode"] == "full":
            require("script-review" in s["done"],"Verify the story first")
        for other_id, data in db.execute("SELECT id,data FROM projects WHERE id<>?",(s["id"],)):
            if any(j["signature"] == signature and j["status"] in ("reserved","submitted")
                   for j in json.loads(data)["jobs"].values()):
                raise ValueError("Matching unsettled request in " + other_id + ". Resolve it first.")
        s["jobs"][key] = dict(status="reserved",signature=signature,request=request,stage=stage,at=now())
    elif a in ("submitted","saved","failed"):
        job=s["jobs"][e["key"]]
        require(job["status"] in ("reserved","submitted"),"Job already closed")
        if a=="submitted":
            require(e.get("refs") and job["status"]=="reserved","Missing references or already submitted")
            job["refs"]=e["refs"]
        elif a=="saved":
            job["files"]=[artifact(base,n) for n in e["files"]]
            require(job["files"],"Save the actual result")
        else:
            require(e.get("confirmed") is True and e.get("evidence"),"An uncertain job is still pending")
            job["evidence"]=e["evidence"]
        job["status"]=a
        job["updated"]=now()
        if "credits" in e:
            job["credits"]=e["credits"]
    elif a=="lesson":
        key=slug(e["key"])
        prior=db.execute("SELECT data FROM lessons WHERE id=?",(key,)).fetchone()
        require(e.get("previous")== (json.loads(prior[0]).get("version") if prior else None),
                "Lesson changed. Read the latest version first.")
        require(e.get("state") in ("open","verified","retired"), "Invalid lesson state")
        require(all(isinstance(e.get(k),str) and e[k].strip() for k in
                    ("stage","evidence","fix","test")), "Add evidence, fix and retest")
        if e["state"]=="verified":
            require(e.get("result"), "Supply the observed result")
        row={k:e[k] for k in ("key","stage","evidence","fix","test","state","result") if k in e}
        row.update(project=s["id"],at=now(),version=(e.get("previous") or 0)+1)
        db.execute("INSERT OR REPLACE INTO lessons VALUES(?,?)",(key,encoded(row)))
    else:
        raise ValueError("Unknown operation")

def run(root, project, event=None, history=False):
    root=Path(root).resolve()
    source=Path(__file__).resolve().parent.parent
    require(not root.is_relative_to(source),"Keep private data outside the skill")
    is_init=event is not None and event.get("op")=="init"
    if is_init:
        root.mkdir(parents=True,exist_ok=True)
    path=root/"reels.sqlite3"
    require(is_init or path.is_file(), "Journal missing. Locate or restore it before resuming.")
    require(not path.is_symlink(),"Use a private local journal")
    with closing(sqlite3.connect(path,timeout=10)) as db, db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE" if event else "BEGIN")
        if is_init:
            db.execute("CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, data TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS lessons (id TEXT PRIMARY KEY, data TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS events (project TEXT, rev INTEGER, at TEXT, data TEXT, PRIMARY KEY(project,rev))")
        if project=="--list":
            items=[json.loads(row[0]) for row in db.execute("SELECT data FROM projects ORDER BY rowid DESC")]
            return {"projects":[dict(id=x["id"],stage=todo(x),revision=x["revision"],choice=x["choice"],
                                     mode=x["mode"],updated=x["updated"]) for x in items],"lessons":lessons(db)}
        base=project_dir(root,project)
        row=db.execute("SELECT data FROM projects WHERE id=?",(project,)).fetchone()
        if history:
            require(row,"Unknown project")
            return [dict(rev=r[0],time=r[1],event=json.loads(r[2])) for r in db.execute(
                "SELECT rev,at,data FROM events WHERE project=? ORDER BY rev",(project,))]
        if is_init:
            require(not row and not base.exists(),"Project exists. Resume instead.")
            require(event.get("mode","full") in ROUTES,"Unknown mode")
            parts=event.get("parts",1)
            require(type(parts) is int and 1<=parts<=3,"Choose 1 to 3 parts")
            require(isinstance(event.get("brief"),str) and event["brief"].strip(), "Provide a brief")
            s=dict(schema=VERSION,id=project,revision=0,brief=event["brief"],mode=event.get("mode","full"),
                   parts=parts,menu=[],choice=None,done={},jobs={},notes=[])
            base.mkdir()
        else:
            require(row,"Project not found")
            s=json.loads(row[0])
            require(s["schema"]==VERSION,"Check journal format")
            if event is not None:
                require(type(event.get("rev")) is int and event["rev"]==s["revision"],"Stale revision. Read current status before continuing.")
                apply(db,root,s,event)
        if event is not None:
            s["revision"]+=1
            s["updated"]=now()
            db.execute("INSERT OR REPLACE INTO projects VALUES(?,?)",(project,encoded(s)))
            db.execute("INSERT INTO events VALUES(?,?,?,?)",(project,s["revision"],s["updated"],encoded(event)))
            return dict(project=project,revision=s["revision"],stage=todo(s),pending=list(unresolved(s)))
        return status(s,base,db)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("project",nargs="?",default="--list")
    g=p.add_mutually_exclusive_group()
    g.add_argument("--event",type=Path,help="One UTF-8 JSON event")
    g.add_argument("--history",action="store_true")
    args=p.parse_args()
    require(not args.event or args.project!="--list","Provide a project slug")
    e=json.loads(args.event.read_text(encoding="utf-8-sig")) if args.event else None
    require(not args.event or isinstance(e,dict),"Use an event object")
    print(json.dumps(run(args.root,args.project,e,args.history),indent=2,ensure_ascii=False))

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error) as exc:
        sys.exit(f"Journal stopped: {exc}")
