"""Record the browser arm statechart and latch facts drawn in Figure 5 from the pinned dog1 app.

Reads the pinned commit of a dog1 checkout with read-only `git show` and
writes figures/data/fig05_latches.json. Nothing in the checkout is modified
and nothing is written into it.

What is recorded:

* constants: the fault-clear hold, the telemetry staleness limit and the Sync
  retry interval (app/src/main.js), the arm prelude length (the ArmSequencer
  constructor default in app/src/protocol.js) and the command period, command
  timeout and arm confirmation deadline (app/src/limits.json);
* tick traces of the pinned ArmSequencer class itself: the protocol.js blob
  is copied into a temporary directory and driven under node through every
  transition the figure draws (Arm from Idle, from Holding, from Active while
  off, the adopt-before-tick-1 switch, Arm from Holding while on, repeated
  Arm, Arm in Fault, Disarm). Each tick records the state before and after
  and the enable and resume bits it returned;
* one anchor per latch rule drawn: where each latch is declared, set, read
  and cleared, the background-disarm predicate and its two call sites, the
  viewer demotion guard, the causal confirmation and barrier resolution, the
  reconnect and demotion resets and the Disarm handler;
* every call site of arm.disarm(), classified by the block that holds it, so
  the figure's edges back to "off" cover them all;
* where connect() hands currentCommand to the link with the command period,
  the source of the 20 Hz send rate the off and on states name.

Every anchor is found by exact source text (a trailing "..." character makes
it a prefix), never by a hardcoded line number, so a drift fails loudly.

Usage:  python figures/src/fig05_latches.py --repo <dog1 checkout> [--tmp <dir>] [--node <node>]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

PIN = "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a"
OUT = Path(__file__).resolve().parents[1] / "data"
APP, PROTO, LIMITS = "app/src/main.js", "app/src/protocol.js", "app/src/limits.json"
FILES = (APP, PROTO, LIMITS)
SCENARIOS = {
    "off": ["step"] * 3,
    "arm_from_idle": ["arm:idle"] + ["step"] * 6,
    "arm_from_holding": ["arm:holding"] + ["step"] * 6,
    "arm_from_active_while_off": ["arm:active"] + ["step"] * 6,
    "adopt_before_tick1": ["arm:idle", "adopt"] + ["step"] * 6,
    "arm_holding_from_on": ["arm:idle"] + ["step"] * 3 + ["arm:holding"] + ["step"] * 6,
    "arm_repeat_while_arming": ["arm:idle", "step", "arm:idle"] + ["step"] * 3,
    "arm_repeat_while_on": ["arm:idle"] + ["step"] * 3 + ["arm:idle"] + ["step"] * 2,
    "arm_in_fault": ["arm:fault"] + ["step"] * 2,
    "disarm_from_on": ["arm:idle"] + ["step"] * 3 + ["disarm"] + ["step"] * 2,
}
DRIVER = r"""
import { ArmSequencer } from "./protocol.mjs";
const scenarios = JSON.parse(process.argv[2]);
const out = { low_cycles: new ArmSequencer().low, traces: {} };
for (const [name, ops] of Object.entries(scenarios)) {
  const a = new ArmSequencer();
  const rows = [];
  let tick = 0;
  for (const op of ops) {
    const before = a.state;
    if (op === "step") {
      tick += 1;
      const r = a.step();
      rows.push({ op, tick, before, after: a.state, enable: r.enable, resume: r.resume });
      continue;
    }
    if (op.startsWith("arm:")) a.arm(op.slice(4));
    else if (op === "adopt") a.adoptHolding();
    else if (op === "disarm") a.disarm();
    else throw new Error("unknown op " + op);
    rows.push({ op, before, after: a.state });
  }
  out.traces[name] = rows;
}
process.stdout.write(JSON.stringify(out));
"""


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

    def back(self, text, before):
        """1-based line of the nearest line before `before` whose stripped text is `text`."""
        for i in range(before - 2, -1, -1):
            if self._is(i, text):
                return i + 1
        raise SystemExit("%s: %r not found before line %d" % (self.path, text, before))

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

    def block(self, start, what="", occ=0, after=0, closer="}"):
        """From `start` to the first later line equal to `closer` (a top-level function
        body by default; pass '  }' for a class method)."""
        a = self.find(start, occ, after)
        for i in range(a, len(self.lines)):
            if self.lines[i] == closer:
                return self.rec(a, i + 1, what)
        raise SystemExit("%s: no closing %r after line %d" % (self.path, closer, a))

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


def inside(rec, n):
    return rec["lines"][0] <= n <= rec["lines"][1]


def run_traces(proto_blob: bytes, node: str, tmp: str | None):
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        (Path(d) / "protocol.mjs").write_bytes(proto_blob)
        (Path(d) / "driver.mjs").write_text(DRIVER, encoding="utf-8")
        res = subprocess.run([node, "driver.mjs", json.dumps(SCENARIOS)], cwd=d, check=True,
                             capture_output=True, text=True)
        version = subprocess.run([node, "--version"], check=True, capture_output=True, text=True).stdout.strip()
    return json.loads(res.stdout), version


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="dog1 checkout holding the pinned commit")
    ap.add_argument("--tmp", default=None, help="parent directory for the temporary node run")
    ap.add_argument("--node", default=shutil.which("node"), help="node executable")
    args = ap.parse_args()
    if not args.node:
        raise SystemExit("node not found; pass --node")
    repo = Path(args.repo)
    blobs = {p: show(repo, p) for p in FILES}
    src = {p: Source(p, b) for p, b in blobs.items()}
    app, proto, lim = (src[p] for p in FILES)

    # ------------------------------------------------------------ constants
    K = {
        "CLEAR_FAULT_CYCLES": constant(app, r"const CLEAR_FAULT_CYCLES\s*=\s*([0-9]+);",
                                       "commands that carry a fault clear"),
        "TELEMETRY_STALE_MS": constant(app, r"const TELEMETRY_STALE_MS\s*=\s*([0-9]+);",
                                       "telemetry counts as stale after"),
        "SYNC_RETRY_MS": constant(app, r"const SYNC_RETRY_MS\s*=\s*([0-9]+);", "Sync retry interval while paused"),
        "lowCycles": constant(proto, r"\s*constructor\(lowCycles = ([0-9]+)\) \{", "low ticks before enable"),
        "command_period_ms": constant(lim, r'\s*"command_period_ms":\s*([0-9]+),', "browser command period"),
        "command_timeout_ms": constant(lim, r'\s*"command_timeout_ms":\s*([0-9]+),', "firmware command timeout"),
        "arm_confirm_ms": constant(lim, r'\s*"arm_confirm_ms":\s*([0-9]+),', "Arm/Resume confirmation deadline"),
    }

    # ------------------------------------------------------------ ArmSequencer anchors
    P = {
        "class": proto.line("export class ArmSequencer {", "arm sequencer class", unique=True),
        "constructor": proto.line("constructor(lowCycles = 2) {", "two low ticks by default", unique=True),
        "doc_comment": proto.span("// Arming from Idle sends `lowCycles` disabled commands, then enabled ones: the rising",
                                  "// closed-loop torque is never dropped to limp Idle (NEON-R5-1).",
                                  "prelude and resume edge, as documented"),
        "arm": proto.block("arm(mode) {", "Arm: no-op in Fault or mid-sequence; Holding, or Active while off, "
                           "resumes; off arms", closer="  }"),
        "disarm": proto.block("disarm() {", "Disarm: back to off", closer="  }"),
        "adopt": proto.block("adoptHolding() {", "unstarted arming prelude switches to resuming", closer="  }"),
        "step": proto.block("step() {", "per-tick enable and resume bits", closer="  }"),
    }

    # ------------------------------------------------------------ main.js anchors
    connect = app.find("function connect() {")
    demote = app.find("if (!isDriver) {")
    vis = app.span("const viewerIdleSafe =",
                   "prevMode !== \"idle\" || !state.demotedUnconfirmed || ack !== null || syncAck !== null;",
                   "viewer demotion guard: lagging Idle clears risk only if previous mode was not Idle or the "
                   "frame carries an ack or sync ack")
    left = app.span("const leftArmed = Boolean(", ");", "robot left Active/Holding for Idle/Fault (not a pre-arm "
                    "frame, no disarm pending)")
    idle_guard = app.find("? (state.unconfirmedPowerSeq === null || (ack !== null && ack >= state.unconfirmedPowerSeq))")
    idle_if = app.back("if (", idle_guard)
    A = {
        # declarations
        "decl_allow_disarm_send": app.line("allowDisarmSend: false,\u2026", "background stops allowed only after a "
                                           "causal Idle/Fault or a Disarm", unique=True),
        "decl_local_disarm_pending": app.line("localDisarmPending: false,\u2026", "local disarm pending", unique=True),
        "decl_local_disarm_seq": app.line("localDisarmSeq: null,\u2026", "client seq the disarm must see acked",
                                          unique=True),
        "decl_arm_confirm": app.line("armConfirm: null,\u2026", "pending Arm/Resume confirmation", unique=True),
        "decl_awaiting_sync": app.line("awaitingSync: null,\u2026", "paused for causal sync", unique=True),
        "decl_power_risk": app.line("unconfirmedPowerRisk: false,\u2026", "power risk unconfirmed", unique=True),
        "decl_power_seq": app.line("unconfirmedPowerSeq: null,\u2026", "client seq of the last enable frame",
                                   unique=True),
        "decl_demoted_unconfirmed": app.line("demotedUnconfirmed: false,\u2026", "demoted while the risk was set",
                                             unique=True),
        "decl_prior_link_power_risk": app.line("priorLinkPowerRisk: null,\u2026", "risk carried across connect()",
                                               unique=True),
        # background disarm predicate and its call sites
        "background_disarm_blocked": app.block("function backgroundDisarmBlocked() {",
                                               "arm off, no fault clear, no disarm pending, and no causal "
                                               "Idle/Fault yet or robot Active/Holding"),
        "blocked_return_1": app.line("if (backgroundDisarmBlocked()) return null;", "no command at all while blocked",
                                     occ=0),
        "blocked_return_2": app.line("if (backgroundDisarmBlocked()) return null;", "re-checked after the "
                                     "confirmation deadline", occ=1),
        "viewer_plain_stop": app.line("if (!driver && (arm.state !== \"off\" || state.clearFault > 0)) return null;",
                                      "a viewer sends only plain stops", unique=True),
        "command_seq": app.line("const seq = driver ? ++state.cmdSeq : undefined;", "driver commands carry client "
                                "seq c; viewer stops carry none", unique=True),
        "disarm_seq": app.span("if (!enable && state.localDisarmPending && state.localDisarmSeq === null && "
                               "seq !== undefined) {", "state.localDisarmSeq = seq;",
                               "first disable after Disarm fixes the disarm seq"),
        "confirm_from_idle": app.span("if (enable && !wasEnable && !state.armConfirm && arm.state === \"on\" && "
                                      "state.telemetry?.mode === \"idle\") {", "state.armStartSeq = seq ?? null;",
                                      "enable rises in on: confirmation pending for the Arm"),
        "confirm_resume": app.span("} else if (resume && !wasResume && !state.armConfirm) {",
                                   "state.armStartSeq = seq ?? null;", "resume rises: confirmation pending"),
        "arm_start_tick1": app.span("} else if (enable && state.armStartSeq === null && seq !== undefined) {",
                                    "state.armStartSeq = seq;", "resuming ticks 1-2 latch the arm start seq"),
        "clear_fault_countdown": app.line("if (state.clearFault > 0) state.clearFault -= 1;",
                                          "fault clear counted down per command", unique=True),
        "enable_sets_risk": app.span("if (state.link?.connected && driver && cmd.enable) {",
                                     ("state.unconfirmedPowerRisk = true;",
                                      "state.unconfirmedPowerSeq = seq ?? state.unconfirmedPowerSeq;"),
                                     "every enable frame a driver sends sets the risk and records its seq"),
        "clear_fault_click": app.line("if (canClearFault()) state.clearFault = CLEAR_FAULT_CYCLES;",
                                      "Clear fault holds the clear for five commands", unique=True),
        # pause, deadline, retry
        "pause_comment": app.line("// Pause locally without emitting enable:false and lock #arm behind a "
                                  "side-effect-free causal sync", "pause comment", unique=True),
        "pause": app.block("function pauseForCausalSync(pendingMode, cmdSeq, notice, now = performance.now()) {",
                           "local disarm, Arm locked, background stops disallowed, Sync s sent"),
        "expire": app.block("function expireUnconfirmedArm(now = performance.now()) {",
                            "stale prelude or missed deadline pauses; retries while paused"),
        "stale_prelude": app.span("if (!fresh && (idlePrelude || (arm.state === \"resuming\" && !state.armConfirm))) {",
                                  "pauseForCausalSync(pendingMode, cmdSeq, \"Arm not confirmed: telemetry lost\", "
                                  "now);", "telemetry stale during the prelude: pause"),
        "deadline": app.line("const expired = !fresh || now - state.armConfirm.sinceAt >= "
                             "state.limits.arm_confirm_ms;", "not confirmed within arm_confirm_ms", unique=True),
        "retry": app.block("function maybeRetrySync(now = performance.now()) {", "Sync retried with a new seq"),
        "retry_gate": app.line("if (now - state.awaitingSync.sentAt < SYNC_RETRY_MS) return;",
                               "every SYNC_RETRY_MS", unique=True),
        "retry_new_seq": app.line("const probeSeq = ++state.syncSeq;", "each retry takes a new Sync seq",
                                  unique=True),
        "telemetry_fresh": app.block("function telemetryFresh(now = performance.now()) {",
                                     "fresh: telemetry younger than TELEMETRY_STALE_MS"),
        "can_arm": app.block("function canArm() {", "Arm needs driver, fresh telemetry, no disarm pending, no "
                             "barrier; off, or on in Holding with nothing pending"),
        "arm_if_neutral": app.block("function armIfNeutral() {", "Arm button / Enter"),
        "arm_call": app.line("arm.arm(state.telemetry.mode);", "the sequencer is told the robot's mode",
                             unique=True),
        # reconnect, demotion, link loss
        "connect_reset": app.span("function connect() {", "state.unconfirmedPowerRisk = Boolean(carryPowerRisk);",
                                  "reconnect resets every latch except the carried power risk"),
        "connect_carry": app.span("const carryPowerRisk = prevPoweredLabel", ": null;",
                                  "risk carried from Active/Holding telemetry or an unconfirmed risk",
                                  after=connect),
        "connect_clears_disarm_pending": app.line("state.localDisarmPending = false;",
                                                  "reconnect clears local disarm pending", after=connect),
        "connect_clears_barrier": app.line("state.awaitingSync = null;", "reconnect clears the barrier",
                                           after=connect),
        "connect_keeps_risk": app.line("state.unconfirmedPowerRisk = Boolean(carryPowerRisk);",
                                       "risk kept across reconnect", unique=True),
        "connect_forgets_enable_seq": app.line("state.unconfirmedPowerSeq = null;",
                                               "reconnect forgets the last enable seq", after=connect),
        "connect_forgets_telemetry": app.line("state.telemetry = null;", "reconnect forgets the last telemetry "
                                              "(so a viewer's previous mode is undefined)", after=connect),
        "demotion": app.span("if (!isDriver) {", "state.clearFault = 0;",
                             "demoted to viewer: disarm, clear barrier and disarm pending, keep the risk"),
        "demotion_marks": app.span("if (state.unconfirmedPowerRisk && state.telemetry !== null) {",
                                   "state.demotedUnconfirmed = true;", "demoted while the risk was set",
                                   after=demote),
        "demotion_clears_barrier": app.line("state.awaitingSync = null;", "demotion clears the barrier",
                                            after=demote),
        "demotion_clears_disarm_pending": app.line("state.localDisarmPending = false;",
                                                   "demotion clears local disarm pending", after=demote),
        "link_loss": app.span("if (!e.detail.control) {", "state.clearFault = 0;",
                              "control link lost: disarm, clear barrier and disarm pending"),
        # telemetry handler
        "clear_power_risk": app.span("const clearPowerRisk = () => {", "};", "clearing the risk"),
        "viewer_idle_safe": vis,
        "armed_telemetry_sets_risk": app.span("if (mode === \"active\" || mode === \"holding\") {",
                                              "state.unconfirmedPowerRisk = true;",
                                              "Active/Holding telemetry sets the risk",
                                              after=vis["lines"][1]),
        "disarm_confirmed": app.span("const disarmConfirmed =", "if (mode === \"fault\" || state.link?.driver || "
                                     "viewerIdleSafe) clearPowerRisk();",
                                     "Fault, or Idle with ack >= disarm seq, clears local disarm pending"),
        "left_armed": left,
        "fault_clears": app.span("if (mode === \"fault\") {", "clearPowerRisk();",
                                 "Fault clears every latch and the risk", after=left["lines"][1]),
        "confirm_resolution": app.span("// 1. Causal ack-gated resolution of in-flight Arm / Resume "
                                       "confirmation\u2026", ("if (ack !== null && ack >= cmdSeq) {",
                                                              "arm.disarm();",
                                                              "if (mode === \"idle\") clearPowerRisk();"),
                                       "confirmed when ack >= c and the mode matches; still Idle/Holding: disarm"),
        "barrier_resolution": app.span("// 2. Causal barrier resolution while paused after timeout or stale "
                                       "prelude abort\u2026",
                                       "state.armNotice = \"Arm not confirmed: waiting for robot state\";",
                                       "barrier resolved by ack >= c or sync ack >= s"),
        "barrier_proof": app.span("const syncProven = syncAck !== null && syncAck >= syncSeq;",
                                  "const causallyProven = cmdProven || syncProven;", "the two proofs"),
        "barrier_unproven_path": app.line("if (confirmedArmed && ((pendingMode === \"idle\" && cmdSeq === null) || "
                                          "causallyProven)) {", "Arm from Idle with no command seq: Active/Holding "
                                          "resolves the barrier without proof", unique=True),
        "allow_disarm_send": app.span("// 3. Only enable automatic disarmed keepalives once telemetry causally "
                                      "confirms Idle/Fault", "state.allowDisarmSend = true;",
                                      "causal Idle/Fault with nothing pending allows background stops"),
        "adopt_holding": app.span("if (arm.state === \"arming\" && arm.count === arm.low) {", "arm.adoptHolding();",
                                  "Active/Holding seen before tick 1: arming switches to resuming"),
        "late_arm": app.span("(arm.state === \"arming\" && arm.count < arm.low) ||",
                             ("arm.disarm();", "state.armUnconfirmed = true;"),
                             "Active/Holding seen after tick 1 (link stall): disarm and pause commands"),
        "left_armed_clears": app.span("if (leftArmed) {", "clearPowerRisk();", "leaving armed disarms and may clear "
                                      "the risk"),
        "idle_clears_risk": app.rec(idle_if, app.find("clearPowerRisk();", 0, idle_guard),
                                    "causal Idle clears the risk: driver needs ack >= last enable seq (or none "
                                    "recorded); viewer needs the demotion guard"),
        "idle_clear_driver_rule": app.rec(idle_guard, idle_guard, "driver rule: no enable seq recorded, or ack >= it"),
        # Disarm
        "disarm_now": app.block("function disarmNow() {", "operator Disarm"),
        "needs_causal_disarm": app.span("const needsCausalDisarm = Boolean(", ");",
                                        "latch only if armed or unknown, pending, sequencing, barrier or risk"),
        "disarm_allows_send": app.line("state.allowDisarmSend = Boolean(state.link?.connected);",
                                       "Disarm allows stops", unique=True),
        "disarm_latches": app.span("if (needsCausalDisarm && state.link?.connected) {",
                                   "state.localDisarmSeq = wasPending ? prevDisarmSeq : null;",
                                   "local disarm pending latched"),
        # power-risk notices
        "risk_notice_link_lost": app.line(": \"link lost: Arm was not confirmed (robot may be powered)\";",
                                          "notice while the risk is set and the link is down", unique=True),
        "risk_notice_reconnect": app.line(": \"reconnecting: prior Arm unconfirmed (robot may be powered)\";",
                                          "notice while reconnecting with the risk carried", unique=True),
    }

    # ------------------------------------------------------------ consistency checks
    if app.count("if (backgroundDisarmBlocked()) return null;") != 2:
        raise SystemExit("backgroundDisarmBlocked() is not checked exactly twice")
    cc = app.find("function currentCommand(driver = Boolean(state.link?.driver)) {")
    A["current_command"] = app.block("function currentCommand(driver = Boolean(state.link?.driver)) {",
                                     "composes each 20 Hz command")
    A["link_command_period"] = app.line("const link = new RobotLink($(\"robot-url\").value.trim(), currentCommand, "
                                        "state.limits.command_period_ms, state.token);",
                                        "the link asks currentCommand for a frame every command_period_ms",
                                        unique=True)
    if not connect < A["link_command_period"]["lines"][0] < demote:
        raise SystemExit("the command link is not created by connect()")
    for k in ("blocked_return_1", "blocked_return_2", "viewer_plain_stop", "command_seq", "disarm_seq",
              "enable_sets_risk", "clear_fault_countdown", "arm_start_tick1"):
        if not inside(A["current_command"], A[k]["lines"][0]):
            raise SystemExit("%s is not inside currentCommand" % k)
    if cc > A["blocked_return_1"]["lines"][0]:
        raise SystemExit("currentCommand order")
    if A["connect_forgets_enable_seq"]["lines"][0] != A["connect_keeps_risk"]["lines"][0] + 1:
        raise SystemExit("reconnect: the enable seq is not forgotten right after the risk is carried")
    for k in ("connect_carry", "connect_clears_disarm_pending", "connect_clears_barrier", "connect_keeps_risk"):
        if not inside(A["connect_reset"], A[k]["lines"][0]):
            raise SystemExit("%s is not inside the reconnect reset" % k)
    if not A["connect_reset"]["lines"][1] < A["connect_forgets_telemetry"]["lines"][0] < demote:
        raise SystemExit("reconnect does not forget the telemetry before the handlers")
    for k in ("demotion_marks", "demotion_clears_barrier", "demotion_clears_disarm_pending"):
        if not inside(A["demotion"], A[k]["lines"][0]):
            raise SystemExit("%s is not inside the demotion block" % k)
    if not (A["viewer_idle_safe"]["lines"][1] < A["idle_clears_risk"]["lines"][0] <= idle_guard
            < A["idle_clears_risk"]["lines"][1]):
        raise SystemExit("Idle clear rule does not follow the viewer guard")
    if "viewerIdleSafe)" not in app.lines[idle_guard]:
        raise SystemExit("the viewer branch of the Idle clear is not the demotion guard")
    for k in ("needs_causal_disarm", "disarm_allows_send", "disarm_latches"):
        if not inside(A["disarm_now"], A[k]["lines"][0]):
            raise SystemExit("%s is not inside disarmNow" % k)

    # Every arm.disarm() call, classified by the block that holds it.
    classes = [("pause for causal sync", "pause"), ("reconnect", "connect_reset"), ("demotion to viewer", "demotion"),
               ("Fault", "fault_clears"), ("robot still Idle or Holding at ack", "confirm_resolution"),
               ("late arm after a link stall", "late_arm"), ("robot left armed", "left_armed_clears"),
               ("control link lost", "link_loss"), ("operator Disarm", "disarm_now")]
    sites = []
    for i, ln in enumerate(app.lines):
        if ln.strip().startswith("arm.disarm();"):
            n = i + 1
            hit = [c for c, k in classes if inside(A[k], n)]
            if len(hit) != 1:
                raise SystemExit("arm.disarm() at %s:%d classified as %s" % (APP, n, hit))
            sites.append({"file": APP, "line": n, "event": hit[0], "text": ln.strip()})
    if sorted(s["event"] for s in sites) != sorted(c for c, _ in classes):
        raise SystemExit("unexpected arm.disarm() call sites: %s" % sites)

    # ------------------------------------------------------------ traces under node
    traces, node_version = run_traces(blobs[PROTO], args.node, args.tmp)
    if traces["low_cycles"] != K["lowCycles"]["value"]:
        raise SystemExit("node low cycles differ from the constructor default")

    payload = {
        "pin": PIN,
        "repo": "dog1",
        "constants": K,
        "arm_sequencer": P,
        "anchors": A,
        "disarm_sites": sites,
        "scenarios": SCENARIOS,
        "traces": traces,
        "node_version": node_version,
        "blob_sha256": {p: hashlib.sha256(b).hexdigest() for p, b in blobs.items()},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if re.search(r"/(?:Users|home)/", text):
        raise SystemExit("absolute path in the record")
    (OUT / "fig05_latches.json").write_text(text, encoding="utf-8")
    print("wrote fig05_latches.json:", len(A), "anchors,", len(P), "sequencer anchors,", len(K), "constants,",
          len(sites), "disarm sites, node", node_version)
    for k, v in K.items():
        print("  %-20s %-6s %s:%d" % (k, v["value"], v["file"].split("/")[-1], v["line"]))
    for k, v in list(P.items()) + list(A.items()):
        print("  %-30s %s:%d-%d" % (k, v["file"].split("/")[-1], *v["lines"]))
    for s in sites:
        print("  disarm %-36s main.js:%d" % (s["event"], s["line"]))
    for name, rows in traces["traces"].items():
        print("  %-26s %s" % (name, " ".join(
            ("%s%d%d" % (r["after"][:2], r["enable"], r["resume"])) if r["op"] == "step" else "[%s>%s]" % (
                r["op"], r["after"]) for r in rows)))


if __name__ == "__main__":
    main()
