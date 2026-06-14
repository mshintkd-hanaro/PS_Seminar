#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HANARO POOMSAE SEMINAR — Load Test Simulator
=============================================
100명 이상의 가상 심사위원이 judge.html과 동일한 방식으로
서버에 접속하고 채점하는 부하 테스트.

사용법:
  python load_test.py                    # 기본: 100명, localhost
  python load_test.py --judges 30        # 30명
  python load_test.py --host 192.168.1.5 # 원격 서버
  python load_test.py --judges 100 --auto-score  # 자동 채점 (scoring open 시 자동 전송)
"""

import argparse, json, time, threading, random, sys, statistics
from datetime import datetime
from urllib import request, error
from collections import defaultdict

# ── 설정 ──
DEFAULT_CRITERIA = [
    {"id": "acc", "name": "Accuracy",             "max": 4.0, "min": 0.0},
    {"id": "pwr", "name": "Speed & Power",        "max": 2.0, "min": 0.0},
    {"id": "rhy", "name": "Rhythm & Balance",     "max": 2.0, "min": 0.0},
    {"id": "exp", "name": "Expression of Energy", "max": 2.0, "min": 0.0},
]

# ── 통계 수집 ──
stats_lock = threading.Lock()
stats = {
    "join_ok": 0,
    "join_fail": 0,
    "join_times": [],
    "score_ok": 0,
    "score_fail": 0,
    "score_times": [],
    "sse_connected": 0,
    "sse_messages": 0,
    "sse_errors": 0,
    "ping_ok": 0,
    "ping_fail": 0,
    "errors": defaultdict(int),
}


def log(msg):
    print(f"[{datetime.now():%H:%M:%S.%f}] {msg}", flush=True)


def api_call(host, cmd_type, payload=None, timeout=10):
    """서버 API 호출 (judge.html의 api() 함수와 동일)"""
    url = f"http://{host}/api/cmd"
    data = {"type": cmd_type}
    if payload:
        data.update(payload)
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    req = request.Request(url, data=body, method="POST",
                          headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            elapsed = time.perf_counter() - t0
            return json.loads(resp.read()), elapsed
    except Exception as e:
        elapsed = time.perf_counter() - t0
        return {"ok": False, "error": str(e)}, elapsed


def random_breakdown(criteria=None):
    """랜덤 채점 점수 생성 (실제 심사위원처럼 편차 있게)"""
    crit = criteria or DEFAULT_CRITERIA
    bd = {}
    for c in crit:
        max_v = c["max"]
        min_v = c.get("min", 0.0)
        # 실제 채점 패턴: 대부분 높은 점수, 가끔 감점
        if c["id"] == "acc":
            # Accuracy: 0.3 단위 감점 (0~3회)
            deductions = random.choices([0, 1, 2, 3], weights=[30, 40, 20, 10])[0]
            val = max_v - (deductions * 0.3)
        else:
            # PRS: 0.1 단위 감점 (0~3회)
            deductions = random.choices([0, 1, 2, 3], weights=[25, 35, 25, 15])[0]
            val = max_v - (deductions * 0.1)
        bd[c["id"]] = round(max(min_v, min(max_v, val)), 1)
    return bd


class VirtualJudge(threading.Thread):
    """가상 심사위원 — judge.html의 동작을 그대로 시뮬레이션"""

    def __init__(self, judge_num, host, auto_score=False, score_delay=(1.0, 5.0)):
        super().__init__(daemon=True)
        self.judge_num = judge_num
        self.host = host
        self.auto_score = auto_score
        self.score_delay = score_delay
        self.judge_id = f"load-test-{judge_num}-{random.randint(1000, 9999)}"
        self.judge_name = f"Bot #{judge_num}"
        self.connected = False
        self.scoring_open = False
        self.current_performer = ""
        self.criteria = list(DEFAULT_CRITERIA)
        self.submitted = False
        self.sse_thread = None
        self.running = True
        self.last_state = None

    def run(self):
        # 1) Join (접속 시간 분산: 0~2초)
        time.sleep(random.uniform(0, 2.0))
        self._join()
        if not self.connected:
            return

        # 2) SSE 연결
        self._start_sse()

        # 3) Ping loop (20초 간격, judge.html과 동일)
        while self.running:
            time.sleep(20)
            self._ping()

    def _join(self):
        """judge_join API 호출"""
        r, elapsed = api_call(self.host, "judge_join", {
            "judgeId": self.judge_id,
            "name": self.judge_name,
        })
        with stats_lock:
            stats["join_times"].append(elapsed)
            if r.get("ok"):
                stats["join_ok"] += 1
                self.connected = True
                num = r.get("judgeNumber", "?")
                log(f"  Judge #{self.judge_num} joined (server #{num}) [{elapsed*1000:.0f}ms]")
            else:
                stats["join_fail"] += 1
                stats["errors"][r.get("error", "unknown")] += 1
                log(f"  Judge #{self.judge_num} FAIL: {r.get('error')} [{elapsed*1000:.0f}ms]")

    def _ping(self):
        """judge_ping API 호출"""
        if not self.connected or not self.running:
            return
        r, _ = api_call(self.host, "judge_ping", {"judgeId": self.judge_id}, timeout=5)
        with stats_lock:
            if r.get("ok"):
                stats["ping_ok"] += 1
            else:
                stats["ping_fail"] += 1

    def _start_sse(self):
        """SSE 스트림 연결 (EventSource 시뮬레이션)"""
        self.sse_thread = threading.Thread(target=self._sse_loop, daemon=True)
        self.sse_thread.start()

    def _sse_loop(self):
        """SSE 이벤트 수신 루프"""
        import http.client
        while self.running:
            try:
                # HTTP 연결 유지
                host_parts = self.host.split(":")
                hostname = host_parts[0]
                port = int(host_parts[1]) if len(host_parts) > 1 else 80
                conn = http.client.HTTPConnection(hostname, port, timeout=30)
                conn.request("GET", "/api/events")
                resp = conn.getresponse()

                with stats_lock:
                    stats["sse_connected"] += 1

                buf = ""
                while self.running:
                    chunk = resp.read(4096)
                    if not chunk:
                        break
                    buf += chunk.decode("utf-8", errors="replace")

                    while "\n\n" in buf:
                        msg, buf = buf.split("\n\n", 1)
                        for line in msg.split("\n"):
                            if line.startswith("data: "):
                                try:
                                    data = json.loads(line[6:])
                                    self._handle_state(data)
                                    with stats_lock:
                                        stats["sse_messages"] += 1
                                except json.JSONDecodeError:
                                    pass
                conn.close()
            except Exception:
                with stats_lock:
                    stats["sse_errors"] += 1
                if self.running:
                    time.sleep(3)  # 재접속 대기

    def _handle_state(self, msg):
        """상태 메시지 처리 (judge.html handleState와 동일 로직)"""
        if msg.get("type") != "full_state":
            return
        self.last_state = msg

        # 서버 criteria 업데이트
        if msg.get("criteria"):
            self.criteria = msg["criteria"]

        sc = msg.get("scoring", {})

        if sc.get("open") and sc.get("performer"):
            new_perf = sc["performer"]
            if new_perf != self.current_performer:
                self.current_performer = new_perf
                self.submitted = False
                self.scoring_open = True

                # auto_score: 랜덤 딜레이 후 점수 전송
                if self.auto_score and not self.submitted:
                    delay = random.uniform(*self.score_delay)
                    threading.Timer(delay, self._submit_score).start()

        elif not sc.get("open"):
            self.scoring_open = False
            self.current_performer = ""

    def _submit_score(self):
        """점수 제출 (judge.html sendNow와 동일)"""
        if not self.scoring_open or not self.current_performer or self.submitted:
            return

        bd = random_breakdown(self.criteria)
        total = round(sum(bd.values()), 1)

        r, elapsed = api_call(self.host, "submit_score", {
            "judgeId": self.judge_id,
            "judgeName": self.judge_name,
            "performer": self.current_performer,
            "score": total,
            "breakdown": bd,
        })

        with stats_lock:
            stats["score_times"].append(elapsed)
            if r.get("ok"):
                stats["score_ok"] += 1
                self.submitted = True
            else:
                stats["score_fail"] += 1
                stats["errors"][r.get("error", "unknown")] += 1

    def stop(self):
        self.running = False


def run_connection_burst(host, num_judges, auto_score, score_delay):
    """Phase 1: 동시 접속 테스트"""
    log(f"\n{'='*60}")
    log(f"  LOAD TEST: {num_judges} virtual judges → {host}")
    log(f"  Auto-score: {'ON' if auto_score else 'OFF'}")
    log(f"{'='*60}\n")

    # 서버 상태 확인
    log("Checking server...")
    r, t = api_call(host, "get_state")
    if not r.get("type"):
        log(f"ERROR: Server not responding at {host}")
        log(f"  Response: {r}")
        sys.exit(1)
    div = r.get("division")
    log(f"Server OK [{t*1000:.0f}ms] — Division: {div.get('name') if div else 'NONE'}")
    log(f"  License: {r.get('licenseTier','?')}  Judge limit: {r.get('judgeCount',0)} connected\n")

    # 가상 심사위원 생성 & 시작
    log(f"Spawning {num_judges} virtual judges...")
    judges = []
    for i in range(1, num_judges + 1):
        j = VirtualJudge(i, host, auto_score=auto_score, score_delay=score_delay)
        judges.append(j)

    t0 = time.perf_counter()
    for j in judges:
        j.start()

    # 모든 join 완료 대기 (최대 30초)
    deadline = time.time() + 30
    while time.time() < deadline:
        with stats_lock:
            done = stats["join_ok"] + stats["join_fail"]
        if done >= num_judges:
            break
        time.sleep(0.2)

    join_elapsed = time.perf_counter() - t0

    # 결과 출력
    with stats_lock:
        ok = stats["join_ok"]
        fail = stats["join_fail"]
        times = stats["join_times"]

    log(f"\n{'─'*50}")
    log(f"  CONNECTION RESULTS ({join_elapsed:.1f}s total)")
    log(f"{'─'*50}")
    log(f"  Success : {ok}/{num_judges}")
    log(f"  Failed  : {fail}/{num_judges}")
    if times:
        log(f"  Latency : avg={statistics.mean(times)*1000:.0f}ms  "
            f"p50={statistics.median(times)*1000:.0f}ms  "
            f"p95={sorted(times)[int(len(times)*0.95)]*1000:.0f}ms  "
            f"max={max(times)*1000:.0f}ms")

    if stats["errors"]:
        log(f"  Errors  :")
        for err, cnt in stats["errors"].items():
            log(f"    {err}: {cnt}")

    return judges


def run_scoring_burst(host, judges, num_rounds=3):
    """Phase 2: 동시 채점 테스트 (수동 모드 — 서버에서 scoring을 open해야 함)"""
    if not any(j.connected for j in judges):
        log("No connected judges — skipping scoring test")
        return

    connected = sum(1 for j in judges if j.connected)
    log(f"\n{'─'*50}")
    log(f"  SCORING TEST — {connected} judges ready")
    log(f"{'─'*50}")

    if not judges[0].auto_score:
        log("\n  Auto-score is OFF.")
        log("  To test scoring load:")
        log("    1. Open operator_scoring.html in browser")
        log("    2. Click 'Start Scoring' for a performer")
        log("    3. Run this script with --auto-score flag")
        log("    4. Virtual judges will submit scores automatically\n")
        log("  Or manually trigger scoring burst with --burst flag\n")
    else:
        log("\n  Auto-score is ON — judges will submit when scoring opens.")
        log("  Open operator_scoring.html and start scoring a performer.\n")


def run_manual_burst(host, num_judges, performer):
    """수동 burst: 지정된 performer에 대해 즉시 N명이 동시 채점"""
    log(f"\n{'='*60}")
    log(f"  SCORING BURST: {num_judges} judges → '{performer}'")
    log(f"{'='*60}\n")

    threads = []
    results = []
    results_lock = threading.Lock()

    def submit_one(idx):
        jid = f"burst-{idx}-{random.randint(1000, 9999)}"
        name = f"Burst #{idx}"

        # Join
        r, t_join = api_call(host, "judge_join", {"judgeId": jid, "name": name})
        if not r.get("ok"):
            with results_lock:
                results.append({"idx": idx, "join": False, "error": r.get("error")})
            return

        # 랜덤 딜레이 (실제 채점 시뮬레이션)
        time.sleep(random.uniform(0.5, 3.0))

        # Score
        bd = random_breakdown()
        total = round(sum(bd.values()), 1)
        r, t_score = api_call(host, "submit_score", {
            "judgeId": jid, "judgeName": name,
            "performer": performer, "score": total, "breakdown": bd,
        })
        with results_lock:
            results.append({
                "idx": idx, "join": True, "score_ok": r.get("ok"),
                "total": total, "t_join": t_join, "t_score": t_score,
                "error": r.get("error") if not r.get("ok") else None,
            })

    t0 = time.perf_counter()
    for i in range(1, num_judges + 1):
        t = threading.Thread(target=submit_one, args=(i,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join(timeout=30)

    elapsed = time.perf_counter() - t0

    # 결과
    ok = [r for r in results if r.get("score_ok")]
    fail = [r for r in results if not r.get("score_ok")]

    log(f"\n{'─'*50}")
    log(f"  BURST RESULTS ({elapsed:.1f}s)")
    log(f"{'─'*50}")
    log(f"  Scores submitted : {len(ok)}/{num_judges}")
    log(f"  Failed           : {len(fail)}")

    if ok:
        join_times = [r["t_join"] for r in ok]
        score_times = [r["t_score"] for r in ok]
        totals = [r["total"] for r in ok]
        log(f"  Join latency     : avg={statistics.mean(join_times)*1000:.0f}ms  "
            f"max={max(join_times)*1000:.0f}ms")
        log(f"  Score latency    : avg={statistics.mean(score_times)*1000:.0f}ms  "
            f"max={max(score_times)*1000:.0f}ms")
        log(f"  Score range      : {min(totals):.1f} ~ {max(totals):.1f}  "
            f"avg={statistics.mean(totals):.1f}")

    if fail:
        log(f"  Errors:")
        for r in fail:
            log(f"    #{r['idx']}: {r.get('error', 'unknown')}")


def run_sse_stress(host, num_connections):
    """Phase 3: SSE 동시접속 스트레스 테스트"""
    import http.client

    log(f"\n{'='*60}")
    log(f"  SSE STRESS TEST: {num_connections} simultaneous connections")
    log(f"{'='*60}\n")

    connections = []
    connected = 0
    failed = 0
    lock = threading.Lock()

    def sse_connect(idx):
        nonlocal connected, failed
        try:
            host_parts = host.split(":")
            hostname = host_parts[0]
            port = int(host_parts[1]) if len(host_parts) > 1 else 80
            conn = http.client.HTTPConnection(hostname, port, timeout=10)
            conn.request("GET", "/api/events")
            resp = conn.getresponse()
            # 첫 메시지 수신
            chunk = resp.read(4096)
            with lock:
                connected += 1
                connections.append(conn)
            if idx % 10 == 0:
                log(f"  SSE #{idx} connected ({connected} total)")
        except Exception as e:
            with lock:
                failed += 1
            if idx % 10 == 0:
                log(f"  SSE #{idx} FAILED: {e}")

    t0 = time.perf_counter()
    threads = []
    for i in range(1, num_connections + 1):
        t = threading.Thread(target=sse_connect, args=(i,))
        threads.append(t)
        t.start()
        if i % 20 == 0:
            time.sleep(0.1)  # 약간의 분산

    for t in threads:
        t.join(timeout=15)

    elapsed = time.perf_counter() - t0

    log(f"\n{'─'*50}")
    log(f"  SSE RESULTS ({elapsed:.1f}s)")
    log(f"{'─'*50}")
    log(f"  Connected : {connected}/{num_connections}")
    log(f"  Failed    : {failed}/{num_connections}")
    log(f"  Rate      : {connected/elapsed:.0f} connections/sec")

    # 정리
    for conn in connections:
        try:
            conn.close()
        except Exception:
            pass

    return connected


def print_final_summary():
    """최종 통계 요약"""
    with stats_lock:
        log(f"\n{'='*60}")
        log(f"  FINAL SUMMARY")
        log(f"{'='*60}")
        log(f"  Joins     : {stats['join_ok']} ok / {stats['join_fail']} fail")
        log(f"  Scores    : {stats['score_ok']} ok / {stats['score_fail']} fail")
        log(f"  SSE       : {stats['sse_connected']} connected / "
            f"{stats['sse_messages']} msgs / {stats['sse_errors']} errors")
        log(f"  Pings     : {stats['ping_ok']} ok / {stats['ping_fail']} fail")

        if stats["join_times"]:
            jt = stats["join_times"]
            log(f"  Join time : avg={statistics.mean(jt)*1000:.0f}ms  "
                f"max={max(jt)*1000:.0f}ms")
        if stats["score_times"]:
            st = stats["score_times"]
            log(f"  Score time: avg={statistics.mean(st)*1000:.0f}ms  "
                f"max={max(st)*1000:.0f}ms")

        if stats["errors"]:
            log(f"  Errors:")
            for err, cnt in sorted(stats["errors"].items(), key=lambda x: -x[1]):
                log(f"    {err}: {cnt}")
        log(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(
        description="HANARO POOMSAE SEMINAR — Load Test Simulator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python load_test.py --judges 15              # 15명 접속 테스트
  python load_test.py --judges 30 --auto-score # 30명 자동 채점
  python load_test.py --judges 100 --sse-only  # SSE 100 동시접속
  python load_test.py --burst 100 --performer "John" # 100명 동시 채점 burst
        """)
    parser.add_argument("--host", default="localhost",
                        help="Server address (default: localhost)")
    parser.add_argument("--judges", type=int, default=100,
                        help="Number of virtual judges (default: 100)")
    parser.add_argument("--auto-score", action="store_true",
                        help="Auto-submit random scores when scoring opens")
    parser.add_argument("--burst", action="store_true",
                        help="Burst mode: all judges score simultaneously")
    parser.add_argument("--performer", default="",
                        help="Performer name for burst mode")
    parser.add_argument("--sse-only", action="store_true",
                        help="Only test SSE connections (no scoring)")
    parser.add_argument("--duration", type=int, default=60,
                        help="Test duration in seconds (default: 60)")
    parser.add_argument("--score-delay", type=float, nargs=2, default=[1.0, 5.0],
                        metavar=("MIN", "MAX"),
                        help="Score submission delay range in seconds (default: 1.0 5.0)")

    args = parser.parse_args()

    # SSE-only 모드
    if args.sse_only:
        run_sse_stress(args.host, args.judges)
        return

    # Burst 모드
    if args.burst:
        if not args.performer:
            log("ERROR: --burst requires --performer 'Name'")
            log("  First open scoring in operator_scoring.html,")
            log("  then run: python load_test.py --burst --performer 'Name' --judges 100")
            sys.exit(1)
        run_manual_burst(args.host, args.judges, args.performer)
        return

    # 일반 모드: 접속 → SSE → (자동채점 대기)
    judges = run_connection_burst(args.host, args.judges, args.auto_score,
                                  tuple(args.score_delay))
    run_scoring_burst(args.host, judges)

    log(f"\n  Running for {args.duration}s... (Ctrl+C to stop early)\n")
    log(f"  Tip: Open operator_scoring.html and start scoring!")
    log(f"  Judges will {'auto-submit scores' if args.auto_score else 'stay connected (use --auto-score to auto-submit)'}.\n")

    try:
        start = time.time()
        while time.time() - start < args.duration:
            time.sleep(5)
            with stats_lock:
                active_sse = stats["sse_connected"]
                msgs = stats["sse_messages"]
                sc_ok = stats["score_ok"]
            elapsed = int(time.time() - start)
            log(f"  [{elapsed}s] SSE={active_sse}  msgs={msgs}  scores={sc_ok}")
    except KeyboardInterrupt:
        log("\n  Stopping...")

    # 정리
    for j in judges:
        j.stop()

    print_final_summary()


if __name__ == "__main__":
    main()
