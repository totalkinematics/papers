"""Record the control-stack facts drawn in Figure 1(b) from the pinned dog1 sources.

Reads the pinned commit of a dog1 checkout with read-only `git show` and
writes figures/data/fig01_stack.json. Nothing in the checkout is modified
and nothing is written into it.

What is recorded, each with the file, the line and the exact source text:

* rates, links and watchdogs (cad/parameters.py): control rate, CAN bit
  rate, CAN setpoint rate, command watchdog, drive watchdog, drive heartbeat
  period, UART baud, telemetry rate, WebSocket port, app command period, IMU
  rate and time-of-flight period. The app's generated limits
  (app/src/limits.json) must agree with them;
* the browser app (app/src/main.js): its header comment (keyboard and
  gamepad driving), the Escape stop that works from any focus and the
  gamepad disarm button;
* the Pi 4 bridge (firmware/pi/dog1_pi/server.py): one driver with passive
  viewers, and that it never makes commands of its own;
* the link framing (firmware/pi/dog1_pi/link.py): SLIP around a packet that
  ends in CRC-16;
* the Teensy supervisor's modes (firmware/include/safety.h) and the drive
  count (firmware/include/kinematics.h and joints.h);
* the simulation lane: the simulator server reuses the bridge and puts the
  simulated robot on the far end of a socket pair that carries the link
  bytes (sim/sim_server.py); the firmware's own C++ sources are compiled into
  a host library and called in process (sim/firmware_lib.py), with its C entry
  points counted in firmware/host/dog1_host.cpp; the MuJoCo model is
  generated from the CAD parameters (sim/model.py); the simulated drives are
  always healthy;
* the simulated robot itself (sim/sim_server.py): it is the simulated Teensy
  and robot; it decodes the link bytes with the Pi's own Python link codec,
  mirrors the Teensy's applied sequence echo in Python (held back while an
  arm is pending, as the firmware supervisor in the host library reports) and
  packs its telemetry in Python. The host library's sources do not include
  the Teensy's main.cpp;
* the in-process calls between the firmware code and the MuJoCo model: the
  simulator server imports MuJoCo and the host library into one Python
  process, updates the firmware supervisor through the host library on every
  tick and feeds the model's joint state to the firmware's following-error
  check (sim/sim_server.py); its controller turns the firmware gait, IK and
  target stepping into the model's actuator inputs and steps the model
  (sim/dog1_sim.py);
* the README licence statement.

Every anchor is found by exact source text (a trailing "..." character makes
it a prefix), never by a hardcoded line number, so a drift fails loudly.

Usage:  python figures/src/fig01_stack.py --repo <dog1 checkout>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PIN = "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a"
OUT = Path(__file__).resolve().parents[1] / "data"
PARAMS, LIMITS, APP = "cad/parameters.py", "app/src/limits.json", "app/src/main.js"
SERVER, LINK_PY = "firmware/pi/dog1_pi/server.py", "firmware/pi/dog1_pi/link.py"
SAFETY_H, KIN_H, JOINTS_H = "firmware/include/safety.h", "firmware/include/kinematics.h", "firmware/include/joints.h"
SIM_SERVER, FW_LIB, MODEL = "sim/sim_server.py", "sim/firmware_lib.py", "sim/model.py"
DOG1_SIM = "sim/dog1_sim.py"
HOST_CPP, README = "firmware/host/dog1_host.cpp", "README.md"
FILES = (PARAMS, LIMITS, APP, SERVER, LINK_PY, SAFETY_H, KIN_H, JOINTS_H, SIM_SERVER, FW_LIB, MODEL, HOST_CPP,
         README, DOG1_SIM)
ELLIPSIS = "\u2026"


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
        return s.startswith(text[:-1]) if text.endswith(ELLIPSIS) else s == text

    def find(self, text, occ=0, after=0):
        """1-based line of the occ-th line at or after line `after` whose stripped text is `text`."""
        hits = [i + 1 for i in range(max(after - 1, 0), len(self.lines)) if self._is(i, text)]
        if len(hits) <= occ:
            raise SystemExit("%s: %r found %d times after line %d" % (self.path, text, len(hits), after))
        return hits[occ]

    def count(self, text):
        return sum(1 for i in range(len(self.lines)) if self._is(i, text))

    def rec(self, a, b, what):
        r = {"file": self.path, "lines": [a, b], "what": what}
        r["text"] = [self.lines[i].strip() for i in range(a - 1, b)]
        return r

    def line(self, text, what, unique=True):
        if unique and self.count(text) != 1:
            raise SystemExit("%s: %r is not unique (%d)" % (self.path, text, self.count(text)))
        n = self.find(text)
        return self.rec(n, n, what)

    def span(self, start, end, what):
        """From the unique `start` line to the first later `end` line."""
        if self.count(start) != 1:
            raise SystemExit("%s: %r is not unique" % (self.path, start))
        a = self.find(start)
        return self.rec(a, self.find(end, 0, a + 1), what)

    def having(self, needle, what):
        """The one line that contains `needle` anywhere. Only the needle is quoted;
        the whole line is pinned by its sha256."""
        hits = [i + 1 for i, ln in enumerate(self.lines) if needle in ln]
        if len(hits) != 1:
            raise SystemExit("%s: %r occurs on %d lines" % (self.path, needle, len(hits)))
        n = hits[0]
        return {"file": self.path, "lines": [n, n], "what": what, "contains": needle,
                "line_sha256": hashlib.sha256(self.lines[n - 1].strip().encode("utf-8")).hexdigest()}


def constant(src: Source, name: str, what: str, cast=int):
    pattern = r"%s\s*=\s*([0-9.]+)\b" % name
    hits = [(i + 1, m.group(1)) for i, ln in enumerate(src.lines) for m in [re.match(pattern, ln)] if m]
    if len(hits) != 1:
        raise SystemExit("%s: %r matched %d lines" % (src.path, pattern, len(hits)))
    n, v = hits[0]
    return {"value": cast(v), "file": src.path, "line": n, "what": what, "text": src.lines[n - 1].strip()}


def cxx_constant(src: Source, name: str, what: str):
    """`constexpr uint8_t <name> = <int>;` on exactly one line."""
    pattern = r"\s*constexpr\s+uint8_t\s+%s\s*=\s*([0-9]+)\s*;" % name
    hits = [(i + 1, m.group(1)) for i, ln in enumerate(src.lines) for m in [re.match(pattern, ln)] if m]
    if len(hits) != 1:
        raise SystemExit("%s: %s defined on %d lines" % (src.path, name, len(hits)))
    n, v = hits[0]
    return {"value": int(v), "file": src.path, "line": n, "what": what, "text": src.lines[n - 1].strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="dog1 checkout holding the pinned commit")
    repo = Path(ap.parse_args().repo)
    blobs = {p: show(repo, p) for p in FILES}
    src = {p: Source(p, b) for p, b in blobs.items()}
    par, lim, app, sv, lp = src[PARAMS], src[LIMITS], src[APP], src[SERVER], src[LINK_PY]
    sh, kin, jn, ss, fl, mo, hc, rd = (src[p] for p in (SAFETY_H, KIN_H, JOINTS_H, SIM_SERVER, FW_LIB, MODEL,
                                                         HOST_CPP, README))
    ds = src[DOG1_SIM]

    # ------------------------------------------------------------ parameters
    what = {
        "CONTROL_RATE_HZ": "firmware control loop rate", "CAN_BAUD": "CAN bit rate",
        "CAN_COMMAND_RATE_HZ": "position setpoint rate per drive", "COMMAND_TIMEOUT_MS": "Teensy command watchdog",
        "DRIVER_HEARTBEAT_MS": "drive heartbeat period", "LINK_BAUD": "Pi 4 UART3 to Teensy Serial1 baud",
        "TELEMETRY_RATE_HZ": "Teensy telemetry rate", "STREAM_PORT": "Pi 4 and simulator WebSocket port",
        "APP_COMMAND_PERIOD_MS": "browser command period", "IMU_RATE_HZ": "IMU rate",
        "TOF_PERIOD_MS": "time-of-flight period",
    }
    constants = {name: constant(par, name, w) for name, w in what.items()}
    constants["DRIVER_WATCHDOG_S"] = constant(par, "DRIVER_WATCHDOG_S", "per-drive watchdog", float)
    K = {k: v["value"] for k, v in constants.items()}
    for name, phrase in (("CONTROL_RATE_HZ", "# firmware control loop"),
                         ("COMMAND_TIMEOUT_MS", "# no command for this long: stop and hold stance"),
                         ("DRIVER_WATCHDOG_S", "# each driver goes idle this long after the last frame addressed"),
                         ("STREAM_PORT", "# Pi 4 and simulator WebSocket port"),
                         ("LINK_BAUD", "# Pi 4 UART3 <-> Teensy Serial1")):
        if phrase not in constants[name]["text"]:
            raise SystemExit("%s: comment of %s changed: %r" % (PARAMS, name, constants[name]["text"]))

    limits = json.loads(blobs[LIMITS].decode("utf-8"))
    pairs = (("command_period_ms", "APP_COMMAND_PERIOD_MS"), ("command_timeout_ms", "COMMAND_TIMEOUT_MS"),
             ("telemetry_rate_hz", "TELEMETRY_RATE_HZ"), ("stream_port", "STREAM_PORT"))
    limit_rec = {}
    for key, name in pairs:
        if limits[key] != K[name]:
            raise SystemExit("%s: %s = %r, %s = %r" % (LIMITS, key, limits[key], name, K[name]))
        limit_rec[key] = lim.line('"%s": %d%s' % (key, limits[key], ELLIPSIS), "generated from %s" % name)
        limit_rec[key]["value"] = limits[key]
    if not limits["generated_from"].startswith("cad/parameters.py"):
        raise SystemExit("%s is not generated from cad/parameters.py" % LIMITS)

    # ------------------------------------------------------------ tiers
    A = {}
    A["app_header"] = app.span("// dog1 control app (decisions D32): connection, arming, gait picker, keyboard",
                               "// and gamepad driving, per-joint sliders, live camera and telemetry.",
                               "browser app: keyboard and gamepad driving")
    A["app_escape"] = app.line('if (k === "escape") {  // the keyboard stop works from any focus and with any '
                               'modifier (C30, Audit 2026-12-07)', "Escape disarms from any focus")
    if app.lines[A["app_escape"]["lines"][0]].strip() != "disarmNow();":
        raise SystemExit("%s: the Escape branch does not disarm first" % APP)
    A["app_gamepad_disarm"] = app.line("if (edge(1)) disarmNow();", "a gamepad button disarms")
    A["bridge_driver"] = sv.span("The first /control client is the driver; later ones only receive telemetry until",
                                 "viewers are never auto-promoted on disconnect, so an armed robot enters D22",
                                 "one driver; later clients are passive viewers")
    A["bridge_no_commands"] = sv.having("The bridge never makes commands of its own:",
                                        "the bridge never makes commands of its own")
    A["link_framing"] = lp.span("SLIP framing (END 0xC0, ESC 0xDB, ESC_END 0xDC, ESC_ESC 0xDD) around a packet",
                                "that ends in CRC-16/CCITT-FALSE, little endian." + ELLIPSIS,
                                "SLIP framing around a packet that ends in CRC-16")
    mode = sh.line("enum class Mode : uint8_t { Idle = 0, Active = 1, Holding = 2, Fault = 3 };",
                   "supervisor modes")
    body = re.match(r"enum class Mode : uint8_t \{ (.*) \};", mode["text"][0]).group(1)
    modes = [part.split("=")[0].strip() for part in body.split(",")]
    mode["names"] = modes
    A["teensy_modes"] = mode
    legs = cxx_constant(kin, "kLegCount", "legs")
    per_leg = cxx_constant(jn, "kJointsPerLeg", "joints per leg")
    nodes = jn.line("constexpr uint8_t kNodeCount = kLegCount * kJointsPerLeg;", "one CAN drive per joint")
    nodes["value"] = legs["value"] * per_leg["value"]
    A["drive_count"] = nodes

    # ------------------------------------------------------------ simulation lane
    A["sim_server_doc"] = ss.span("The app connects to ws://HOST:PORT/video and /control exactly as it does to the",
                                  "MuJoCo model (D27) in real time, and renders the front camera (D30).",
                                  "same endpoints as the robot; the Pi's own Bridge; a socket pair in place "
                                  "of the Teensy carries the link bytes")
    A["sim_bridge_import"] = ss.line("from dog1_pi.server import Bridge, start_server  # noqa: E402",
                                     "the simulator imports the bridge itself")
    A["sim_bridge_instance"] = ss.line("self.bridge = Bridge(", "and instantiates it")
    A["sim_socketpair"] = ss.line("a, b = socket.socketpair()", "the link bytes cross a socket pair")
    A["sim_drives_healthy"] = ss.line("if now % 10 == 0:  # simulated drivers: always healthy, in closed loop "
                                      "while armed", "simulated drives are always healthy")
    A["host_library_doc"] = fl.having("the firmware's pure C++ code as a host library (decisions D26).",
                                      "the firmware's own C++ code compiled into a host library")
    A["host_library_same_code"] = fl.line("The simulator calls the same kinematics, joint guard, gait and sensing code",
                                          "the simulator calls the same kinematics, joint guard, gait and "
                                          "sensing code")
    A["host_library_shim"] = fl.having("through firmware/host/dog1_host.cpp.",
                                       "the calls go through the C shim firmware/host/dog1_host.cpp")
    if not (A["host_library_doc"]["lines"][0] == 1 and A["host_library_same_code"]["lines"][0] == 3
            and A["host_library_shim"]["lines"][0] == 4):
        raise SystemExit("%s: the module docstring changed shape" % FW_LIB)
    A["host_library_ctypes"] = fl.line("import ctypes", "loaded in process through ctypes")
    srcs = fl.line('SOURCES = [FW / "src" / f"{n}.cpp" for n in ("kinematics", "joints", "link", "gait", "sensing", '
                   '"safety", "tx_pace")] + [', "firmware sources compiled into the host library")
    srcs["firmware_sources"] = re.findall(r'"(\w+)"', srcs["text"][0].split("for n in", 1)[1])
    if fl.lines[srcs["lines"][0]].strip() != 'FW / "host" / "dog1_host.cpp"':
        raise SystemExit("%s: SOURCES no longer ends with the host shim" % FW_LIB)
    srcs["host_shim"] = HOST_CPP
    A["host_library_sources"] = srcs
    A["model_generated"] = mo.line('"""Generate the dog1 MuJoCo model (MJCF) from cad/parameters.py (decisions D27).',
                                   "the MuJoCo model is generated from the CAD parameters")

    # In-process calls: MuJoCo and the host library live in the simulator server's own Python process.
    A["sim_imports_mujoco"] = ss.line("import mujoco  # noqa: E402", "the simulator server imports MuJoCo")
    A["sim_imports_host_library"] = ss.line("from sim import firmware_lib as fw  # noqa: E402",
                                            "and the host library, into the same process")
    A["sim_imports_controller"] = ss.line("from sim.dog1_sim import Controller  # noqa: E402",
                                          "and the controller that steps the model")
    A["sim_supervisor"] = ss.line("self.sup = fw.Supervisor(int(P.COMMAND_TIMEOUT_MS), "
                                  "int(P.DRIVER_FEEDBACK_TIMEOUT_MS))",
                                  "the firmware supervisor, called through the host library")
    A["sim_supervisor_update"] = ss.line("mode = self.sup.update(now)", "updated on every simulator tick")
    A["sim_follow_errors"] = ss.line("err = fw.follow_errors(targets, self.data.qpos[self.qadr], "
                                     "self.data.qvel[self.dadr])",
                                     "the firmware's following-error check reads the model's joint state")
    A["sim_controller_ik"] = ds.line("r = fw.ik(i, feet[i]) if joints is None else np.asarray(joints[leg], "
                                     "dtype=float)", "firmware IK through the host library")
    A["sim_controller_step_targets"] = ds.line("nxt, reached, rej = fw.step_targets(cur, req, have, self.dt, "
                                               "settling=settling)", "firmware joint-target stepping")
    for key, text, what in (("sim_controller_ctrl", "self.data.ctrl[idx] = v",
                             "the stepped targets become the model's actuator inputs"),
                            ("sim_controller_mj_step", "mujoco.mj_step(self.model, self.data)", "and the model steps")):
        A[key] = ds.line(text, what, unique=False)
        A[key]["occurrences"] = ds.count(text)

    # The simulated robot: the simulated Teensy. Link decoding, the applied sequence echo and telemetry
    # packing are mirrored in Python; the supervisor, gait, IK and joint guard come from the host library.
    A["sim_robot_doc"] = ss.span('"""The simulated Teensy and robot. Physics, firmware logic and rendering all run',
                                 'on this thread (the GL context belongs to it)."""', "the simulated Teensy and robot")
    imp = ss.find("from dog1_pi.link import (  # noqa: E402")
    imp_end = ss.find(")", 0, imp + 1)
    codec = ss.find("Command, GaitMode, SlipDecoder, Sync, Telemetry, to_mrad,")
    if ss.count("Command, GaitMode, SlipDecoder, Sync, Telemetry, to_mrad,") != 1 or not imp < codec < imp_end:
        raise SystemExit("%s: the link codec import changed shape" % SIM_SERVER)
    A["sim_link_codec"] = ss.rec(imp, imp_end, "the Pi's own Python link codec (dog1_pi.link)")
    A["sim_decodes_command"] = ss.line("c = Command.decode(packet)",
                                       "each command is decoded with the Pi's Python codec")
    A["sim_decodes_sync"] = ss.line("s = Sync.decode(packet)", "and each Sync barrier")
    A["sim_holdback"] = ss.line("if not self.sup.arm_pending():",
                                "the applied echo is held back while the firmware supervisor has an arm pending")
    A["sim_applied_echo"] = ss.line("self.applied_cmd_seq = self.rx_cmd_seq",
                                    "the applied command sequence echo, mirrored in Python")
    A["sim_telemetry_send"] = ss.line("self.link.send(t.encode())",
                                      "telemetry packed in Python and sent over the socket pair")

    # C entry points: top-level dog1_* function definitions inside the extern "C" block.
    a = hc.find('extern "C" {')
    b = hc.find('}  // extern "C"', 0, a + 1)
    names, static = [], []
    for i in range(a, b - 1):
        ln = hc.lines[i]
        m = re.match(r"^\S.*?\b(dog1_\w+)\(", ln)
        if m:
            names.append(m.group(1))
            if ln.startswith("static"):
                static.append(m.group(1))
    if static or len(set(names)) != len(names):
        raise SystemExit("%s: static or repeated definitions in the extern block: %s" % (HOST_CPP, static))
    sig = fl.find("_SIGNATURES = {")
    sig_end = fl.find("}", 0, sig + 1)
    signatures = re.findall(r'^\s*"(dog1_\w+)":', "\n".join(fl.lines[sig:sig_end - 1]), re.M)
    entry = hc.rec(a, b, "C entry points of the host library")
    del entry["text"]
    entry.update({"count": len(names), "first": hc.lines[a - 1].strip(), "last": hc.lines[b - 1].strip(),
                  "names": names, "rule": "top-level definitions named dog1_* inside the extern \"C\" block",
                  "ctypes_signatures": {"file": FW_LIB, "line": sig, "count": len(signatures),
                                        "missing_from_signatures": sorted(set(names) - set(signatures)),
                                        "not_defined": sorted(set(signatures) - set(names))}})
    A["host_entry_points"] = entry
    A["licence"] = rd.span("No licence has been chosen yet; all rights reserved by the owner until one is",
                           "added.", "README licence statement")

    # ------------------------------------------------------------ checks
    checks = {
        "four_modes": modes == ["Idle", "Active", "Holding", "Fault"],
        "twelve_drives": nodes["value"] == 12,
        "entry_points_66": len(names) == 66,
        "whole_rates": all(1000 % K[k] == 0 for k in ("APP_COMMAND_PERIOD_MS", "TOF_PERIOD_MS",
                                                      "DRIVER_HEARTBEAT_MS")),
        "socket_pair_carries_link_bytes": "socket pair that carries the D23 link bytes" in " ".join(
            A["sim_server_doc"]["text"]),
        "pi_own_bridge": "Those endpoints are the Pi's own Bridge" in " ".join(A["sim_server_doc"]["text"]),
        "host_library_has_safety": "safety" in srcs["firmware_sources"],
        "model_steps_in_process": A["sim_controller_ctrl"]["lines"][0] < A["sim_controller_mj_step"]["lines"][0],
        "sim_robot_is_simulated_teensy": "The simulated Teensy and robot" in " ".join(A["sim_robot_doc"]["text"]),
        "sim_echo_after_holdback": (A["sim_holdback"]["lines"][0] < A["sim_applied_echo"]["lines"][0]
                                    <= A["sim_holdback"]["lines"][0] + 3),
        "host_library_without_main_cpp": "main" not in srcs["firmware_sources"],
    }
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("fig01 stack checks failed: %s" % bad)

    payload = {
        "what": "Facts drawn in Figure 1(b), read from dog1 at the pinned commit by exact source text",
        "pin": PIN,
        "repo": "dog1",
        "command": "python figures/src/fig01_stack.py --repo build/dog1",
        "constants": constants,
        "limits_json": limit_rec,
        "anchors": A,
        "derived": {
            "app_command_rate_hz": 1000 // K["APP_COMMAND_PERIOD_MS"],
            "tof_rate_hz": 1000 // K["TOF_PERIOD_MS"],
            "drive_heartbeat_hz": 1000 // K["DRIVER_HEARTBEAT_MS"],
            "can_mbit_s": K["CAN_BAUD"] / 1e6,
            "control_rate_khz": K["CONTROL_RATE_HZ"] / 1000.0,
            "mode_count": len(modes),
            "drive_count": nodes["value"],
            "entry_point_count": len(names),
        },
        "checks": checks,
        "file_sha256": {p: hashlib.sha256(b).hexdigest() for p, b in blobs.items()},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if re.search(r"/(?:Users|home)/", text):
        raise SystemExit("absolute path in the record")
    (OUT / "fig01_stack.json").write_text(text, encoding="utf-8")
    print("wrote fig01_stack.json:", len(A), "anchors,", len(constants), "constants")
    for k, v in constants.items():
        print("  %-22s %-10s %s:%d" % (k, v["value"], v["file"].split("/")[-1], v["line"]))
    for k, v in A.items():
        print("  %-22s %s:%d-%d" % (k, v["file"].split("/")[-1], *v["lines"]))
    print("  modes", modes, "drives", nodes["value"], "entry points", len(names),
          "ctypes signatures", len(signatures))


if __name__ == "__main__":
    main()
