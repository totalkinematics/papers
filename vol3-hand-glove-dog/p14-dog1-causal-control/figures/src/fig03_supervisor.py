"""Record the supervisor facts drawn in Figure 3 from the pinned dog1 sources.

Reads the pinned commit of a dog1 checkout with read-only `git show` and
writes figures/data/fig03_supervisor.json. Nothing in the checkout is
modified and nothing is written into it.

What is recorded, each with the file and line range it was read from:

* the Mode and FaultCode enums and the boot values of the mode and of the
  stored enable/resume edge memory (firmware/include/safety.h);
* every transition drawn in the statechart, keyed by its circled number, as
  line ranges of firmware/src/safety.cpp (plus the triggering command
  handling in onCommand and, for arming, the closed-loop handoff in
  firmware/src/main.cpp);
* the eight latches: declaration, the single statement that sets each one,
  the statements that clear it, and the enterFault() body, which is checked
  to clear every latch except turn_lost_ and closed_loop_seen_;
* the order of one control tick in loop() (frames read, supervisor update,
  mode sync, then the applied-sequence promotion only while no arm request
  is pending);
* the timing constants. firmware/include/dog1_params.h is generated when the
  firmware is compiled and is not committed, so its text is regenerated in
  memory from the pinned cad/parameters.py by the pinned firmware/gen_params.py
  render(), as for Figure 9; the cad/parameters.py line of each constant is
  recorded too;
* the browser app's command period (cad/parameters.py), which spaces the
  command frames drawn in the outage inset.

Every anchor is found by exact source text (with an occurrence index where a
line repeats), never by a hardcoded line number, so a drift fails loudly.

Usage:  python figures/src/fig03_supervisor.py --repo <dog1 checkout>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import types
from pathlib import Path

PIN = "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a"
OUT = Path(__file__).resolve().parents[1] / "data"
FILES = ("firmware/src/safety.cpp", "firmware/include/safety.h", "firmware/src/main.cpp",
         "firmware/src/joints.cpp", "firmware/include/joints.h", "firmware/include/kinematics.h",
         "firmware/src/sensing.cpp", "cad/parameters.py", "firmware/gen_params.py")
CONSTANTS = ("CONTROL_RATE_HZ", "COMMAND_TIMEOUT_MS", "DRIVER_FEEDBACK_TIMEOUT_MS", "DRIVER_RESTART_GAP_MS",
             "ARM_POSE_SCALE", "TILT_FAULT_DEG", "TILT_FAULT_MS", "FOLLOW_ERROR_MAX_RAD", "FOLLOW_ERROR_MS",
             "FOLLOW_ERROR_WINDOW_MS", "FOLLOW_STALL_RAD_S", "IMU_STALE_MS")

SAFETY, HEADER, MAIN, JOINTS = (FILES[0], FILES[1], FILES[2], FILES[3])


def show(repo, path):
    return subprocess.run(["git", "-C", str(repo), "show", "%s:%s" % (PIN, path)], check=True,
                          capture_output=True).stdout


def generated_header(params_src: bytes, gen_src: bytes) -> str:
    """The text gen_params.render() would write, from the pinned sources."""
    p_ns = {"__name__": "dog1_cad_parameters_pinned"}
    exec(compile(params_src, "cad/parameters.py", "exec"), p_ns)
    P = types.SimpleNamespace(**{k: v for k, v in p_ns.items() if not k.startswith("__")})
    g_ns = {"__name__": "dog1_gen_params_pinned"}
    exec(compile(gen_src, "firmware/gen_params.py", "exec"), g_ns)
    return g_ns["render"](P)


class Source:
    """Lines of one pinned file, with exact-text anchors."""

    def __init__(self, path, data: bytes):
        self.path = path
        self.lines = data.decode("utf-8").splitlines()

    def _is(self, i, text):
        s = self.lines[i].strip()
        return s.startswith(text[:-1]) if text.endswith("…") else s == text

    def find(self, text, occ=0, after=0):
        """1-based line of the occ-th line at or after line `after` whose stripped text is `text`
        (a trailing … makes it a prefix)."""
        hits = [i + 1 for i in range(max(after - 1, 0), len(self.lines)) if self._is(i, text)]
        if len(hits) <= occ:
            raise SystemExit("%s: %r found %d times after line %d" % (self.path, text, len(hits), after))
        return hits[occ]

    def count(self, text):
        return sum(1 for i in range(len(self.lines)) if self._is(i, text))

    def span(self, start, end=(), occ=0, what=""):
        """Line range from the occ-th `start` line to the last of the `end` texts, each searched
        in turn after the previous one."""
        a = self.find(start, occ)
        b = a
        for t in ((end,) if isinstance(end, str) else end):
            b = self.find(t, 0, b + 1)
        return {"file": self.path, "lines": [a, b], "what": what,
                "first": self.lines[a - 1].strip(), "last": self.lines[b - 1].strip()}

    def line(self, text, occ=0, what="", unique=False):
        if unique and self.count(text) != 1:
            raise SystemExit("%s: %r is not unique (%d)" % (self.path, text, self.count(text)))
        n = self.find(text, occ)
        return {"file": self.path, "lines": [n, n], "what": what, "first": self.lines[n - 1].strip(),
                "last": self.lines[n - 1].strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="dog1 checkout holding the pinned commit")
    repo = Path(ap.parse_args().repo)
    blobs = {p: show(repo, p) for p in FILES}
    src = {p: Source(p, b) for p, b in blobs.items()}
    sc, sh, mc, jc = src[SAFETY], src[HEADER], src[MAIN], src[JOINTS]

    # ------------------------------------------------------------- constants
    header = generated_header(blobs["cad/parameters.py"], blobs["firmware/gen_params.py"]).splitlines()
    if not header[0].startswith("// Generated by firmware/gen_params.py from cad/parameters.py"):
        raise SystemExit("render() did not produce the generated header")
    params = blobs["cad/parameters.py"].decode("utf-8").splitlines()
    constants = {}
    for name in CONSTANTS:
        hits = [(i + 1, m.group(1), m.group(2)) for i, line in enumerate(header)
                for m in [re.match(r"\s*constexpr (float|uint32_t) %s = ([-0-9.e]+)[fu]?;" % name, line)] if m]
        if len(hits) != 1:
            raise SystemExit("%s: %d definitions in the generated header" % (name, len(hits)))
        hline, ctype, value = hits[0]
        pline = [i + 1 for i, line in enumerate(params) if re.match(r"%s\s*=" % name, line)]
        if len(pline) != 1:
            raise SystemExit("%s: %d definitions in cad/parameters.py" % (name, len(pline)))
        constants[name] = {"value": float(value) if ctype == "float" else int(value), "type": ctype,
                           "generated_header_line": hline, "parameters_py_line": pline[0]}
    app_period = [(i + 1, int(m.group(1))) for i, line in enumerate(params)
                  for m in [re.match(r"APP_COMMAND_PERIOD_MS\s*=\s*(\d+)\s", line)] if m]
    if len(app_period) != 1:
        raise SystemExit("APP_COMMAND_PERIOD_MS: %d definitions in cad/parameters.py" % len(app_period))

    def code_const(s: Source, pattern, what):
        hits = [(i + 1, m.group(1)) for i, line in enumerate(s.lines) for m in [re.match(pattern, line)] if m]
        if len(hits) != 1:
            raise SystemExit("%s: %r matched %d times" % (s.path, pattern, len(hits)))
        return {"value": hits[0][1], "file": s.path, "line": hits[0][0], "what": what}

    leg = code_const(src["firmware/include/kinematics.h"], r"constexpr uint8_t kLegCount = (\d+);", "legs")
    jpl = code_const(src["firmware/include/joints.h"], r"constexpr uint8_t kJointsPerLeg = (\d+);", "joints per leg")
    src["firmware/include/joints.h"].line("constexpr uint8_t kNodeCount = kLegCount * kJointsPerLeg;", unique=True)
    code = {
        "kClearDrainMs": code_const(sh, r"\s*static constexpr uint32_t kClearDrainMs = (\d+)u;",
                                    "post-clear CAN drain before heartbeats count (ms)"),
        "kAxisClosedLoop": code_const(sh, r"constexpr uint8_t kAxisClosedLoop = (\d+);",
                                      "heartbeat axis state for closed loop"),
        "kWatchdogExpired": code_const(jc, r"constexpr uint32_t kWatchdogExpired = (0x[0-9A-Fa-f]+)u;",
                                       "drive watchdog error bit expected after a silence"),
        "kClosedLoopAfterUs": code_const(mc, r"constexpr uint32_t kClosedLoopAfterUs = (\d+)u;",
                                         "earliest closed-loop request after the arming targets (us)"),
        "kNodeCount": {"value": str(int(leg["value"]) * int(jpl["value"])), "file": "firmware/include/joints.h",
                       "what": "drives (kLegCount x kJointsPerLeg)", "parts": [leg, jpl]},
    }
    mc.line("constexpr uint32_t kCtrlPeriodUs = 1000000u / pr::CONTROL_RATE_HZ;", unique=True)
    imu_fresh = src["firmware/src/sensing.cpp"].line(
        "return ready && seen && (now_ms - last_ms) < param::IMU_STALE_MS;", unique=True,
        what="IMU fresh only within IMU_STALE_MS; otherwise the tilt is unknown (NaN)")

    # ------------------------------------------------------------- enums, boot
    m = re.search(r"enum class Mode : uint8_t \{([^}]*)\};", "\n".join(sh.lines))
    modes = {k.strip(): int(v) for k, v in (p.split("=") for p in m.group(1).split(","))}
    m = re.search(r"enum class FaultCode : uint8_t \{([^}]*)\};", "\n".join(sh.lines), re.S)
    faults = {k.strip(): int(v) for k, v in (p.split("=") for p in m.group(1).split(","))}
    if modes != {"Idle": 0, "Active": 1, "Holding": 2, "Fault": 3} or len(faults) != 9:
        raise SystemExit("enums changed: %s / %s" % (modes, faults))
    boot = {
        "mode": sh.line("Mode mode_ = Mode::Idle;", unique=True, what="boots in Idle"),
        "enable_memory": sh.line("bool enable_ = true;", unique=True, what="stored enable starts high"),
        "resume_memory": sh.line("bool resume_ = true;  // starts high and re-latches on command timeout so a "
                                 "lone resume bit never leaves Holding", unique=True, what="stored resume starts high"),
    }

    # ------------------------------------------------------------- transitions
    span = sc.span
    edges = [
        {"n": 1, "from": "Idle", "to": "Active", "kind": "arm",
         "anchors": [span("} else if (mode_ == Mode::Idle && !enable_) {", "}", what="trigger: rising enable in Idle"),
                     span("if (!(enable_ && arm_request_)) break;", ("follow_peak_node_ = 0;", "}"),
                          what="arm in update(): guards, then Active"),
                     sc.line("if (drivers == FaultCode::None && !heardSinceClear()) break;", unique=True,
                             what="wait until every drive is heard after a clear"),
                     span("FaultCode Supervisor::checkDrivers(uint32_t now_ms, uint8_t& node, bool with_errors) "
                          "const {", ("return FaultCode::None;", "}"), what="drives fresh and error free"),
                     src["firmware/src/joints.cpp"].span("bool armPoseAllowed(Leg leg, const LegJoints& q) {", "}",
                                                         what="pose scaled by ARM_POSE_SCALE inside the envelope"),
                     imu_fresh,
                     mc.span("if (from == Mode::Idle) {", "gClosedLoopAtUs = now_us + kClosedLoopAfterUs;",
                             what="entry action: capture and send targets, closed loop afterwards"),
                     mc.span("if (gClosedLoopPending && (gMode == Mode::Active || gMode == Mode::Holding) &&",
                             "setAllAxes(od::kClosedLoop);", what="closed-loop request once the targets left")]},
        {"n": 2, "from": "Idle", "to": "Fault", "kind": "arm refused",
         "anchors": [span("if (drivers != FaultCode::None) {", "enterFault(FaultCode::Tilt, 0);…", occ=0,
                          what="refused arm: drives, pose, unknown tilt, tilt")]},
        {"n": 3, "from": "Active", "to": "Holding", "kind": "outage",
         "anchors": [span("} else if (!fresh || command_timed_out_) {", ("mode_ = Mode::Holding;", "}"),
                          what="outage or latched timeout: re-latch enable and resume, hold")]},
        {"n": 4, "from": "Holding", "to": "Active", "kind": "resume",
         "anchors": [span("if (mode_ == Mode::Holding && !disarm_requested_ && enable && resume && !resume_) {", "}",
                          what="trigger: rising resume while enabled, no disarm pending"),
                     span("} else if (resume_request_) {", ("mode_ = Mode::Active;", "}"), what="resume in update()")]},
        {"n": 5, "from": "armed", "to": "Idle", "kind": "disarm",
         "anchors": [span("if (!enable) {", "}", what="trigger: enable low latches a disarm while armed"),
                     span("} else if (disarm_requested_ || (!enable_ && fresh)) {", "mode_ = Mode::Idle;", occ=0,
                          what="Active: disarm, checked before the timeout branch"),
                     span("} else if (disarm_requested_ || (!enable_ && fresh)) {", "mode_ = Mode::Idle;", occ=1,
                          what="Holding: disarm")]},
        {"n": 6, "from": "armed", "to": "Fault", "kind": "runtime fault",
         "anchors": [span("if (drivers != FaultCode::None) {", "enterFault(FaultCode::Following, follow_node_);",
                          occ=1, what="Active: drives, closed loop, tilt, following"),
                     span("if (drivers != FaultCode::None) {", "enterFault(FaultCode::Following, follow_node_);",
                          occ=2, what="Holding: the same checks"),
                     span("FaultCode Supervisor::checkClosedLoop(uint8_t& node) const {",
                          ("return FaultCode::None;", "}"), what="drive out of closed loop"),
                     span("void Supervisor::onMotion(uint32_t now_ms, float tilt_rad, float follow_err_rad, "
                          "uint8_t follow_node) {", ("follow_node_ = follow_node;", "}", "}"),
                          what="shared not-level timer; following error summed over the window")]},
        {"n": 7, "from": "Fault", "to": "Idle", "kind": "clear",
         "anchors": [span("void Supervisor::requestClearFault(uint32_t now_ms) {", "}",
                          what="clear request latched only if the turn is kept"),
                     span("if (clear_requested_) {", ("beat_after_clear_[i] = false;", "}", "}", "}"),
                          what="clear in update(): every drive answers; awaiting-clear starts")]},
        {"n": 8, "from": "any", "to": "Fault", "kind": "turn lost",
         "anchors": [span("void Supervisor::onTurnLost(uint8_t node) {", "}", what="permanent latch, then Fault"),
                     span("void Supervisor::enterFault(FaultCode code, uint8_t node) {", "}", what="enterFault"),
                     mc.line("if (!gJoint[indexOf(node)].onHeartbeat(err, rx_ms)) gSupervisor.onTurnLost(node);",
                             unique=True, what="called from heartbeat handling in any mode"),
                     mc.line("if (!gJoint[indexOf(node)].onReading(pos, vel, rx_ms)) gSupervisor.onTurnLost(node);",
                             unique=True, what="called from encoder handling in any mode"),
                     jc.line("if (beat_seen_ && now_ms - beat_ms_ >= param::DRIVER_RESTART_GAP_MS) lost_ = true;",
                             unique=True, what="heartbeat gap of DRIVER_RESTART_GAP_MS or more"),
                     jc.line("if (!(axis_error & kWatchdogExpired)) lost_ = true;", unique=True,
                             what="post-silence heartbeat without the watchdog bit")]},
    ]
    relatch = [
        span("if (!was_fresh) {", "resume_ = true;", what="first command after an outage re-latches"),
        span("if (!fresh) {", ("arm_request_ = false;", "break;"), occ=0, what="Idle, no fresh commands"),
        span("} else if (!fresh) {", "resume_request_ = false;", what="Holding, no fresh commands"),
    ]
    timed_out = span("if (mode_ == Mode::Active) {", "}", what="outage seen first by a frame while Active")

    # ------------------------------------------------------------- latches
    latch_defs = [  # plain words, member
        ("arm request", "arm_request_"), ("resume request", "resume_request_"),
        ("disarm request", "disarm_requested_"), ("command timed out", "command_timed_out_"),
        ("clear request", "clear_requested_"), ("turn lost", "turn_lost_"),
        ("awaiting clear", "awaiting_clear_"), ("closed loop seen", "closed_loop_seen_"),
    ]
    latches = []
    for words, member in latch_defs:
        decl = [i + 1 for i, line in enumerate(sh.lines)
                if re.match(r"\s*bool %s(\[kNodeCount\])? = (false|\{\});" % member, line)]
        sets = [i + 1 for i, line in enumerate(sc.lines) if re.search(r"\b%s(\[i\])? = true;" % member, line)]
        clears = [i + 1 for i, line in enumerate(sc.lines) if re.search(r"\b%s(\[i\])? = false;" % member, line)
                  or re.search(r"for \(bool& b : %s\) b = false;" % member, line)]
        if len(decl) != 1 or len(sets) != 1:
            raise SystemExit("%s: %d declarations, %d set statements" % (member, len(decl), len(sets)))
        latches.append({"latch": words, "member": member, "declared": [HEADER, decl[0]],
                        "set_line": [SAFETY, sets[0]], "set_text": sc.lines[sets[0] - 1].strip(),
                        "cleared_lines": [SAFETY, clears]})
    by = {r["member"]: r for r in latches}
    if by["turn_lost_"]["cleared_lines"][1]:
        raise SystemExit("turn_lost_ is cleared somewhere")
    if [sc.lines[n - 1].strip() for n in by["closed_loop_seen_"]["cleared_lines"][1]] != [
            "for (bool& b : closed_loop_seen_) b = false;  // heartbeats from before the closed-loop request do not count"]:
        raise SystemExit("closed_loop_seen_ is cleared other than at arming")
    ef = span("void Supervisor::enterFault(FaultCode code, uint8_t node) {", "}")
    body = sc.lines[ef["lines"][0]:ef["lines"][1] - 1]
    fault_clears = sorted(m.group(1) for line in body for m in [re.match(r"\s*(\w+_) = false;", line)] if m)
    expected = sorted(r["member"] for r in latches if r["member"] not in ("turn_lost_", "closed_loop_seen_"))
    if fault_clears != expected:
        raise SystemExit("enterFault clears %s, expected %s" % (fault_clears, expected))
    drain = sc.span("if (awaiting_clear_ && static_cast<int32_t>(now_ms - clear_ms_) >= "
                    "static_cast<int32_t>(kClearDrainMs))", "awaiting_clear_ = false;",
                    what="awaiting clear ends on a heartbeat kClearDrainMs after the clear")

    # ------------------------------------------------------------- one tick
    tick = {
        "can_frames_read": mc.line("for (uint16_t n = 0; n < kCanReadsPerPass && dog1::canhw::read(f); ++n) "
                                   "handleFrame(f, nowMs);", unique=True),
        "mode_sync_after_frames": mc.line("syncMode(nowMs);", occ=0),
        "link_read": mc.line("readLink(nowMs);", unique=True),
        "u_stamped": mc.line("gRxCmdSeq = c.seq;", unique=True, what="wire seq u stamped as the frame is read"),
        "on_command": mc.line("gSupervisor.onCommand(now_ms, (c.flags & lk::kFlagEnable) != 0, "
                              "(c.flags & lk::kFlagResume) != 0);", unique=True),
        "clear_request": mc.line("if (c.flags & lk::kFlagClearFault) gSupervisor.requestClearFault(now_ms);",
                                 unique=True),
        "sync_stamped": mc.line("gRxSyncSeq = s.seq;", unique=True),
        "tick_gate": mc.line("if (nowUs - lastCtrl >= kCtrlPeriodUs) {", unique=True,
                             what="control tick at CONTROL_RATE_HZ"),
        "update": mc.line("(void)gSupervisor.update(nowMs);", unique=True),
        "mode_sync": mc.line("syncMode(nowMs);", occ=1),
        "applied_ack": mc.span("if (!gSupervisor.armPending()) {", ("gAppliedSyncValid = true;", "}", "}"),
                               what="applied seq promoted only while no arm request is pending"),
        "applied_cmd": mc.line("gAppliedCmdSeq = gRxCmdSeq;", unique=True),
        "applied_sync": mc.line("gAppliedSyncSeq = gRxSyncSeq;", unique=True),
        "control": mc.line("if (gMode == Mode::Active) controlTick(nowMs);", unique=True),
        "arm_pending": sh.line("bool armPending() const { return mode_ == Mode::Idle && enable_ && arm_request_; }",
                               unique=True),
    }
    order = ["can_frames_read", "mode_sync_after_frames", "link_read", "tick_gate", "update", "mode_sync",
             "applied_ack", "control"]
    seq = [tick[k]["lines"][0] for k in order]
    if seq != sorted(seq) or not (tick["applied_ack"]["lines"][0] < tick["applied_cmd"]["lines"][0]
                                  <= tick["applied_ack"]["lines"][1]):
        raise SystemExit("loop order changed: %s" % dict(zip(order, seq)))

    payload = {
        "pin": PIN,
        "repo": "dog1",
        "constants_from": ("text of firmware/include/dog1_params.h as firmware/gen_params.py render() "
                           "generates it from the pinned cad/parameters.py (the header is not committed)"),
        "constants": constants,
        "app_command_period_ms": {"value": app_period[0][1], "file": "cad/parameters.py",
                                  "parameters_py_line": app_period[0][0],
                                  "what": "browser app command period; spaces the frames in the outage inset"},
        "code_constants": code,
        "modes": modes,
        "fault_codes": faults,
        "fault_codes_anchor": sh.span("enum class FaultCode : uint8_t { None = 0, DriverSilent = 1, DriverError = 2, "
                                      "Pose = 3, Tilt = 4, Following = 5,", "TurnLost = 6, DriverIdle = 7, ImuStale = 8 };"),
        "boot": boot,
        "edges": edges,
        "relatch_on_outage": relatch,
        "command_timed_out_set": timed_out,
        "latches": latches,
        "enter_fault": {"anchor": ef, "clears": fault_clears,
                        "keeps": ["turn_lost_", "closed_loop_seen_"]},
        "awaiting_clear_drain": drain,
        "tick": tick,
        "tick_order": order,
        "blob_sha256": {p: hashlib.sha256(b).hexdigest() for p, b in blobs.items()},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if re.search(r"/(?:Users|home)/", text):
        raise SystemExit("absolute path in the record")
    (OUT / "fig03_supervisor.json").write_text(text, encoding="utf-8")
    print("wrote fig03_supervisor.json:", len(edges), "edges,", len(latches), "latches,",
          len(constants), "constants")
    for e in edges:
        print("  %d %-7s -> %-7s %s" % (e["n"], e["from"], e["to"],
                                         ", ".join("%s:%d-%d" % (a["file"].split("/")[-1], *a["lines"])
                                                   for a in e["anchors"])))
    for r in latches:
        print("  %-18s set %s:%d  cleared %s" % (r["latch"], r["set_line"][0].split("/")[-1], r["set_line"][1],
                                                 r["cleared_lines"][1]))
    for k, v in constants.items():
        print("  %-26s %s (header l.%d, parameters.py l.%d)" % (k, v["value"], v["generated_header_line"],
                                                              v["parameters_py_line"]))


if __name__ == "__main__":
    main()
