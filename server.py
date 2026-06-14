#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HANARO POOMSAE SEMINAR — Server  (HTTP + SSE, single port)"""

import os, json, time, threading, mimetypes, socket, uuid, hmac, hashlib
import queue
from datetime import datetime

# ══════════════════════════════════════════
#  경로 상수
# ══════════════════════════════════════════
BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
DATA_DIR       = os.path.join(BASE_DIR, "Data")
STATE_FILE     = os.path.join(DATA_DIR, "state.json")
DIVISIONS_FILE = os.path.join(DATA_DIR, "divisions.json")
HTTP_PORT      = 80

CORS_HDRS = [
    ("Access-Control-Allow-Origin",  "*"),
    ("Access-Control-Allow-Headers", "Content-Type"),
    ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
]

DEFAULT_CRITERIA = [
    {"id":"acc","name":"Accuracy",             "max":4.0,"min":0.0},
    {"id":"pwr","name":"Speed & Power",        "max":2.0,"min":0.0},
    {"id":"rhy","name":"Rhythm & Balance",     "max":2.0,"min":0.0},
    {"id":"exp","name":"Expression of Energy", "max":2.0,"min":0.0},
]

# ══════════════════════════════════════════
#  유틸
# ══════════════════════════════════════════
def log(m): print(f"[{datetime.now():%H:%M:%S}] {m}", flush=True)

def get_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]; s.close(); return ip
    except: return "127.0.0.1"

IP = get_ip()

# ══════════════════════════════════════════
#  라이선스
# ══════════════════════════════════════════
_LICENSE_SECRET = b"HANARO-JUDGE-2025-SECRET-KEY"
_LICENSE_FILE   = os.path.join(BASE_DIR, "license.key")
_INSTALL_FILE   = os.path.join(DATA_DIR, "install.dat")
_BLOCKED_FILE   = os.path.join(DATA_DIR, "blocked.dat")

LICENSE = {
    "tier":"none", "company":"", "status":"none",
    "days_left":0, "judge_limit":0, "message":"",
}

def _sign(payload: str, length: int = 16) -> str:
    return hmac.new(_LICENSE_SECRET, payload.encode(),
                    hashlib.sha256).hexdigest()[:length].upper()

def _get_install_date():
    from datetime import date
    if os.path.exists(_INSTALL_FILE):
        try:
            raw       = open(_INSTALL_FILE).read().strip()
            d_str, sig= raw.split("|")
            if hmac.compare_digest(sig, _sign(d_str, 8).lower()):
                return date(int(d_str[:4]), int(d_str[4:6]), int(d_str[6:8]))
        except: pass
    today = date.today()
    d_str = today.strftime("%Y%m%d")
    os.makedirs(DATA_DIR, exist_ok=True)
    open(_INSTALL_FILE, "w", encoding="utf-8").write(f"{d_str}|{_sign(d_str,8).lower()}")
    return today

def _write_blocked(reason: str):
    payload = f"BLOCKED|{reason}"
    sig     = _sign(payload, 12)
    os.makedirs(DATA_DIR, exist_ok=True)
    open(_BLOCKED_FILE, "w", encoding="utf-8").write(f"{payload}|{sig}")

def _is_blocked() -> str:
    if not os.path.exists(_BLOCKED_FILE): return ""
    try:
        raw   = open(_BLOCKED_FILE, encoding="utf-8").read().strip()
        parts = raw.rsplit("|", 1)
        if len(parts) == 2:
            payload, sig = parts
            if hmac.compare_digest(sig, _sign(payload, 12)):
                return payload.split("|", 1)[1] if "|" in payload else payload
    except: pass
    return "unknown"

def _parse_license_file() -> dict:
    if not os.path.exists(_LICENSE_FILE): return {}
    try:
        lines   = open(_LICENSE_FILE, encoding="utf-8").read().strip().splitlines()
        key     = lines[0].strip().upper().replace(" ", "")
        company = lines[1].strip() if len(lines) > 1 else ""
        # Format: XXXXX-XXXXX-XXXXX-XXXXX-XXXXX (5 groups of 5)
        parts = key.split("-")
        if len(parts) != 5: return {"invalid": True}
        # Reconstruct: first 3 groups = payload, 4th = tier+expiry encoded, 5th = sig
        # Internal encoding: HANARO-{TIER}-{EXPIRY8}-{SIG16} packed into 5×5
        # Legacy 4-part format support
        raw = "".join(parts)
        if len(raw) != 25: return {"invalid": True}
        # Unpack: [0:6]=prefix "HANARO"? No — use HMAC on full key
        # Actual format: parts[0]=plan_code, parts[1:3]=expiry+hash, parts[4]=sig
        tier_code = parts[0][:2]   # first 2 chars = plan: PR=pro, PM=premium
        expiry_encoded = parts[1] + parts[2]  # 10 chars = encoded date
        sig = parts[3] + parts[4]  # 10 chars = signature fragment
        payload = f"{tier_code}-{expiry_encoded}"
        expected_sig = _sign(payload, 10).upper()
        if not hmac.compare_digest(sig, expected_sig): return {"invalid": True}
        # Decode expiry: base-36 encoded YYYYMMDD
        try:
            expiry_int = int(expiry_encoded, 36)
            expiry_str = str(expiry_int)
            from datetime import date
            expiry = date(int(expiry_str[:4]), int(expiry_str[4:6]), int(expiry_str[6:8]))
        except: return {"invalid": True}
        tier_map = {"PR": "professional", "PM": "premium"}
        tier = tier_map.get(tier_code, None)
        if not tier: return {"invalid": True}
        return {"tier": tier, "expiry": expiry, "company": company}
    except: return {"invalid": True}

def license_ok() -> bool:
    return LICENSE["status"] in ("ok", "warning", "free")

def init_license():
    """
    License priority:
      1. DEV_MODE (development)
      2. Microsoft Store subscription (MSIX)
      3. Serial key file (gift/promo)
      4. Free plan (2 judges)
    """
    global LICENSE
    if os.environ.get("DEV_MODE") == "1":
        LICENSE.update({"tier":"professional","company":"DEV","status":"ok",
                        "days_left":999,"judge_limit":30,"message":"","source":"dev"})
        log("LICENSE: DEV_MODE active")
        return
    try:
        from store_license import resolve_license
        lic = resolve_license(BASE_DIR)
        LICENSE.update(lic)
        log(f"LICENSE: {lic['tier'].upper()}  limit={lic['judge_limit']}  source={lic.get('source','?')}")
    except ImportError:
        _init_license_fallback()

def _init_license_fallback():
    """Serial key / free — used outside MSIX package."""
    global LICENSE
    parsed = _parse_license_file()
    if not parsed:
        LICENSE.update({"tier":"free","company":"","status":"free",
                        "days_left":0,"judge_limit":2,"message":"","source":"free"})
        log("LICENSE: Free plan (2 judges)")
        return
    if parsed.get("invalid"):
        LICENSE.update({"tier":"free","company":"","status":"free",
                        "days_left":0,"judge_limit":2,
                        "message":"Invalid key — Free plan","source":"free"})
        log("LICENSE: Invalid key — Free plan")
        return
    from datetime import date
    expiry  = parsed["expiry"]
    days    = (expiry - date.today()).days
    tier    = parsed["tier"]
    company = parsed.get("company","")
    if days < 0:
        LICENSE.update({"tier":"free","company":"","status":"free",
                        "days_left":0,"judge_limit":2,"expiry":expiry.isoformat(),
                        "message":f"Key expired {expiry} — Free plan","source":"free"})
        log(f"LICENSE: Expired {expiry} — Free plan")
        return
    limit_map = {"professional":30,"premium":150}
    LICENSE.update({"tier":tier,"company":company,"expiry":expiry.isoformat(),
                    "status":"warning" if days<=14 else "ok","days_left":days,
                    "judge_limit":limit_map.get(tier,2),
                    "message":f"Expires in {days} days" if days<=14 else "",
                    "source":"serial_key"})
    log(f"LICENSE: {tier.upper()}  {company}  D-{days}  limit={limit_map.get(tier,2)}")

# ══════════════════════════════════════════
#  전역 상태
# ══════════════════════════════════════════
_lock = threading.Lock()

def fresh_scoring():
    return {"open": False, "performer": "", "scores": {}, "result": None,
            "rounds": 1, "round": 1, "poomsaePerRound": 1,
            "poomsae_idx": 1, "poomsae_scores": {},
            "blind": True}

PRODUCT       = "dojang"    # DoJang: Training 전용
DIVISION      = None
LINEUP        = []
RESULTS       = []
ROUND_RESULTS = {}
SCORING       = fresh_scoring()
CRITERIA      = list(DEFAULT_CRITERIA)
JUDGES        = {}
judge_counter = 0
MODE             = 'training'   # 'training' | 'competition'
INSTRUCTOR_MODE  = False        # Training 모드 교관 활성화 여부
INSTRUCTOR_ID    = ''           # 교관 judgeId (접속 시 설정)
INSTRUCTOR_NAME  = ''           # 교관 이름
INSTRUCTOR_TOKEN = ''           # QR URL 토큰 (랜덤, Division마다 새로 생성)
# DoJang: Training 전용 — WT Rules 없음 (단순평균)
HQ_CONFIG     = {"enabled":False, "ip":"", "port":"9000", "ring_id":"1"}
_scored_performers = set()
CEREMONY_ACTIVE    = False

# ══════════════════════════════════════════
#  SSE hub
# ══════════════════════════════════════════
_sse_clients = {}
_sse_lock    = threading.Lock()

def sse_register():
    cid = str(uuid.uuid4())
    q   = queue.Queue(maxsize=120)
    with _sse_lock:
        _sse_clients[cid] = q
    log(f"SSE+ {cid[:8]}  total={len(_sse_clients)}")
    return cid, q

def sse_unregister(cid):
    with _sse_lock:
        _sse_clients.pop(cid, None)
    log(f"SSE- {cid[:8]}  total={len(_sse_clients)}")

def sse_broadcast(data: dict):
    msg = "data: " + json.dumps(data, ensure_ascii=False) + "\n\n"
    with _sse_lock:
        dead = []
        for cid, q in _sse_clients.items():
            try:    q.put_nowait(msg)
            except queue.Full: dead.append(cid)
        for cid in dead: _sse_clients.pop(cid, None)

# ══════════════════════════════════════════
#  State snapshot
# ══════════════════════════════════════════
def build_state():
    with _lock:
        active = sum(1 for j in JUDGES.values() if j.get("active"))
        is_blind = SCORING.get("blind", True) and SCORING["open"]

        # 블라인드 중: 점수 내용 숨김, 제출 수만 공개
        if is_blind:
            pub_scores = []
        else:
            pub_scores = []
            for key, sc in SCORING["scores"].items():
                real_jid = sc.get("judgeId", key.replace("_r2", ""))
                judge_info = JUDGES.get(real_jid, {})
                # JUDGES에 저장된 이름 우선 (교관 이름 포함)
                display_name = judge_info.get("name") or sc.get("name", "?")
                pub_scores.append({
                    "judgeId":      key,
                    "judgeName":    display_name,
                    "judgeNum":     judge_info.get("number", "?"),
                    "score":        sc.get("score", 0),
                    "breakdown":    sc.get("breakdown", {}),
                    "is_instructor": bool(judge_info.get("is_instructor")),
                })

        # 라운드 완료 감지: 활성 선수 전원 done
        active_lineup = [p for p in LINEUP if not p.get("eliminated")]
        round_complete = (bool(active_lineup) and
                         all(p.get("done") for p in active_lineup) and
                         not SCORING["open"])
        cur_round  = SCORING.get("round", 1)
        tot_rounds = SCORING.get("rounds", 1)

        # 다음 대기 디비전 — saved divisions에서 현재 다음 순서
        next_div = None
        try:
            saved = load_divisions()
            if saved and DIVISION:
                cur_name = DIVISION.get("name","")
                idx = next((i for i,d in enumerate(saved) if d.get("name")==cur_name), -1)
                if idx >= 0 and idx+1 < len(saved):
                    nd = saved[idx+1]
                    next_div = {
                        "name": nd.get("name",""),
                        "performers": [p.get("name","") for p in nd.get("participants",[])]
                    }
        except: pass

        return {
            "type":     "full_state",
            "division": DIVISION,
            "lineup":   list(LINEUP),
            "results":  list(RESULTS),
            "criteria": list(CRITERIA),
            "scoring":  {
                "open":            SCORING["open"],
                "performer":       SCORING["performer"],
                "scores":          pub_scores,
                "score_count":     len(SCORING["scores"]),  # 블라인드 중 제출 수
                "blind":           is_blind,                 # UI가 블라인드 상태 인식
                "result":          SCORING["result"],
                "count":           len(SCORING["scores"]),
                "rounds":          tot_rounds,
                "round":           cur_round,
                "poomsaePerRound": SCORING.get("poomsaePerRound", 1),
                "poomsae_idx":     SCORING.get("poomsae_idx", 1),
            },
            "round_complete": round_complete,
            "can_advance":    round_complete,  # 항상 다운 라운드 가능 (운영자 결정)
            "ceremony_active": CEREMONY_ACTIVE,
            "round_results":  {int(k): [{
                "performer": r["performer"],
                "average": r.get("round_average", r["average"]),
                "rank": r.get("rank", 0)
            } for r in v] for k, v in ROUND_RESULTS.items()},
            "next_division":  next_div,
            "judges":          active,
            "judgeCount":      len(JUDGES),
            "mode":            MODE,
            "instructor_mode": INSTRUCTOR_MODE,
            "instructor_id":   INSTRUCTOR_ID,
            "instructor_name": INSTRUCTOR_NAME,
            "has_instructor":  bool(INSTRUCTOR_TOKEN),
            "licenseTier":     LICENSE["tier"],
            "licenseStatus":   LICENSE["status"],
            "licenseDaysLeft": LICENSE["days_left"],
            "licenseMessage":  LICENSE["message"],
            "licenseCompany":  LICENSE["company"],
            "licenseExpiry":   LICENSE.get("expiry"),
            "networkIP":       IP,
            "serverPort":      HTTP_PORT,
        }

def push_state():
    sse_broadcast(build_state())

# ══════════════════════════════════════════
#  Persist
# ══════════════════════════════════════════
def save():
    try:
        with _lock:
            data = {
                "DIVISION": DIVISION, "LINEUP": LINEUP, "RESULTS": RESULTS,
                "SCORING":  {k: SCORING[k] for k in ("open","performer","result","rounds","round","poomsaePerRound")},
                "CRITERIA": CRITERIA,
                "MODE": MODE, "INSTRUCTOR_MODE": INSTRUCTOR_MODE,
                "INSTRUCTOR_ID": INSTRUCTOR_ID, "INSTRUCTOR_NAME": INSTRUCTOR_NAME,
                "INSTRUCTOR_TOKEN": INSTRUCTOR_TOKEN,
                "ts": time.time()
            }
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = STATE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)
        # 파일 잠금 재시도
        for _ in range(3):
            try:
                os.replace(tmp, STATE_FILE)
                break
            except OSError:
                time.sleep(0.05)
    except Exception as e: log(f"Save error: {e}")

def load():
    global DIVISION, LINEUP, RESULTS, SCORING, CRITERIA
    global MODE, INSTRUCTOR_MODE, INSTRUCTOR_ID, INSTRUCTOR_NAME, INSTRUCTOR_TOKEN
    if not os.path.exists(STATE_FILE): return
    try:
        with open(STATE_FILE, encoding="utf-8") as f: data = json.load(f)
        with _lock:
            if data.get("DIVISION"):                 DIVISION = data["DIVISION"]
            if isinstance(data.get("LINEUP"),  list): LINEUP  = data["LINEUP"]
            if isinstance(data.get("RESULTS"), list): RESULTS = data["RESULTS"]
            if isinstance(data.get("CRITERIA"),list): CRITERIA= data["CRITERIA"]
            sc = data.get("SCORING", {})
            if isinstance(sc, dict):
                SCORING["open"]            = False
                SCORING["performer"]       = sc.get("performer", "")
                SCORING["result"]          = sc.get("result")
                SCORING["rounds"]          = int(sc.get("rounds", 1))
                SCORING["round"]           = int(sc.get("round",  1))
                SCORING["poomsaePerRound"] = int(sc.get("poomsaePerRound", 1))
        if data.get("MODE") in ("training","competition"): MODE = data["MODE"]
        if "INSTRUCTOR_MODE"  in data: INSTRUCTOR_MODE  = bool(data["INSTRUCTOR_MODE"])
        if "INSTRUCTOR_ID"    in data: INSTRUCTOR_ID    = data["INSTRUCTOR_ID"]
        if "INSTRUCTOR_NAME"  in data: INSTRUCTOR_NAME  = data["INSTRUCTOR_NAME"]
        if "INSTRUCTOR_TOKEN" in data: INSTRUCTOR_TOKEN = data["INSTRUCTOR_TOKEN"]

        log(f"Restored: {DIVISION and DIVISION.get('name')}  results={len(RESULTS)}")
    except Exception as e: log(f"Load error: {e}")

# ══════════════════════════════════════════
#  Judge ping sweeper
# ══════════════════════════════════════════
JUDGE_TIMEOUT = 35

def _ping_sweeper():
    while True:
        time.sleep(10)
        now = time.time(); changed = False
        with _lock:
            for j in JUDGES.values():
                was = j.get("active", False)
                j["active"] = (now - j.get("last_seen", 0)) < JUDGE_TIMEOUT
                if was != j["active"]: changed = True
        if changed: push_state()

# ══════════════════════════════════════════
#  핵심 헬퍼
# ══════════════════════════════════════════
def _rank_results():
    def prs_total(r):
        bd = r.get("breakdown", {})
        return round(bd.get("pwr",0.0)+bd.get("rhy",0.0)+bd.get("exp",0.0), 1)

    RESULTS.sort(key=lambda r: (
        1 if r.get("forfeit") else 0,
        -r["average"],
        -prs_total(r),
        r.get("ded_count", 0),
    ))
    for r in RESULTS: r["rematch"] = False
    for i in range(len(RESULTS)-1):
        a, b = RESULTS[i], RESULTS[i+1]
        if (a["average"]==b["average"] and
            prs_total(a)==prs_total(b) and
            a.get("ded_count",0)==b.get("ded_count",0)):
            a["rematch"] = b["rematch"] = True
    for i, r in enumerate(RESULTS): r["rank"] = i+1

def _is_done(name):
    return any(p["name"]==name and p.get("done") for p in LINEUP)

def _clear_scoring():
    SCORING["open"] = False
    SCORING["performer"] = ""
    SCORING["result"] = None
    SCORING["scores"] = {}

def _send_to_hq(hist_data, retries=3, interval=5):
    import urllib.request as _ur
    ip=HQ_CONFIG.get("ip",""); port=HQ_CONFIG.get("port","9000")
    if not ip: return
    ps  = json.dumps(hist_data, ensure_ascii=False, sort_keys=True)
    ck  = hashlib.sha256(ps.encode()).hexdigest()[:16]
    sq  = int(time.time()*1000)&0xFFFFFF
    pkt = {"seq_no":sq,"checksum":ck,"ring_id":HQ_CONFIG.get("ring_id","1"),
           "sent_at":datetime.now().isoformat()[:19],"data":hist_data}
    body = json.dumps(pkt, ensure_ascii=False).encode()
    url  = f"http://{ip}:{port}/api/result"
    for i in range(1, retries+1):
        try:
            req = _ur.Request(url, data=body, method="POST",
                              headers={"Content-Type":"application/json"})
            with _ur.urlopen(req, timeout=8) as r:
                ack = json.loads(r.read())
            if ack.get("ok") and str(ack.get("seq_no"))==str(sq):
                log("HQ ACK ✓"); sse_broadcast({"type":"hq_ack","ok":True,"seq_no":sq}); return
        except Exception as e: log(f"HQ fail ({i}/{retries}): {e}")
        if i < retries: time.sleep(interval)
    sse_broadcast({"type":"hq_ack","ok":False,"error":"전송 실패"})

# ══════════════════════════════════════════
#  Command handlers
# ══════════════════════════════════════════
def cmd_setup_division(msg):
    global DIVISION,LINEUP,RESULTS,SCORING,CRITERIA,JUDGES,judge_counter,_scored_performers
    global MODE, INSTRUCTOR_MODE, INSTRUCTOR_ID, INSTRUCTOR_NAME, INSTRUCTOR_TOKEN, CEREMONY_ACTIVE
    div   = msg.get("division",{})
    parts = div.get("participants",[])
    if not parts or not isinstance(parts,list):
        return {"ok":False,"error":"No participants"}
    for p in parts: p["name"]=str(p.get("name",""))[:50]
    rounds = max(1,min(3,int(msg.get("numRounds",1))))
    ppr    = int(msg.get("poomsaePerRound",1))
    if ppr not in (1,2): ppr=1
    mode   = msg.get("poomsaeMode","free")
    if mode not in ("free","designated"): mode="free"
    div["poomsaeMode"] = mode
    crit = msg.get("criteria")

    # Mode, Instructor, WT Rules
    new_mode = "training"  # DoJang: Training 전용
    instr_mode   = bool(msg.get("instructor_mode", False))
    instr_name   = str(msg.get("instructor_name",""))[:50].strip()
    # 교관 모드 ON 시 새 토큰 생성
    new_token    = str(uuid.uuid4()).replace('-','')[:16] if instr_mode else ''

    with _lock:
        RESULTS=[]; SCORING=fresh_scoring(); JUDGES={}
        judge_counter=0; _scored_performers=set(); CEREMONY_ACTIVE=False
        DIVISION = div
        LINEUP   = [{"id":p["id"],"name":p["name"],"order":i+1,
                     "done":False,"poomsae":p.get("poomsae",[]),
                     "eliminated":False}
                    for i,p in enumerate(parts)]
        CRITERIA = crit if (crit and isinstance(crit,list)) else list(DEFAULT_CRITERIA)
        SCORING["rounds"]=rounds; SCORING["round"]=1; SCORING["poomsaePerRound"]=ppr
        MODE             = new_mode
        INSTRUCTOR_MODE  = instr_mode
        INSTRUCTOR_NAME  = instr_name
        INSTRUCTOR_ID    = ''           # 접속 시 설정
        INSTRUCTOR_TOKEN = new_token
        if LINEUP: SCORING["performer"]=LINEUP[0]["name"]
    log(f"Division setup: {div.get('name')}  {len(parts)} performers  mode={new_mode}  instructor={'ON token='+new_token[:8] if instr_mode else 'OFF'}")
    save(); push_state()
    return {"ok":True}


def cmd_open_scoring(msg):
    performer = str(msg.get("performer",""))[:50]
    with _lock:
        if SCORING["open"]: return {"ok":False,"error":"Already open"}
        # 이미 완전히 finalize된 선수 재채점 방지
        # (partial=True인 경우는 다음 품새 채점이므로 허용)
        already_done = any(r["performer"]==performer for r in RESULTS)
        if already_done: return {"ok":False,"error":"Already finalized"}
        # 같은 선수의 다음 품새 채점인지 확인
        cur_result = SCORING.get("result")
        if cur_result and cur_result.get("performer")==performer and cur_result.get("partial"):
            # 다음 품새 — scores만 초기화, poomsae_idx 유지
            SCORING["open"]      = True
            SCORING["scores"]    = {}
            SCORING["result"]    = None
            SCORING["blind"]     = True
        else:
            # 새 선수 또는 1품새 재시작
            SCORING["open"]         = True
            SCORING["performer"]    = performer
            SCORING["scores"]       = {}
            SCORING["result"]       = None
            SCORING["blind"]        = True
            SCORING["poomsae_idx"]  = 1
            SCORING["poomsae_scores"] = {}
    log(f"Scoring OPEN: {performer}  (poomsae {SCORING['poomsae_idx']}/{SCORING['poomsaePerRound']})")
    save(); push_state()
    return {"ok":True}


def cmd_close_scoring(_msg):
    global _scored_performers
    with _lock:
        SCORING["open"]  = False
        SCORING["blind"] = False
        all_scores = list(SCORING["scores"].values())
        performer  = SCORING["performer"]
        crit_snap  = list(CRITERIA)
        div_snap   = dict(DIVISION) if DIVISION else {}
        ppr        = int(SCORING.get("poomsaePerRound", 1))
        pidx       = int(SCORING.get("poomsae_idx", 1))

    if not performer: return {"ok":False,"error":"No performer"}

    def calc_pr(scores):
        if not scores:
            return {"average":0,"breakdown":{},"judges":0,"scores":[],"prs_total":0,"ded_count":0}
        n = len(scores)
        raw = [s["score"] for s in scores]
        # DoJang: 단순 평균
        avg = round(sum(raw)/n,1)
        bd = {}
        for c in crit_snap:
            vals=[s["breakdown"].get(c["id"],c["max"]) for s in scores if s.get("breakdown")]
            bd[c["id"]]=round(sum(vals)/len(vals),1) if vals else c["max"]
        PRS={"pwr","rhy","exp"}
        prs=round(sum(bd.get(i,0.0) for i in PRS),1)
        acc_id  = next((c["id"] for c in crit_snap if c["id"]=="acc"),None)
        acc_max = next((c["max"] for c in crit_snap if c["id"]=="acc"),4.0)
        ded03=0
        if acc_id:
            for s in scores:
                diff=round(acc_max-s.get("breakdown",{}).get(acc_id,acc_max),1)
                ded03+=int(diff/0.3+1e-9)
        srt=list(scores)
        if MODE=="training" and INSTRUCTOR_ID:
            instr=next((s for s in srt if s.get("judgeId")==INSTRUCTOR_ID),None)
            if instr:
                oth=[s for s in srt if s.get("judgeId")!=INSTRUCTOR_ID]
                oth.sort(key=lambda s:abs(s["score"]-instr["score"]))
                srt=[instr]+oth
        return {"average":avg,"breakdown":bd,"judges":n,"prs_total":prs,"ded_count":ded03,
                "scores":[{"name":s["name"],"judgeId":s.get("judgeId",""),
                           "score":round(s["score"],1),"breakdown":s.get("breakdown",{}),
                           "is_instructor":bool(INSTRUCTOR_ID and s.get("judgeId")==INSTRUCTOR_ID)}
                          for s in srt]}

    pr = calc_pr(all_scores)
    meta = {"forfeit":False,"divisionName":div_snap.get("name",""),
            "eventName":((div_snap.get("eventName1","") or "")+" "+(div_snap.get("eventName2","") or "")).strip(),
            "eventDate":div_snap.get("eventDate",""),"mode":"training"}

    with _lock:
        SCORING["poomsae_scores"][str(pidx)] = pr

        if ppr > 1 and pidx < ppr:
            # 중간 품새 — 다음 품새 대기
            SCORING["poomsae_idx"] = pidx + 1
            SCORING["scores"]      = {}
            SCORING["blind"]       = True
            result = {**pr,"performer":performer,"partial":True,
                      "poomsae_idx":pidx,"poomsaePerRound":ppr,**meta}
            SCORING["result"] = result
            log(f"Poomsae {pidx}/{ppr} closed: {performer}  avg={pr['average']}  → poomsae {pidx+1}")
        else:
            # 마지막 품새 — 전체 평균
            all_pr = [SCORING["poomsae_scores"][k] for k in sorted(SCORING["poomsae_scores"])]
            final_avg = round(sum(p["average"] for p in all_pr)/len(all_pr),1)
            final_bd  = {}
            for c in crit_snap:
                vals=[p["breakdown"].get(c["id"],0) for p in all_pr]
                final_bd[c["id"]]=round(sum(vals)/len(vals),1) if vals else 0
            final_prs=round(sum(p["prs_total"] for p in all_pr)/len(all_pr),1)
            final_ded=sum(p["ded_count"] for p in all_pr)
            result={**pr,"performer":performer,"partial":False,
                    "poomsae_idx":pidx,"poomsaePerRound":ppr,
                    "average":final_avg,"breakdown":final_bd,
                    "prs_total":final_prs,"ded_count":final_ded,
                    "poomsae_results":{k:v for k,v in SCORING["poomsae_scores"].items()},
                    **meta}
            SCORING["result"]=result
            _scored_performers.add(performer)
            log(f"Scoring CLOSED: {performer}  avg={final_avg}  ({ppr} poomsae)")

    save(); push_state()
    log(f"Scoring closed: {performer}  avg={result['average']}  — waiting for operator")
    return {"ok":True}



def cmd_finalize(msg):
    performer = str(msg.get("performer",""))[:50]
    with _lock:
        res          = SCORING.get("result")
        already_done = _is_done(performer)
        in_results   = any(r["performer"]==performer for r in RESULTS)

    if already_done or in_results:
        with _lock: _clear_scoring()
        save(); push_state()
        return {"ok":True,"already":True}

    if not res: return {"ok":False,"error":"No result"}
    if not performer: performer=res.get("performer","")

    with _lock:
        cur_round = SCORING.get("round", 1)
        res["round_average"] = res["average"]
        res["round_num"] = cur_round

        # 합산 총점: 이전 라운드 점수 + 현재 라운드 점수
        prev_avgs = []
        for rnd, rnd_results in ROUND_RESULTS.items():
            prev = next((r for r in rnd_results if r["performer"] == performer), None)
            if prev:
                prev_avgs.append(prev.get("round_average", prev["average"]))
        all_avgs = prev_avgs + [res["round_average"]]
        res["average"] = round(sum(all_avgs), 1)
        res["rounds_scored"] = len(all_avgs)

        RESULTS[:] = [r for r in RESULTS if r["performer"]!=performer]
        RESULTS.append(res)
        for p in LINEUP:
            if p["name"]==performer: p["done"]=True
        _rank_results()
        _clear_scoring()

    log(f"Finalized: {performer}  round={cur_round}  round_avg={res['round_average']}  total={res['average']}  ({res['rounds_scored']} rounds)")
    save(); push_state()
    return {"ok":True}


def cmd_submit_score(msg):
    jid   = str(msg.get("judgeId",""))[:60]
    jname = str(msg.get("judgeName","?"))[:30]
    bd    = msg.get("breakdown",{})
    perf  = str(msg.get("performer",""))[:50]
    if not jid: return {"ok":False,"error":"No judgeId"}
    with _lock:
        if not SCORING["open"]: return {"ok":False,"error":"Not open"}
        if SCORING["performer"]!=perf: return {"ok":False,"error":"Wrong performer"}
        total=0.0; bd_clean={}
        for c in CRITERIA:
            val=round(min(c["max"],max(c.get("min",0.0),float(bd.get(c["id"],c["max"])))),1)
            bd_clean[c["id"]]=val; total+=val
        total=round(total,1)
        if total<=0: return {"ok":False,"error":"Score must be > 0"}
        prev = SCORING["scores"].get(jid,{})
        changed = prev.get("score") != total
        SCORING["scores"][jid]={"name":jname,"judgeId":jid,"score":total,"breakdown":bd_clean}
        count=len(SCORING["scores"])
    if changed:
        log(f"Score: {perf}  {jname}={total}  ({count} total)")
        save(); push_state()
    return {"ok":True,"count":count}


def cmd_judge_join(msg):
    global judge_counter, INSTRUCTOR_ID, INSTRUCTOR_NAME
    jid  = str(msg.get("judgeId",""))[:64]
    name = str(msg.get("name","Guest"))[:30]
    pin  = str(msg.get("pin","")).strip()[:4]
    if not jid: return {"ok":False,"error":"No judgeId"}
    if not license_ok():
        return {"ok":False,"error":"LICENSE_EXPIRED","message":LICENSE["message"]}

    # Training 모드: role=instructor + INSTRUCTOR_MODE ON 확인
    is_instructor = False
    role = str(msg.get("role","")).strip()
    if role == "instructor" and MODE == "training" and INSTRUCTOR_MODE:
        is_instructor = True
        INSTRUCTOR_ID = jid
        name = INSTRUCTOR_NAME or name  # 서버 설정 이름 우선
        log(f"Instructor joined: {name} ({jid[:8]})")

    with _lock:
        if jid not in JUDGES:
            active_cnt=sum(1 for j in JUDGES.values() if j.get("active"))
            lim=LICENSE["judge_limit"]
            if lim>0 and active_cnt>=lim:
                return {"ok":False,"error":"JUDGE_LIMIT","message":f"Limit {lim}"}
            judge_counter+=1
            JUDGES[jid]={"name":name,"number":judge_counter,
                         "active":True,"last_seen":time.time(),
                         "kicked":False,"is_instructor":is_instructor}
        else:
            if JUDGES[jid].get("kicked"):
                return {"ok":False,"error":"KICKED","message":"Access revoked"}
            JUDGES[jid].update({"active":True,"last_seen":time.time(),
                                "name":name,"is_instructor":is_instructor})
        num   = JUDGES[jid]["number"]
        total = len(JUDGES)
        active= sum(1 for j in JUDGES.values() if j.get("active"))
    log(f"Judge #{num}: {name}  active={active}  instructor={is_instructor}")
    push_state()
    return {"ok":True,"judgeNumber":num,"totalJudges":total,
            "active":active,"name":name,"is_instructor":is_instructor}


def cmd_judge_ping(msg):
    jid=str(msg.get("judgeId",""))[:64]
    if not jid: return {"ok":False}
    with _lock:
        if jid in JUDGES: JUDGES[jid]["last_seen"]=time.time()
    return {"ok":True}




def cmd_kick_judge(msg):
    jid=str(msg.get("judgeId",""))[:64]
    with _lock:
        if jid in JUDGES: JUDGES[jid]["kicked"]=True; JUDGES[jid]["active"]=False
        SCORING["scores"].pop(jid,None)
    save(); push_state()
    return {"ok":True}


def cmd_retract_score(msg):
    jid=str(msg.get("judgeId",""))[:60]
    with _lock:
        if jid:
            SCORING["scores"].pop(jid,None)
        else:
            SCORING["open"]=True; SCORING["result"]=None
    save(); push_state()
    return {"ok":True}


def cmd_close_with_check(_msg):
    with _lock:
        submitted=len(SCORING["scores"]); perf=SCORING["performer"]
        SCORING["open"]=False
    save(); push_state()
    return {"ok":True,"submitted":submitted,"performer":perf}


def cmd_confirm_forfeit(msg):
    performer=str(msg.get("performer",""))[:50]
    div_snap=dict(DIVISION) if DIVISION else {}
    res={"performer":performer,"average":0.0,"breakdown":{},"judges":0,
         "scores":[],"prs_total":0.0,"ded_count":0,"forfeit":True,
         "divisionName":div_snap.get("name",""),"eventName":"","eventDate":""}
    with _lock:
        RESULTS[:] = [r for r in RESULTS if r["performer"]!=performer]
        RESULTS.append(res)
        for p in LINEUP:
            if p["name"]==performer: p["done"]=True
        _scored_performers.add(performer)
        _rank_results(); _clear_scoring()
    log(f"Forfeit: {performer}")
    save(); push_state()
    return {"ok":True}



def cmd_start_next_round(msg):
    """
    라운드 종료 후 다음 라운드 시작.
    msg.eliminate = [이름...] (컷오프 대상, 비어있으면 전원 진출)

    동작:
    1. 컷오프 대상 → eliminated=True 마킹
    2. 현재 라운드 결과를 ROUND_RESULTS[round]에 보존
    3. 진출자들의 done=False 리셋
    4. RESULTS 비우고 새 라운드 시작
    5. SCORING 초기화 + round +1
    """
    global RESULTS
    elim_names = [str(n)[:50] for n in msg.get("eliminate", [])]
    with _lock:
        if SCORING["open"]:
            return {"ok":False, "error":"Scoring still open"}

        cur_round = SCORING.get("round", 1)
        tot_rounds = SCORING.get("rounds", 1)

        # 1) 컷오프 마킹
        for p in LINEUP:
            if p["name"] in elim_names:
                p["eliminated"] = True

        # 2) 현재 라운드 결과 보존
        ROUND_RESULTS[cur_round] = list(RESULTS)

        # 3) 다음 라운드 진출자: done 리셋
        survivors = [p for p in LINEUP if not p.get("eliminated")]
        if not survivors:
            return {"ok":False, "error":"No survivors"}

        for p in survivors:
            p["done"] = False

        # 4) RESULTS 비우기, 진출자 첫 번째 = 다음 채점자
        RESULTS[:] = []

        # 5) SCORING 초기화
        survivors.sort(key=lambda p: p.get("order", 99))
        SCORING.update({
            "open":      False,
            "performer": survivors[0]["name"],
            "scores":    {},
            "result":    None,
            "round":     cur_round + 1,
            "blind":     True,
        })

    log(f"ROUND {cur_round} → {cur_round+1} starts. "
        f"Eliminated: {elim_names or 'none'}  Survivors: {len(survivors)}")
    save(); push_state()
    return {"ok":True,
            "round":      cur_round + 1,
            "eliminated": elim_names,
            "survivors":  [p["name"] for p in survivors]}


def cmd_end_division(_msg):
    global DIVISION,LINEUP,RESULTS,SCORING,CRITERIA,JUDGES,judge_counter,_scored_performers,CEREMONY_ACTIVE
    with _lock:
        div_snap=dict(DIVISION) if DIVISION else {}
        res_snap=list(RESULTS); crit_snap=list(CRITERIA)
        jdg_snap={jid:{k:v for k,v in j.items()} for jid,j in JUDGES.items()}
    try:
        if res_snap:
            dn=div_snap.get("name","unknown").replace("/","_").replace(" ","_")
            st=datetime.now().strftime("%Y%m%d_%H%M%S")
            hd={"division":div_snap,"criteria":crit_snap,"results":res_snap,
                "judges":jdg_snap,"saved_at":st}
            os.makedirs(DATA_DIR,exist_ok=True)
            with open(os.path.join(DATA_DIR,f"results_{st}_{dn}.json"),"w",encoding="utf-8") as f:
                json.dump(hd,f,ensure_ascii=False,indent=2)
            if HQ_CONFIG.get("enabled") and HQ_CONFIG.get("ip"):
                threading.Thread(target=_send_to_hq,args=(hd,),daemon=True).start()
    except Exception as e: log(f"History error: {e}")
    with _lock:
        DIVISION=None; LINEUP=[]; RESULTS=[]; CEREMONY_ACTIVE=False
        SCORING=fresh_scoring(); CRITERIA=list(DEFAULT_CRITERIA)
        JUDGES={}; judge_counter=0; _scored_performers=set()
    log("Division ended — reset")
    save(); push_state()
    return {"ok":True}


def cmd_activate_license(msg):
    """Save license key + company to license.key and re-validate."""
    key     = str(msg.get("key",     "")).strip().upper().replace(" ","")
    company = str(msg.get("company", "")).strip()[:60]
    if not key:
        return {"ok": False, "error": "No key provided"}
    try:
        os.makedirs(BASE_DIR, exist_ok=True)
        with open(_LICENSE_FILE, "w", encoding="utf-8") as f:
            f.write(f"{key}\n{company}\n")
        # Re-run license validation
        init_license()
        tier   = LICENSE["tier"]
        status = LICENSE["status"]
        if status == "free" and tier == "free" and LICENSE.get("message","").startswith("Invalid"):
            return {"ok": False, "error": "Invalid key",
                    "message": "Key not recognized — check and try again"}
        push_state()
        return {"ok": True, "tier": tier, "company": LICENSE["company"],
                "days_left": LICENSE["days_left"], "judge_limit": LICENSE["judge_limit"],
                "expiry": LICENSE.get("expiry",""), "message": LICENSE["message"]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def cmd_ceremony(_msg):
    global CEREMONY_ACTIVE
    with _lock:
        all_results = sorted(RESULTS, key=lambda r: r.get("rank", 99))
        div = dict(DIVISION) if DIVISION else {}
        CEREMONY_ACTIVE = True
    sse_broadcast({"type": "ceremony", "top3": all_results,
                   "division": div.get("name",""), "company": div.get("eventName1","")})
    return {"ok":True}


def cmd_cancel_ceremony(_msg):
    global CEREMONY_ACTIVE
    with _lock:
        CEREMONY_ACTIVE = False
    sse_broadcast({"type":"cancel_ceremony"})
    return {"ok":True}


def cmd_set_hq_config(msg):
    global HQ_CONFIG
    with _lock:
        HQ_CONFIG.update({
            "enabled": bool(msg.get("enabled",False)),
            "ip":      str(msg.get("ip",""))[:64],
            "port":    str(msg.get("port","9000"))[:8],
            "ring_id": str(msg.get("ring_id","1"))[:8],
        })
    return {"ok":True}


def cmd_hq_message(msg):
    text=str(msg.get("text",""))[:200]
    if not text: return {"ok":False,"error":"empty"}
    sse_broadcast({"type":"hq_message","text":text,
                   "priority":str(msg.get("priority","normal")),
                   "from":str(msg.get("from","HQ"))[:30],
                   "at":datetime.now().strftime("%H:%M:%S")})
    return {"ok":True}


def cmd_get_state(_msg):
    return build_state()



# ══════════════════════════════════════════
#  디비전 저장/불러오기
# ══════════════════════════════════════════
def load_divisions():
    try:
        with open(DIVISIONS_FILE, encoding="utf-8") as f: return json.load(f)
    except: return []

def save_divisions(divs):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DIVISIONS_FILE,"w",encoding="utf-8") as f:
        json.dump(divs, f, ensure_ascii=False, indent=2)


# ══════════════════════════════════════════
#  핸들러 테이블
# ══════════════════════════════════════════
def cmd_get_instructor_url(_msg):
    """교관 QR URL 반환 — 고정 URL, Instructor Mode가 열쇠"""
    host = f"{IP}:{HTTP_PORT}" if HTTP_PORT != 80 else IP
    url = f"http://{host}/judge.html?role=instructor"
    active = MODE == "training" and INSTRUCTOR_MODE
    return {"ok":True,"url":url,"name":INSTRUCTOR_NAME,"active":active}


HANDLERS = {
    "get_state":            cmd_get_state,
    "get_instructor_url":   cmd_get_instructor_url,
    "setup_division":       cmd_setup_division,
    "open_scoring":         cmd_open_scoring,
    "close_scoring":        cmd_close_scoring,
    "finalize":             cmd_finalize,
    "submit_score":         cmd_submit_score,
    "judge_join":           cmd_judge_join,
    "judge_ping":           cmd_judge_ping,
    "kick_judge":           cmd_kick_judge,
    "retract_score":        cmd_retract_score,
    "close_with_check":     cmd_close_with_check,
    "confirm_forfeit":      cmd_confirm_forfeit,
    "start_next_round":     cmd_start_next_round,
    "end_division":         cmd_end_division,
    "ceremony":             cmd_ceremony,
    "cancel_ceremony":      cmd_cancel_ceremony,
    "set_hq_config":        cmd_set_hq_config,
    "hq_message":           cmd_hq_message,
    "activate_license":     cmd_activate_license,
}

# ══════════════════════════════════════════
#  WSGI app
# ══════════════════════════════════════════
def wsgi_app(environ, start_response):
    path   = environ.get("PATH_INFO", "/").split("?")[0].rstrip("/") or "/"
    method = environ.get("REQUEST_METHOD", "GET").upper()

    if method == "OPTIONS":
        start_response("200 OK", CORS_HDRS); return [b""]

    if path.startswith("/api/") and not license_ok():
        if path == "/api/cmd":
            try:
                n   = int(environ.get("CONTENT_LENGTH", 0) or 0)
                msg = json.loads(environ["wsgi.input"].read(n))
                if msg.get("type") not in ("get_state","verify_password"):
                    body = json.dumps({"ok":False,"error":"LICENSE_EXPIRED",
                                       "message":LICENSE["message"]},ensure_ascii=False).encode()
                    start_response("403 Forbidden",[("Content-Type","application/json")]+CORS_HDRS)
                    return [body]
            except: pass

    # ── SSE ──
    if path == "/api/events" and method == "GET":
        cid, q = sse_register()
        initial = "data: " + json.dumps(build_state(), ensure_ascii=False) + "\n\n"
        def gen():
            yield initial.encode()
            try:
                while True:
                    try:    yield q.get(timeout=20).encode()
                    except queue.Empty: yield b": keepalive\n\n"
            except GeneratorExit: pass
            finally: sse_unregister(cid)
        start_response("200 OK", [
            ("Content-Type",     "text/event-stream"),
            ("Cache-Control",    "no-cache"),
            ("X-Accel-Buffering","no"),
        ] + CORS_HDRS)
        return gen()

    # ── Command ──
    if path == "/api/cmd" and method == "POST":
        try:
            n   = int(environ.get("CONTENT_LENGTH", 0) or 0)
            msg = json.loads(environ["wsgi.input"].read(n))
            t   = msg.get("type", "")
        except Exception as e:
            start_response("400 Bad Request", [("Content-Type","application/json")])
            return [json.dumps({"ok":False,"error":str(e)}).encode()]
        fn = HANDLERS.get(t)
        if not fn:
            start_response("400 Bad Request", [("Content-Type","application/json")])
            return [json.dumps({"ok":False,"error":f"Unknown: {t}"}).encode()]
        try:    result = fn(msg)
        except Exception as e:
            log(f"cmd error [{t}]: {e}")
            start_response("500 Internal Server Error",[("Content-Type","application/json")])
            return [json.dumps({"ok":False,"error":str(e)}).encode()]
        start_response("200 OK",[("Content-Type","application/json")]+CORS_HDRS)
        return [json.dumps(result, ensure_ascii=False).encode()]

    # ── Divisions ──
    if path == "/api/divisions":
        if method == "GET":
            try:
                with open(DIVISIONS_FILE) as f: body = f.read()
            except: body = "[]"
            start_response("200 OK",[("Content-Type","application/json")]+CORS_HDRS)
            return [body.encode()]
        if method == "POST":
            try:
                n      = int(environ.get("CONTENT_LENGTH", 0) or 0)
                parsed = json.loads(environ["wsgi.input"].read(n))
                if not isinstance(parsed, list): raise ValueError()
                tmp = DIVISIONS_FILE + ".tmp"
                os.makedirs(os.path.dirname(DIVISIONS_FILE), exist_ok=True)
                with open(tmp,"w",encoding="utf-8") as f: json.dump(parsed,f,ensure_ascii=False,indent=2)
                os.replace(tmp, DIVISIONS_FILE)
                start_response("200 OK",[("Content-Type","application/json")])
                return [b'{"ok":true}']
            except Exception as e:
                start_response("400 Bad Request",[("Content-Type","application/json")])
                return [json.dumps({"error":str(e)}).encode()]

    # ── Archive (past results) ──
    if path == "/api/archive" and method == "GET":
        try:
            files = sorted(
                [f for f in os.listdir(DATA_DIR) if f.startswith("results_") and f.endswith(".json")],
                reverse=True
            )
            listing = []
            for fn in files:
                try:
                    with open(os.path.join(DATA_DIR, fn), encoding="utf-8") as f:
                        d = json.load(f)
                    listing.append({
                        "file": fn,
                        "division": d.get("division", {}).get("name", ""),
                        "saved_at": d.get("saved_at", ""),
                        "count": len(d.get("results", [])),
                    })
                except: pass
            body = json.dumps(listing, ensure_ascii=False)
        except: body = "[]"
        start_response("200 OK", [("Content-Type", "application/json")] + CORS_HDRS)
        return [body.encode()]

    if path.startswith("/api/archive/") and method == "GET":
        fn = path.split("/")[-1]
        if not fn.startswith("results_") or ".." in fn:
            start_response("403 Forbidden", [("Content-Type", "text/plain")]); return [b"Forbidden"]
        fp = os.path.join(DATA_DIR, fn)
        if not os.path.isfile(fp):
            start_response("404 Not Found", [("Content-Type", "text/plain")]); return [b"Not found"]
        with open(fp, encoding="utf-8") as f: body = f.read()
        start_response("200 OK", [("Content-Type", "application/json")] + CORS_HDRS)
        return [body.encode()]

    # ── Static ──
    if path == "/" or path == "": path = "/index.html"
    fp = os.path.join(BASE_DIR, path.lstrip("/"))
    if not os.path.abspath(fp).startswith(os.path.abspath(BASE_DIR)):
        start_response("403 Forbidden",[("Content-Type","text/plain")]); return [b"Forbidden"]
    if not os.path.isfile(fp):
        start_response("404 Not Found", [("Content-Type","text/plain")]); return [b"Not found"]
    mime = mimetypes.guess_type(fp)[0] or "application/octet-stream"
    hdrs = [("Content-Type", mime)]
    if fp.endswith(".html"):
        hdrs += [("Cache-Control","no-cache,no-store,must-revalidate"),
                 ("Pragma","no-cache"),("Expires","0")]
    start_response("200 OK", hdrs)
    with open(fp,"rb") as f: return [f.read()]

# ══════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════
def main():
    load()
    init_license()
    sep = "="*52
    print(f"\n{sep}")
    print(f"  HANARO POOMSAE SEMINAR — Scoring System")
    print(f"  HTTP + SSE  (single port, no WebSocket)")
    print(sep)
    print(f"\n  Home     : http://{IP}")
    print(f"  Setup    : http://{IP}/setup.html")
    print(f"  Operator : http://{IP}/operator_scoring.html")
    print(f"  Judge    : http://{IP}/judge.html")
    print(f"  Display  : http://{IP}/display_scoring.html")
    print(f"  Report   : http://{IP}/report.html")
    print(f"\n  Folder   : {BASE_DIR}")
    lic = LICENSE
    print(f"\n  License  : {lic['tier'].upper()}  [{lic['status'].upper()}]")
    if lic.get("company"):   print(f"  Org      : {lic['company']}")
    if lic.get("expiry"):    print(f"  Expiry   : {lic['expiry']}")
    if lic.get("days_left") is not None: print(f"  Days left: {lic['days_left']}")
    print(f"  Stop     : Ctrl+C\n{sep}\n")
    threading.Thread(target=_ping_sweeper, daemon=True).start()
    from waitress import serve
    import socket as _sock

    def _port_free(p):
        try:
            s = _sock.socket(_sock.AF_INET, _sock.SOCK_STREAM)
            s.setsockopt(_sock.SOL_SOCKET, _sock.SO_REUSEADDR, 1)
            s.bind(("0.0.0.0", p))
            s.close()
            return True
        except OSError:
            return False

    _port = None
    for _p in [80, 8080, 5000, 8000, 3000, 9000]:
        if _port_free(_p):
            _port = _p
            break
    if _port is None:
        try:
            s = _sock.socket(_sock.AF_INET, _sock.SOCK_STREAM)
            s.bind(("0.0.0.0", 0))
            _port = s.getsockname()[1]
            s.close()
        except OSError:
            _port = 8080

    # Publish the selected port so launcher.py and build_state() can read it
    import builtins as _builtins
    _builtins.HANARO_ACTIVE_PORT = _port
    global HTTP_PORT
    HTTP_PORT = _port

    log(f"Serving on port {_port}…")
    serve(wsgi_app, host="0.0.0.0", port=_port,
          threads=16, connection_limit=500,
          channel_timeout=120, asyncore_use_poll=True)


if __name__ == "__main__":
    import atexit, signal
    def _on_exit():
        save()
        print("HANARO POOMSAE SEMINAR stopped.")
    atexit.register(_on_exit)
    try: signal.signal(signal.SIGBREAK, lambda s,f: exit(0))
    except (AttributeError, OSError): pass
    try: main()
    except KeyboardInterrupt: pass
