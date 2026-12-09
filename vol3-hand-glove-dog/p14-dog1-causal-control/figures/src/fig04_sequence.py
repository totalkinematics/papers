"""Record the causal-acknowledgement facts drawn in Figure 4 from the pinned dog1 sources.

Reads the pinned commit of a dog1 checkout with read-only `git show` and
writes figures/data/fig04_sequence.json. Nothing in the checkout is modified
and nothing is written into it.

What is recorded, each with the file and line range it was read from:

* the rates and links in the lifeline header (cad/parameters.py): app
  command period, WebSocket port, UART baud, control rate, telemetry rate,
  CAN bit rate, CAN setpoint rate and drive heartbeat period;
* the bridge constants (firmware/pi/dog1_pi/server.py): transmit-queue
  capacity, in-flight window and the observation-gated stale-byte TTL;
* the browser constants (app/src/main.js, app/src/limits.json): Sync retry
  interval, telemetry staleness and the arm confirmation deadline;
* the wire constants (firmware/pi/dog1_pi/link.py): the Sync type byte, the
  SLIP END and ESC bytes, and the telemetry byte offsets of the ack flags,
  command ack and sync ack, computed from the struct format and checked
  against the order in which encode() packs them;
* one anchor per message and note drawn in the figure: where the app
  numbers a command, where the bridge queues it without a wire byte and
  allocates the byte only when the frame leaves, where the Teensy stamps it
  on read and promotes it after update and mode sync only while no arm
  request is pending, where the bridge maps an echoed byte back to the
  client sequence and quarantines stale bytes, where the app confirms, pauses
  and resolves the Sync barrier, and every site of the link reset with the
  drops and the ESC 0x00 END annulment, plus both SLIP decoders.

Every anchor is found by exact source text (a trailing "…" makes it a prefix),
never by a hardcoded line number, so a drift fails loudly.

Usage:  python figures/src/fig04_sequence.py --repo <dog1 checkout>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

PIN = "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a"
OUT = Path(__file__).resolve().parents[1] / "data"
SERVER, MAIN, SAFETY_H = "firmware/pi/dog1_pi/server.py", "firmware/src/main.cpp", "firmware/include/safety.h"
LINK_CPP, LINK_PY, APP, LIMITS = ("firmware/src/link.cpp", "firmware/pi/dog1_pi/link.py", "app/src/main.js",
                                  "app/src/limits.json")
PARAMS = "cad/parameters.py"
FILES = (SERVER, MAIN, SAFETY_H, LINK_CPP, LINK_PY, APP, LIMITS, PARAMS)
PARAM_NAMES = ("APP_COMMAND_PERIOD_MS", "STREAM_PORT", "LINK_BAUD", "CONTROL_RATE_HZ", "TELEMETRY_RATE_HZ",
               "CAN_BAUD", "CAN_COMMAND_RATE_HZ", "DRIVER_HEARTBEAT_MS")


def show(repo, path):
    return subprocess.run(["git", "-C", str(repo), "show", "%s:%s" % (PIN, path)], check=True,
                          capture_output=True).stdout


class Source:
    """Lines of one pinned file, with exact-text anchors."""

    def __init__(self, path, data: bytes):
        self.path = path
        self.lines = data.decode("utf-8").splitlines()

    def _is(self, i, text):
        s = self.lines[i].strip()
        return s.startswith(text[:-1]) if text.endswith("\u2026") else s == text

    def find(self, text, occ=0, after=0):
        """1-based line of the occ-th line at or after line `after` whose stripped text is `text`."""
        hits = [i + 1 for i in range(max(after - 1, 0), len(self.lines)) if self._is(i, text)]
        if len(hits) <= occ:
            raise SystemExit("%s: %r found %d times after line %d" % (self.path, text, len(hits), after))
        return hits[occ]

    def count(self, text):
        return sum(1 for i in range(len(self.lines)) if self._is(i, text))

    def rec(self, a, b, what):
        return {"file": self.path, "lines": [a, b], "what": what,
                "first": self.lines[a - 1].strip(), "last": self.lines[b - 1].strip()}

    def span(self, start, end=(), what="", occ=0, after=0):
        """From the occ-th `start` line (at or after `after`) to the last of the `end` texts,
        each searched in turn after the previous one."""
        a = self.find(start, occ, after)
        b = a
        for t in ((end,) if isinstance(end, str) else end):
            b = self.find(t, 0, b + 1)
        return self.rec(a, b, what)

    def block(self, start, what="", occ=0, after=0):
        """From `start` to the first later line that is exactly '}' at column 0 (a top-level
        function body in C++ or JavaScript)."""
        a = self.find(start, occ, after)
        for i in range(a, len(self.lines)):
            if self.lines[i] == "}":
                return self.rec(a, i + 1, what)
        raise SystemExit("%s: no closing brace after line %d" % (self.path, a))

    def line(self, text, what="", occ=0, after=0, unique=False):
        if unique and self.count(text) != 1:
            raise SystemExit("%s: %r is not unique (%d)" % (self.path, text, self.count(text)))
        n = self.find(text, occ, after)
        return self.rec(n, n, what)


def constant(src: Source, pattern: str, what: str, cast=int):
    hits = [(i + 1, m.group(1)) for i, ln in enumerate(src.lines) for m in [re.match(pattern, ln)] if m]
    if len(hits) != 1:
        raise SystemExit("%s: %r matched %d lines" % (src.path, pattern, len(hits)))
    n, v = hits[0]
    return {"value": cast(v), "file": src.path, "line": n, "what": what, "text": src.lines[n - 1].strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="dog1 checkout holding the pinned commit")
    repo = Path(ap.parse_args().repo)
    blobs = {p: show(repo, p) for p in FILES}
    src = {p: Source(p, b) for p, b in blobs.items()}
    sv, mc, sh, lc, lp, app, lim, par = (src[p] for p in FILES)

    # ------------------------------------------------------------ constants
    what = {"APP_COMMAND_PERIOD_MS": "browser command period (20 Hz)", "STREAM_PORT": "WebSocket port",
            "LINK_BAUD": "Pi 4 UART3 <-> Teensy Serial1 baud", "CONTROL_RATE_HZ": "firmware control tick",
            "TELEMETRY_RATE_HZ": "Teensy telemetry rate", "CAN_BAUD": "CAN bit rate",
            "CAN_COMMAND_RATE_HZ": "setpoint rate per drive", "DRIVER_HEARTBEAT_MS": "drive heartbeat period"}
    constants = {name: constant(par, r"%s\s*=\s*([0-9]+)\b" % name, what[name]) for name in PARAM_NAMES}
    constants["TX_MAX"] = constant(sv, r"TX_MAX\s*=\s*([0-9]+)\b", "bridge transmit-queue capacity (intents)")
    constants["_ACK_WINDOW_MAX"] = constant(sv, r"_ACK_WINDOW_MAX\s*=\s*([0-9]+)\b",
                                            "in-flight wire seqs per channel")
    constants["STALE_ACK_TTL_S"] = constant(sv, r"STALE_ACK_TTL_S\s*=\s*([0-9.]+)\b",
                                            "observation-gated stale-byte TTL", float)
    constants["SYNC_RETRY_MS"] = constant(app, r"const SYNC_RETRY_MS\s*=\s*([0-9]+);", "Sync retry interval")
    constants["TELEMETRY_STALE_MS"] = constant(app, r"const TELEMETRY_STALE_MS\s*=\s*([0-9]+);",
                                               "telemetry counts as stale after")
    constants["arm_confirm_ms"] = constant(lim, r'\s*"arm_confirm_ms":\s*([0-9]+),', "Arm/Resume confirmation deadline")
    constants["TYPE_SYNC"] = constant(lp, r"TYPE_SYNC\s*=\s*(0x[0-9A-Fa-f]+)\b", "Sync type byte", str)
    constants["END"] = constant(lp, r"END\s*=\s*(0x[0-9A-Fa-f]+)\b", "SLIP END", str)
    constants["ESC"] = constant(lp, r"ESC\s*=\s*(0x[0-9A-Fa-f]+)\b", "SLIP ESC", str)
    tel = constant(lp, r'_TELEMETRY\s*=\s*struct\.Struct\("([^"]+)"\)', "telemetry struct format", str)
    fmt = tel["value"]
    if not fmt.endswith("3B"):
        raise SystemExit("telemetry struct does not end with three bytes: %s" % fmt)
    first_ack = struct.calcsize(fmt[:-2])
    pack_end = lp.line("*self.joint_mrad, self.ack_flags & 0xFF, self.cmd_ack & 0xFF, self.sync_ack & 0xFF)",
                       "Telemetry.encode packs ack flags, command ack, sync ack last", unique=True)
    tel_bytes = {"ack_flags": first_ack, "cmd_ack": first_ack + 1, "sync_ack": first_ack + 2,
                 "length_without_crc": struct.calcsize(fmt), "struct": tel, "pack_order": pack_end}
    if constants["DRIVER_HEARTBEAT_MS"]["value"] <= 0:
        raise SystemExit("heartbeat period is not positive")

    # -------------------------------------------------------------- anchors
    reset = sv.find("def _reset_acks(self, *, link_reset: bool = False) -> None:", 0)
    alloc = sv.find("def _alloc_seq(")
    A = {
        # Band 1: command confirmation
        "app_numbers_command": app.line("const seq = driver ? ++state.cmdSeq : undefined;",
                                        "app numbers each driver command with the next client seq c",
                                        unique=True),
        "app_cmd_seq_state": app.line("cmdSeq: 0,\u2026", "monotonic client command seq", unique=True),
        "bridge_queues_without_u": sv.span("self._write(", "cmd.flags,",
                                           "bridge queues the intent with its client seq, no wire byte yet",
                                           after=sv.find("taking_over = viewer and not self._just_demoted(ws)")),
        "bridge_write": sv.span("def _write(self, data: bytes | _QueuedCommand | _QueuedSync, flags: int) -> None:",
                                "self._flush()", "queue an intent (same-flag collapse, TX_MAX eviction)", occ=0),
        "tx_max_eviction": sv.line("while len(self.tx) > TX_MAX:", "TX_MAX eviction of the oldest intent",
                                   unique=True),
        "wire_pop_allocation": sv.span("def _flush(self) -> None:", ("_, item = self.tx.popleft()",
                                                                     "self._tx_buf_seq = u_seq"),
                                       "u allocated only when _flush pops an intent into tx_buf"),
        "alloc_seq": sv.span("def _alloc_seq(", "return tail_u, cur, tail_u, now, None",
                             "allocator: bounded window, overflow barrier, tail reuse"),
        "window_check": sv.line("if free_count >= 2 and len(queue) < _ACK_WINDOW_MAX:",
                                "at most 254 in flight and >= 2 free bytes, else barrier", unique=True),
        "u_never_zero": sv.span("def _next_uart_seq(cur: int, avoid: set[int]) -> int | None:", "return None",
                                "next wire seq skips 0 and quarantined bytes"),
        "teensy_stamps_command": mc.span("if (lk::decodeCommand(gRx.data(), gRx.size(), c)) {",
                                         "if (c.flags & lk::kFlagClearFault) gSupervisor.requestClearFault(now_ms);",
                                         "Teensy stamps u on decode and hands the command to the supervisor"),
        "rx_cmd_seq": mc.line("gRxCmdSeq = c.seq;", "received wire seq", unique=True),
        "tick": mc.span("if (nowUs - lastCtrl >= kCtrlPeriodUs) {", ("(void)gSupervisor.update(nowMs);",
                                                                  "syncMode(nowMs);",
                                                                  "if (!gSupervisor.armPending()) {",
                                                                  "gAppliedCmdSeq = gRxCmdSeq;",
                                                                  "gAppliedSyncSeq = gRxSyncSeq;"),
                        "1 kHz tick: update, mode sync, then ack <- u only while no arm request is pending"),
        "update": mc.line("(void)gSupervisor.update(nowMs);", "supervisor update", unique=True),
        "mode_sync": mc.line("syncMode(nowMs);", "mode sync", after=mc.find("(void)gSupervisor.update(nowMs);")),
        "holdback": mc.line("if (!gSupervisor.armPending()) {", "holdback gate", unique=True),
        "applied_cmd": mc.line("gAppliedCmdSeq = gRxCmdSeq;", "applied command ack <- u", unique=True),
        "applied_sync": mc.line("gAppliedSyncSeq = gRxSyncSeq;", "applied sync ack <- u (same gate)",
                                unique=True),
        "arm_pending": sh.line("bool armPending() const { return mode_ == Mode::Idle && enable_ && arm_request_; }",
                               "Idle arm request deferred waiting for post-clear heartbeats", unique=True),
        "targets_then_closed_loop": mc.span("if (from == Mode::Idle) {", "gClosedLoopAtUs = now_us + kClosedLoopAfterUs;",
                                            "Idle -> Active: targets captured and sent, closed loop pending"),
        "closed_loop_request": mc.span("if (gClosedLoopPending && (gMode == Mode::Active || gMode == Mode::Holding) &&",
                                       "setAllAxes(od::kClosedLoop);",
                                       "closed loop requested once the targets have left the CAN TX path"),
        "telemetry_ack_fields": mc.span("t.ack_flags = static_cast<uint8_t>((gAppliedCmdValid ? lk::kAckCmdValid : 0u) |",
                                        "t.sync_ack = \u2026", "telemetry carries the applied acks"),
        "bridge_maps_back": sv.span("def _resolve_ack(", "return uart_ack, new_acked, overflow_seq, overflow_at",
                                    "echoed u matched in flight, popped up to it, mapped back to client seq"),
        "telemetry_acks": sv.span("def _process_telemetry_acks(", "self._last_tel_at = now",
                                  "both channels resolved per telemetry frame; observation time recorded"),
        "json_ack_out": sv.line("broadcast(self._readers(), json.dumps(t.to_json(ack=self._cmd_acked, "
                                "sync_ack=self._sync_acked)))", "telemetry JSON carries ack and sync ack as client "
                                "seqs", unique=True),
        "prune_stale": sv.span("def _prune_stale(", "return overflow_seq, overflow_at",
                               "observation-gated TTL: stale byte freed only once t_q <= t_tel - 2.0 s"),
        "ttl_cutoff": sv.line("cutoff = last_tel_at - STALE_ACK_TTL_S", "cutoff from the last observed telemetry",
                              unique=True),
        "bound_stale": sv.span("def _bound_stale(", "del stale[victim]", "quarantine bounded, FIFO eviction"),
        "finish_tx_buf": sv.span("def _finish_tx_buf(self) -> None:", "self._cmd_overflow_at = now",
                                 "send time refreshed at write completion"),
        "app_confirms": app.span("// 1. Causal ack-gated resolution of in-flight Arm / Resume confirmation\u2026",
                                 ("if (ack !== null && ack >= cmdSeq) {", "state.armConfirmedAck = true;"),
                                 "Arm/Resume confirmed only when ack >= c and the mode matches"),
        "app_reads_acks": app.span("const ack = seqNum(e.detail.ack);", "const syncAck = seqNum(e.detail.sync_ack);",
                                   "app reads ack and sync ack from telemetry"),
        # Band 2: Sync barrier
        "app_deadline": app.line("const expired = !fresh || now - state.armConfirm.sinceAt >= "
                                 "state.limits.arm_confirm_ms;", "no confirmation within arm_confirm_ms",
                                 unique=True),
        "app_expire": app.block("function expireUnconfirmedArm(now = performance.now()) {",
                                "deadline and stale-telemetry checks that pause for causal sync"),
        "app_pause": app.block("function pauseForCausalSync(pendingMode, cmdSeq, notice, now = performance.now()) {",
                               "disarm locally without enable:false, lock Arm, send Sync seq s"),
        "app_retry": app.block("function maybeRetrySync(now = performance.now()) {",
                               "retry the Sync every SYNC_RETRY_MS while paused"),
        "bridge_sync_alloc": sv.span("elif isinstance(item, _QueuedSync):", "frame = Sync(u_seq).encode()",
                                     "Sync gets its u from its own counter at wire-pop time"),
        "teensy_stamps_sync": mc.span("} else if (lk::decodeSync(gRx.data(), gRx.size(), s)) {", "gRxSyncValid = true;",
                                      "Sync stamped on read; side-effect-free"),
        "sync_side_effect_free": mc.line("// Side-effect-free causal barrier: never touches gSupervisor, gCmd, or "
                                         "actuator state\u2026", "no supervisor, command or actuator effect",
                                         unique=True),
        "app_resolves": app.span("// 2. Causal barrier resolution while paused after timeout or stale prelude abort\u2026",
                                 "const causallyProven = cmdProven || syncProven;",
                                 "barrier resolved once ack >= c or sync ack >= s"),
        # Band 3: link reset
        "reset_acks": sv.span("def _reset_acks(self, *, link_reset: bool = False) -> None:", "self._writer = False",
                              "link reset"),
        "tx_buf_scrub": sv.span("if self.tx_buf and self._tx_buf_kind is not None and (", "self._clear_tx_buf()",
                                "popped Sync / energizing / clear frame: dropped if unstarted, else annulled",
                                after=reset),
        "annul_trailer": sv.line("self.tx_buf[:] = bytes((ESC, 0x00, END))", "rest of a started frame replaced "
                                 "by ESC 0x00 END", unique=True),
        "tx_queue_scrub": sv.span("if self.tx:", "self.tx = scrubbed",
                                  "queued Syncs and energizing/clear intents dropped; plain stops kept, "
                                  "client seq scrubbed", after=reset),
        "slip_decoder_cpp": lc.block("bool SlipDecoder::feed(uint8_t b) {",
                                     "ESC + a byte other than ESC_END/ESC_ESC marks the frame bad; END drops it"),
        "slip_decoder_py": lp.span("class SlipDecoder:", "return out", "same rules in the Python decoder"),
    }
    # Every call of the reset, classified from its surrounding source text.
    calls = [i + 1 for i, ln in enumerate(sv.lines) if ln.strip().startswith("self._reset_acks(")]
    labels = {}
    for n in calls:
        ctx = " ".join(ln.strip() for ln in sv.lines[max(0, n - 25):n])
        if sv.lines[n - 1].strip() == "self._reset_acks()":
            prev = sv.lines[n - 2].strip()
            labels[n] = {"self.driver = ws": "new driver", "if taking_over:": "takeover",
                         "self.driver = None": "driver disconnect"}.get(prev)
        elif "def _try_reopen" in ctx:
            labels[n] = "serial link reopened"
        elif "self.decoder = SlipDecoder()" in " ".join(ln.strip() for ln in sv.lines[n:n + 2]):
            labels[n] = "serial link lost"
        else:
            labels[n] = "link close"
        if labels[n] is None:
            raise SystemExit("unclassified reset call at %s:%d" % (SERVER, n))
    reset_sites = [{"file": SERVER, "line": n, "event": labels[n], "text": sv.lines[n - 1].strip()} for n in calls]
    if sorted(s["event"] for s in reset_sites) != sorted(["link close", "serial link lost", "serial link reopened",
                                                          "new driver", "takeover", "driver disconnect"]):
        raise SystemExit("unexpected reset call sites: %s" % reset_sites)
    if A["annul_trailer"]["lines"][0] not in range(*A["tx_buf_scrub"]["lines"]):
        raise SystemExit("ESC 0x00 END trailer is not inside the tx_buf scrub")
    for k in ("tx_buf_scrub", "tx_queue_scrub"):
        if not (A["reset_acks"]["lines"][0] < A[k]["lines"][0] <= A[k]["lines"][1] <= A["reset_acks"]["lines"][1]):
            raise SystemExit("%s is not inside _reset_acks" % k)
    t = [A[k]["lines"][0] for k in ("update", "mode_sync", "holdback", "applied_cmd", "applied_sync")]
    if t != sorted(t) or not (A["tick"]["lines"][0] < t[0]):
        raise SystemExit("tick order differs from the figure")
    if alloc > A["window_check"]["lines"][0]:
        raise SystemExit("window check is not inside the allocator")

    payload = {
        "pin": PIN,
        "repo": "dog1",
        "constants": constants,
        "telemetry_ack_bytes": tel_bytes,
        "anchors": A,
        "reset_sites": reset_sites,
        "blob_sha256": {p: hashlib.sha256(b).hexdigest() for p, b in blobs.items()},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if re.search(r"/(?:Users|home)/", text):
        raise SystemExit("absolute path in the record")
    (OUT / "fig04_sequence.json").write_text(text, encoding="utf-8")
    print("wrote fig04_sequence.json:", len(A), "anchors,", len(constants), "constants")
    for k, v in constants.items():
        print("  %-22s %-10s %s:%d" % (k, v["value"], v["file"].split("/")[-1], v["line"]))
    print("  telemetry ack bytes", {k: v for k, v in tel_bytes.items() if k in ("ack_flags", "cmd_ack", "sync_ack")})
    for k, v in A.items():
        print("  %-26s %s:%d-%d" % (k, v["file"].split("/")[-1], *v["lines"]))
    for s in reset_sites:
        print("  reset %-22s server.py:%d" % (s["event"], s["line"]))


if __name__ == "__main__":
    main()
