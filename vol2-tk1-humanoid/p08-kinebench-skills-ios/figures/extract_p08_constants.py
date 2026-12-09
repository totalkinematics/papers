"""Read every constant the P08 figures print from the pinned robot sources.

Usage:
    python extract_p08_constants.py --robot-repo <path to the tk1 robot git repository>
    (or set TK1_ROBOT_REPO)

Sources are read with ``git show <commit>:<path>``, so the working tree of the
repository is never touched and any checkout state is irrelevant. Each rule
matches exactly one place in its file; the value found there is compared with the
value the figures print, and the script fails if the two differ or if a pattern
stops matching. The result, with commit, path, line and source text for every
value, is written to ``figures/data/p08_constants.json``; figure scripts read
their numbers from it (``C.const(key)``).
"""

from __future__ import annotations

import argparse
import ast
import datetime as _dt
import json
import operator
import os
import re
import subprocess
import sys
from pathlib import Path

FIG_DIR = Path(__file__).resolve().parent
OUT = FIG_DIR / "data" / "p08_constants.json"

COMMITS = {
    "kb_r20": ("a48b3d02649b2ea608e3700e3c405b91ffa68a55", "KineBench branch, Round 20 (reviewed)"),
    "kb_r21": ("96587d73015638c4521bfad0fd30270375505a1e", "KineBench branch, Round 21 delta (review pending)"),
    "sk_r9": ("edfd7ab4a28d765bc0c7517abd4be01f153b8705", "skills branch, Round 9 review base"),
    "sk_r10": ("7197f8e30dba9a9de994a5909a53d2e870491f94", "skills branch, Round 10 delta"),
}

# (key, commit alias, path, regex with one capture group, cast, expected value as printed[, matches])
# A rule's regex must match exactly once in the file, or exactly `matches` times with one value.
NUM = r"([-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?)"
RULES = [
    # --- KineBench episode harness (F3) ---------------------------------------------------------------
    ("kb.episode.ticks_per_poll", "kb_r20", "kinebench/episode.py",
     r"def __init__\(self, daemon: Any, deadline: float, ticks_per_poll: int = (\d+)\)", int, 25),
    ("kb.episode.TIME_EPS", "kb_r20", "kinebench/episode.py", r"^TIME_EPS = " + NUM + r"$", float, 1e-6),
    ("kb.spec.CONTROL_RATE_HZ", "kb_r20", "spec/robot.py", r"^CONTROL_RATE_HZ = " + NUM + r"$", float, 250.0),
    ("kb.spec.POLICY_RATE_HZ", "kb_r20", "spec/robot.py", r"^POLICY_RATE_HZ = " + NUM + r"$", float, 50.0),
    ("kb.agents.think_billing", "kb_r20", "kinebench/agents.py",
     r"^\s+(episode\.think\(time\.monotonic\(\) - started\))$", str, None),
    # --- KineBench scorers (F5, F3) -------------------------------------------------------------------
    ("kb.tasks.TABLE_TOP", "kb_r20", "kinebench/tasks.py", r"^TABLE_TOP = " + NUM + r"$", float, 0.55),
    ("kb.tasks.Pad.half", "kb_r20", "kinebench/tasks.py", r"^\s+half: float = " + NUM + r"$", float, 0.035),
    ("kb.tasks.SETTLE", "kb_r20", "kinebench/tasks.py", r"^SETTLE = " + NUM + r"$", float, 1.0),
    ("kb.tasks.STILL", "kb_r20", "kinebench/tasks.py", r"^STILL = " + NUM + r"$", float, 0.02),
    ("kb.tasks.STAND_MIN_HEIGHT", "kb_r20", "kinebench/tasks.py", r"^STAND_MIN_HEIGHT = " + NUM + r"$", float, 0.28),
    ("kb.tasks.BALL_RADIUS", "kb_r20", "kinebench/tasks.py", r"^BALL_RADIUS = " + NUM + r"$", float, 0.06),
    ("kb.tasks.BALL_MOVED", "kb_r20", "kinebench/tasks.py", r"^BALL_MOVED = " + NUM + r"$", float, 0.05),
    ("kb.tasks.lift_margin", "kb_r20", "kinebench/tasks.py",
     r"pos\[2\] > TABLE_TOP \+ item\.kind\.half_height \+ " + NUM + r"\)", float, 0.03),
    ("kb.tasks.upright_deg", "kb_r20", "kinebench/tasks.py",
     r"float\(xmat\[8\]\) > math\.cos\(math\.radians\(" + NUM + r"\)\)", float, 15.0),
    ("kb.tasks.resting_tol", "kb_r20", "kinebench/tasks.py",
     r"resting = abs\(centre\[2\] - \(pad\.top \+ item\.kind\.half_height\)\) < " + NUM + r"$", float, 0.01),
    ("kb.tasks.disturbed_moved", "kb_r20", "kinebench/tasks.py", r"^\s+or moved > " + NUM + r"$", float, 0.05),
    ("kb.tasks.walk_gap_stop", "kb_r20", "kinebench/tasks.py",
     r"if gap >= (0\.5) \+ BALL_RADIUS:", float, 0.5),
    ("kb.tasks.walk_closeness", "kb_r20", "kinebench/tasks.py",
     r"closeness = max\(0\.0, min\(1\.0, 1\.0 - \(gap - (0\.56\) / 1\.2)\)\)", str, "0.56) / 1.2"),
    ("kb.tasks.count_wanted", "kb_r20", "kinebench/tasks.py",
     r"wanted = int\(rng\.integers\((1, 4)\)\)", str, "1, 4"),
    ("kb.tasks.count_max_digits", "kb_r20", "kinebench/tasks.py",
     r'len\(numbers\[0\]\.lstrip\("-"\)\) <= (\d+)', int, 6),
    # the same fall test appears in _walk_score and _walk_pick_score (2 matches, same value)
    ("kb.tasks.fall_tilt_deg", "kb_r20", "kinebench/tasks.py",
     r"and tilt <= math\.radians\(" + NUM + r"\)", float, 40.0, 2),
    # --- phone link (F2, F4) --------------------------------------------------------------------------
    ("kb.phone.PORT", "kb_r20", "skills/phone.py", r"^PORT = (\d+)", int, 8766),
    ("kb.phone.FRAME_MAX_AGE", "kb_r20", "skills/phone.py", r"^FRAME_MAX_AGE = " + NUM, float, 0.2),
    ("kb.phone.FRAME_SKEW", "kb_r20", "skills/phone.py", r"^FRAME_SKEW = " + NUM, float, 0.02),
    # --- TK1Face Swift sources (F4, F9) ---------------------------------------------------------------
    ("ios.SensorsState.relocalizeLimit", "kb_r20", "ios/TK1Face/SensorsState.swift",
     r"static let relocalizeLimit: TimeInterval = " + NUM, float, 10.0),
    ("ios.SensorsState.resetWindow", "kb_r20", "ios/TK1Face/SensorsState.swift",
     r"static let resetWindow: TimeInterval = " + NUM, float, 0.25),
    ("ios.SensorsState.maxBackoff", "kb_r20", "ios/TK1Face/SensorsState.swift",
     r"static let maxBackoff: TimeInterval = " + NUM, float, 10.0),
    ("ios.SensorsState.frameMaxAge", "kb_r20", "ios/TK1Face/SensorsState.swift",
     r"static let frameMaxAge: TimeInterval = " + NUM, float, 0.2),
    ("ios.SensorsState.frameSkew", "kb_r20", "ios/TK1Face/SensorsState.swift",
     r"static let frameSkew: TimeInterval = " + NUM, float, 0.02),
    ("ios.SensorsState.backoff_rule", "kb_r20", "ios/TK1Face/SensorsState.swift",
     r"let delay = (min\(Self\.maxBackoff, pow\(2\.0, Double\(failureCount - 1\)\)\))", str,
     "min(Self.maxBackoff, pow(2.0, Double(failureCount - 1)))"),
    ("ios.SensorsState.r21.relocalizeLimit", "kb_r21", "ios/TK1Face/SensorsState.swift",
     r"static let relocalizeLimit: TimeInterval = " + NUM, float, 10.0),
    ("ios.SensorsState.r21.resetWindow", "kb_r21", "ios/TK1Face/SensorsState.swift",
     r"static let resetWindow: TimeInterval = " + NUM, float, 0.25),
    ("ios.SensorsState.r21.maxBackoff", "kb_r21", "ios/TK1Face/SensorsState.swift",
     r"static let maxBackoff: TimeInterval = " + NUM, float, 10.0),
    ("ios.Lines.requestMax", "kb_r20", "ios/TK1Face/Lines.swift", r"static let requestMax = (64 \* 1024)", str,
     "64 * 1024"),
    ("ios.Lines.r21.jsonMaxDepth", "kb_r21", "ios/TK1Face/Lines.swift", r"static let jsonMaxDepth = (\d+)", int, 8),
    ("ios.LineServer.maxConnections", "kb_r20", "ios/TK1Face/LineServer.swift",
     r"static let maxConnections = (\d+)", int, 4),
    ("ios.LineServer.keepaliveIdle", "kb_r20", "ios/TK1Face/LineServer.swift", r"tcp\.keepaliveIdle = (\d+)", int, 10),
    ("ios.LineServer.keepaliveInterval", "kb_r20", "ios/TK1Face/LineServer.swift",
     r"tcp\.keepaliveInterval = (\d+)", int, 5),
    ("ios.LineServer.keepaliveCount", "kb_r20", "ios/TK1Face/LineServer.swift", r"tcp\.keepaliveCount = (\d+)", int, 3),
    ("ios.LineServer.retry", "kb_r20", "ios/TK1Face/LineServer.swift", r"retry: TimeInterval = (\d+)", int, 2),
    ("ios.LineServer.idleTimeout", "kb_r20", "ios/TK1Face/LineServer.swift",
     r"idleTimeout: TimeInterval = (\d+), sendTimeout", int, 60),
    ("ios.LineServer.sendTimeout_rule", "kb_r20", "ios/TK1Face/LineServer.swift",
     r"self\.sendTimeout = (sendTimeout \?\? \(idleTimeout > 0 \? min\(idleTimeout, 10\) : 10\))", str,
     "sendTimeout ?? (idleTimeout > 0 ? min(idleTimeout, 10) : 10)"),
    # --- MCP server schemas and guards, KineBench branch (F2) ---------------------------------------------
    ("kb.server.Finite", "kb_r20", "mcp_server/server.py",
     r"^Finite = (Annotated\[float, Field\(allow_inf_nan=False\)\])$", str,
     "Annotated[float, Field(allow_inf_nan=False)]"),
    ("kb.server.Stride", "kb_r20", "mcp_server/server.py",
     r"^Stride = Annotated\[float, Field\(allow_inf_nan=False, (ge=-MAX_WALK_DISTANCE, le=MAX_WALK_DISTANCE)\)\]$",
     str, "ge=-MAX_WALK_DISTANCE, le=MAX_WALK_DISTANCE"),
    ("kb.server.turn_bound", "kb_r20", "mcp_server/server.py",
     r"^\s+degrees: Annotated\[float, Field\(allow_inf_nan=False, (ge=-math\.degrees\(MAX_TURN\), "
     r"le=math\.degrees\(MAX_TURN\))\)\],$", str, "ge=-math.degrees(MAX_TURN), le=math.degrees(MAX_TURN)"),
    ("kb.server.walk_to_heading", "kb_r20", "mcp_server/server.py",
     r"heading_degrees: (\w+) = 0\.0\) -> str:", str, "Finite"),
    ("kb.server.pick_width", "kb_r20", "mcp_server/server.py",
     r"width: Annotated\[float, Field\(allow_inf_nan=False, (ge=MIN_WIDTH, le=MAX_WIDTH)\)\] = 0\.05$", str,
     "ge=MIN_WIDTH, le=MAX_WIDTH"),
    ("kb.server.failed_form", "kb_r20", "mcp_server/server.py", r'comes back as "(Failed: <reason>)"', str,
     "Failed: <reason>"),
    ("kb.server.motion_lock", "kb_r20", "mcp_server/server.py",
     r'^"""(One motion tool at a time: a second would interleave its commands with the first\. stop never takes it\.)"""$',
     str, None),
    ("kb.server.busy_reply", "kb_r20", "mcp_server/server.py",
     r'Outcome\(False, f"\{_motion_name\} (is still running; call stop to end it)"\)', str,
     "is still running; call stop to end it"),
    ("kb.server.log_strict", "kb_r20", "mcp_server/server.py", r"^\s+return json\.dumps\(_plain\(value\), (allow_nan=False)",
     str, "allow_nan=False"),
    ("kb.server.schema_refusal_log", "kb_r20", "mcp_server/server.py",
     r"^\s+if (isinstance\(error\.__cause__, ValidationError\)):$", str, "isinstance(error.__cause__, ValidationError)"),
    ("kb.server.real_phone", "kb_r20", "mcp_server/server.py",
     r'phone = Phone\(os\.environ\.get\("TK1_PHONE", "(tk1-face\.local)"\)\)', str, "tk1-face.local"),
    ("kb.server.sim_switch", "kb_r20", "mcp_server/server.py", r'if os\.environ\.get\("(TK1_SIM)"\) == "1":', str,
     "TK1_SIM"),
    ("kb.server.attach_doc", "kb_r20", "mcp_server/server.py",
     r'^\s+"""(Serve an already connected robot, such as a simulated one in a KineBench episode\.)"""$', str, None),
    # --- skills limits, KineBench branch (F2) ------------------------------------------------------------
    ("kb.robot.MAX_WALK_DISTANCE", "kb_r20", "skills/robot.py", r"^MAX_WALK_DISTANCE = " + NUM + r"$", float, 2.0),
    ("kb.robot.MAX_TURN_deg", "kb_r20", "skills/robot.py", r"^MAX_TURN = math\.radians\(" + NUM + r"\)$", float,
     90.0),
    ("kb.robot.width", "kb_r20", "skills/robot.py", r"^MIN_WIDTH, MAX_WIDTH = (0\.01, 0\.07)$", str, "0.01, 0.07"),
    # --- links, daemon and devices, KineBench branch (F2) ------------------------------------------------
    ("kb.daemon.HOST", "kb_r20", "lowlevel/daemon.py", r'^HOST, PORT = "(127\.0\.0\.1)", \d+$', str, "127.0.0.1"),
    ("kb.daemon.PORT", "kb_r20", "lowlevel/daemon.py", r'^HOST, PORT = "127\.0\.0\.1", (\d+)$', int, 8765),
    ("kb.client.TcpLink_stop", "kb_r20", "lowlevel/client.py",
     r"Ordinary calls share one connection; (`stop` has its own), so it$", str, "`stop` has its own"),
    ("kb.client.SteppingLink_doc", "kb_r20", "lowlevel/client.py",
     r'"""Drives a simulated daemon\'s clock from the client side: (every status poll advances the simulation)\.$', str,
     "every status poll advances the simulation"),
    ("kb.client.ticks_per_poll", "kb_r20", "lowlevel/client.py",
     r"def __init__\(self, daemon: Any, ticks_per_poll: int = (\d+)\) -> None:", int, 25),
    ("kb.vision.RealCameras_doc", "kb_r20", "skills/vision.py",
     r"\"\"\"The robot's cameras: (RealSense D435i through pyrealsense2, the stereo pair and wrist cameras through UVC)\.",
     str, "RealSense D435i through pyrealsense2, the stereo pair and wrist cameras through UVC"),
    ("kb.phone.host", "kb_r20", "skills/phone.py",
     r'def __init__\(self, host: str = "(tk1-face\.local)", port: int = PORT, timeout: float = 0\.5\)', str,
     "tk1-face.local"),
    ("kb.phone.getaddrinfo", "kb_r20", "skills/phone.py", r"found = (socket\.getaddrinfo)\(host, port,", str,
     "socket.getaddrinfo"),
    ("kb.daemon.rpc", "kb_r20", "lowlevel/daemon.py",
     r"^It runs the control loop in a thread and answers a (small JSON-lines RPC on localhost)\.", str,
     "small JSON-lines RPC on localhost"),
    ("kb.phone.protocol", "kb_r20", "skills/phone.py",
     r"^The phone runs ios/TK1Face, which listens on TCP port 8766 and (answers one JSON line per request)", str,
     "answers one JSON line per request"),
    ("kb.phone.SimPhone_doc", "kb_r20", "skills/phone.py",
     r'"""The simulated robot\'s phone: (its rear camera on the head, rendered by the daemon, and a face that is '
     r'remembered)\."""', str, "its rear camera on the head, rendered by the daemon, and a face that is remembered"),
    ("kb.speech.say_engines", "kb_r20", "skills/speech.py", r"^(`say` uses Piper if a voice model is installed, else espeak-ng\.)",
     str, "`say` uses Piper if a voice model is installed, else espeak-ng."),
    ("kb.speech.listen_engines", "kb_r20", "skills/speech.py", r"^(transcribes with whisper\.cpp)\.", str,
     "transcribes with whisper.cpp"),
    ("ios.RobotLink.port", "kb_r20", "ios/TK1Face/RobotLink.swift", r"static let port: NWEndpoint\.Port = (\d+)$", int,
     8766),
    ("ios.RobotLink.service", "kb_r20", "ios/TK1Face/RobotLink.swift",
     r'NWListener\.Service\(name: "TK1 face", type: "(_tk1face\._tcp)"\)', str, "_tk1face._tcp"),
    ("ios.RobotLink.r21.service", "kb_r21", "ios/TK1Face/RobotLink.swift",
     r'NWListener\.Service\(name: "TK1 face", type: "(_tk1face\._tcp)"\)', str, "_tk1face._tcp"),
    ("ios.project.bonjour", "kb_r20", "ios/project.yml", r"^\s+NSBonjourServices: \[(_tk1face\._tcp)\]$", str,
     "_tk1face._tcp"),
    ("kb.docs.saferobot", "kb_r20", "docs/software.md",
     r"^(Only the daemon touches hardware, and only `lowlevel\.safety\.SafeRobot` builds actuator commands\.)$", str, None),
    ("kb.docs.stack", "kb_r20", "docs/software.md", r"^(model ──MCP over SSH──> mcp_server ──> skills .*)$", str, None),
    ("kb.docs.sim_server", "kb_r20", "docs/software.md", r"^(TK1_SIM=1 uv run python -m mcp_server\.server)\s+#", str,
     "TK1_SIM=1 uv run python -m mcp_server.server"),
    ("kb.episode.SERVING", "kb_r20", "kinebench/episode.py", r"^(SERVING = threading\.Lock\(\))$", str,
     "SERVING = threading.Lock()"),
    ("kb.episode.attach", "kb_r20", "kinebench/episode.py", r"^\s+(mcp\.attach\(self\.robot\))$", str,
     "mcp.attach(self.robot)"),
    ("kb.episode.robot_wiring", "kb_r20", "kinebench/episode.py",
     r"^\s+self\.robot = (Robot\(self\._link, LinkCameras\(self\._link\), SimPhone\(self\._link\)\))$", str,
     "Robot(self._link, LinkCameras(self._link), SimPhone(self._link))"),
    ("kb.episode.budget_link", "kb_r20", "kinebench/episode.py", r"^class (_BudgetSteppingLink\(SteppingLink\)):$", str,
     "_BudgetSteppingLink(SteppingLink)"),
    ("kb.vision.LinkCameras_doc", "kb_r20", "skills/vision.py",
     r'^    """(Cameras rendered by a simulated robot, fetched over the daemon link)\."""$', str,
     "Cameras rendered by a simulated robot, fetched over the daemon link"),
    ("kb.hw.RealHardware_doc", "kb_r20", "lowlevel/hardware.py",
     r"^(`RealHardware` \(lowlevel\.real\) opens SocketCAN and serial ports)\.", str,
     "`RealHardware` (lowlevel.real) opens SocketCAN and serial ports"),
    ("kb.hw.Hardware_protocol", "kb_r20", "lowlevel/hardware.py", r"^class (Hardware)\(Protocol\):$", str, "Hardware"),
    ("kb.hw.SimRobot_same", "kb_r20", "lowlevel/hardware.py", r"^(same interface on MuJoCo)\.", str,
     "same interface on MuJoCo"),
    ("kb.docs.stack_hw", "kb_r20", "docs/software.md", r"──> safety supervisor ──> (CAN, IMU, servos)$", str,
     "CAN, IMU, servos"),
    ("kb.docs.station", "kb_r20", "docs/software.md", r"(The station runs the MCP client)$", str,
     "The station runs the MCP client"),
    ("kb.server.stdio_ssh", "kb_r20", "mcp_server/server.py",
     r"^Then add it to any MCP client, Claude Code for one, (as a stdio server over SSH from the station)\.$", str,
     "as a stdio server over SSH from the station"),
    # --- skills branch, Round 9 review base (F2, F6) ------------------------------------------------------
    ("sk9.robot.MAX_WALK_DISTANCE", "sk_r9", "skills/robot.py", r"^MAX_WALK_DISTANCE = " + NUM + r"$", float, 2.0),
    ("sk9.robot.MAX_TURN_deg", "sk_r9", "skills/robot.py", r"^MAX_TURN = math\.radians\(" + NUM + r"\)$", float, 90.0),
    ("sk9.robot.width", "sk_r9", "skills/robot.py", r"^MIN_WIDTH, MAX_WIDTH = (0\.01, 0\.05)$", str, "0.01, 0.05"),
    ("sk9.robot.height", "sk_r9", "skills/robot.py", r"^MIN_HEIGHT, MAX_HEIGHT = (0\.01, 0\.50)$", str, "0.01, 0.50"),
    ("sk9.server.Heading", "sk_r9", "mcp_server/server.py",
     r"^Heading = Annotated\[float, Field\(allow_inf_nan=False, (ge=-math\.degrees\(MAX_TURN\), "
     r"le=math\.degrees\(MAX_TURN\))\)\]$", str, "ge=-math.degrees(MAX_TURN), le=math.degrees(MAX_TURN)"),
    ("sk9.server.walk_to_heading", "sk_r9", "mcp_server/server.py", r"heading_degrees: (\w+) = 0\.0\) -> str:", str,
     "Heading"),
    ("sk9.server.pick_width", "sk_r9", "mcp_server/server.py",
     r"^\s+width: Annotated\[float, Field\(allow_inf_nan=False, (ge=MIN_WIDTH, le=MAX_WIDTH)\)\] = 0\.05,$", str,
     "ge=MIN_WIDTH, le=MAX_WIDTH"),
    ("sk9.server.pick_height", "sk_r9", "mcp_server/server.py",
     r"^\s+height: Annotated\[float, Field\(allow_inf_nan=False, ge=MIN_HEIGHT, le=MAX_HEIGHT\)\] (\| None = None),$",
     str, "| None = None"),
    ("sk9.server.height_omitted", "sk_r9", "mcp_server/server.py", r"(omit it to keep full stop margin)", str,
     "omit it to keep full stop margin"),
    # --- skills branch, Round 10 delta (F2, F6) -----------------------------------------------------------
    ("sk10.robot.width", "sk_r10", "skills/robot.py", r"^MIN_WIDTH, MAX_WIDTH = (0\.01, 0\.05)$", str, "0.01, 0.05"),
    ("sk10.robot.height", "sk_r10", "skills/robot.py", r"^MIN_HEIGHT, MAX_HEIGHT = (0\.01, 0\.50)$", str, "0.01, 0.50"),
    ("sk10.server.walk_to_heading", "sk_r10", "mcp_server/server.py", r"heading_degrees: (\w+) = 0\.0\) -> str:", str,
     "Heading"),
    ("sk10.server.fail_closed", "sk_r10", "mcp_server/server.py",
     r"omitting `height` fails closed to `MAX_HEIGHT` \((0\.50) m\)", float, 0.5),
    # --- skills branch: the pick, place and walk_to gates (F6), read at the R10 delta ---------------------------
    # The module constants sit on the same lines at edfd7ab4 (R9); the R10-only gates are checked in
    # skills_branch_facts below.
    ("sk10.robot.GRASP_ARRIVAL", "sk_r10", "skills/robot.py", r"^GRASP_ARRIVAL = " + NUM + r"$", float, 0.025),
    ("sk10.robot.MIN_WEIGHED_KG", "sk_r10", "skills/robot.py", r"^MIN_WEIGHED_KG = " + NUM + r"$", float, -0.05),
    ("sk10.robot.GRIP_CLOSED", "sk_r10", "skills/robot.py", r"^GRIP_OPEN, GRIP_CLOSED = 1\.35, " + NUM + r"$", float,
     0.05),
    ("sk10.robot.GRIP_SQUEEZE", "sk_r10", "skills/robot.py", r"^GRIP_SQUEEZE = " + NUM + r"$", float, 0.1),
    ("sk10.robot.JAW_MOVED", "sk_r10", "skills/robot.py", r"^JAW_MOVED = " + NUM + r"$", float, 0.1),
    ("sk10.robot.LIFT", "sk_r10", "skills/robot.py", r"^LIFT = " + NUM + r"$", float, 0.06),
    ("sk10.control.GRIP_REACHED", "sk_r10", "lowlevel/control.py", r"^GRIP_REACHED = " + NUM + r"$", float, 0.01),
    ("sk10.robot.SUSTAINED_MARGIN", "sk_r10", "skills/robot.py", r"^_SUSTAINED_MARGIN = " + NUM + r"$", float, 1.3),
    ("sk10.robot.torque_fraction", "sk_r10", "skills/robot.py",
     r"math\.isfinite\(val\) and abs\(val\) <= " + NUM + r" \* _HELD_TORQUE_LIMITS\[name\]", float, 0.92),
    ("sk10.robot.grid_mm", "sk_r10", "skills/robot.py",
     r"sampled at <= (\d+) mm spacing so even MIN_WIDTH \(1 cm\) cylinders cannot slip between grid points", int, 6),
    ("sk10.robot.reach", "sk_r10", "skills/robot.py",
     r"that point is out of the arm's reach: it must be (0\.22 to 0\.42) m from the shoulder", str, "0.22 to 0.42"),
    ("sk10.robot.pick_success", "sk_r10", "skills/robot.py",
     r'return Outcome\(True, f"(holding it in the \{side\} hand, about \{kg:\.2f\} kg)"', str,
     "holding it in the {side} hand, about {kg:.2f} kg"),
    ("sk10.robot.place_success", "sk_r10", "skills/robot.py", r'return Outcome\(True, f"(released it from the \{side\} hand)"\)',
     str, "released it from the {side} hand"),
    ("sk10.robot.walk_success", "sk_r10", "skills/robot.py",
     r'return Outcome\(True, f"(walked \{distance:\.2f\} m, measured \{how\}, and stands still)"', str,
     "walked {distance:.2f} m, measured {how}, and stands still"),
    ("sk10.robot.place_parks", "sk_r10", "skills/robot.py",
     r'f"(released it at the spot, but the \{side\} arm cannot fold back without hitting it), so it stays "', str,
     "released it at the spot, but the {side} arm cannot fold back without hitting it"),
    ("sk10.robot.MAX_WALK_DISTANCE", "sk_r10", "skills/robot.py", r"^MAX_WALK_DISTANCE = " + NUM + r"$", float, 2.0),
    ("sk10.robot.MAX_TURN_deg", "sk_r10", "skills/robot.py", r"^MAX_TURN = math\.radians\(" + NUM + r"\)$", float,
     90.0),
    ("sk10.robot.SIDE_STEP", "sk_r10", "skills/robot.py", r"^SIDE_STEP = " + NUM + r"$", float, 0.15),
    ("sk10.robot.TRAVEL_MARGIN", "sk_r10", "skills/robot.py", r"^TRAVEL_MARGIN = " + NUM + r"$", float, 0.3),
    ("sk10.robot.DRIFT", "sk_r10", "skills/robot.py", r"^DRIFT = " + NUM + r"$", float, 0.1),
    ("sk10.robot.JUMP", "sk_r10", "skills/robot.py", r"^JUMP = " + NUM + r"$", float, 0.05),
    ("sk10.robot.OBSTACLE_DISTANCE", "sk_r10", "skills/robot.py", r"^OBSTACLE_DISTANCE = " + NUM + r"$", float, 0.4),
    ("sk10.robot.STOP_MARGIN", "sk_r10", "skills/robot.py", r"^STOP_MARGIN = " + NUM + r"$", float, 0.1),
    ("sk10.robot.TOE_MARGIN", "sk_r10", "skills/robot.py", r"^TOE_MARGIN = " + NUM + r"$", float, 0.02),
    ("sk10.robot.WORK_HEIGHT", "sk_r10", "skills/robot.py", r"^WORK_HEIGHT = " + NUM + r"$", float, 0.45),
    ("sk10.robot.WORK_TOP", "sk_r10", "skills/robot.py", r"^WORK_TOP = " + NUM + r"$", float, 0.62),
    ("sk10.robot.FACE_TOL", "sk_r10", "skills/robot.py", r"^FACE_TOL = " + NUM + r"$", float, 0.012),
    ("sk10.robot.COLUMN", "sk_r10", "skills/robot.py", r"^COLUMN = " + NUM + r"$", float, 0.05),
    ("sk10.robot.OBSTACLE_BAND", "sk_r10", "skills/robot.py", r"^OBSTACLE_BAND = \((0\.03, 1\.15)\)$", str,
     "0.03, 1.15"),
    ("sk10.robot.OVERHEAD_BAND_low", "sk_r10", "skills/robot.py", r"^OVERHEAD_BAND = \(" + NUM + r", OBSTACLE_BAND\[1\]\)$",
     float, 0.63),
    ("sk10.robot.LEVEL_TILT", "sk_r10", "skills/robot.py", r"^LEVEL_TILT = (-DIMENSIONS\.depth_pitch)$", str,
     "-DIMENSIONS.depth_pitch"),
    ("sk10.robot.WATCH_TILT", "sk_r10", "skills/robot.py",
     r'^WATCH_TILT = (next\(joint\.upper for joint in SERVO_JOINTS if joint\.name == "neck_tilt"\))$', str,
     'next(joint.upper for joint in SERVO_JOINTS if joint.name == "neck_tilt")'),
    ("sk10.spec.depth_pitch", "sk_r10", "spec/robot.py", r"^\s+depth_pitch: float = " + NUM + r"$", float, 0.4363),
    ("sk10.spec.neck_tilt_upper", "sk_r10", "spec/robot.py",
     r'^\s+ServoJoint\("neck_tilt", 2, "neck", "head", \(0\.0, 0\.0, DIMENSIONS\.neck_to_tilt\), Y, -0\.6, ' + NUM + r"\),$",
     float, 0.6),
    ("sk10.robot.carve_az_step", "sk_r10", "skills/robot.py", r"^\s+az_step = " + NUM + r"$", float, 0.005),
    ("sk10.robot.carve_run", "sk_r10", "skills/robot.py", r"^\s+return (run_bins >= 3 and run_pixels >= 40)$", str,
     "run_bins >= 3 and run_pixels >= 40"),
    ("sk10.robot.carve_doc", "sk_r10", "skills/robot.py",
     r"^\s+(In the gravity-levelled frame centered at the depth camera `cam_xyz`), every straight camera ray lies in a$",
     str, "In the gravity-levelled frame centered at the depth camera `cam_xyz`"),
    ("sk9.robot.hand_up_min", "sk_r9", "skills/robot.py", r"if float\(_hand_up\(side, cand\)\[2\]\) < " + NUM + r":",
     float, 0.85, 2),
]


def git_show(repo: Path, sha: str, path: str) -> str:
    out = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "show", "%s:%s" % (sha, path)],
                         check=True, capture_output=True)
    return out.stdout.decode("utf-8")


def commit_date(repo: Path, sha: str) -> str:
    out = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "log", "-1", "--format=%cI", sha],
                         check=True, capture_output=True, text=True)
    return out.stdout.strip()


class Sources:
    def __init__(self, repo: Path):
        self.repo = repo
        self._cache: dict[tuple[str, str], str] = {}

    def text(self, alias: str, path: str) -> str:
        key = (alias, path)
        if key not in self._cache:
            self._cache[key] = git_show(self.repo, COMMITS[alias][0], path)
        return self._cache[key]


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def entry(alias, path, line, value, src):
    return {"value": value, "commit": COMMITS[alias][0][:8], "path": path, "line": line, "source": src.strip()}


def run_rules(src: Sources) -> dict:
    out = {}
    for rule in RULES:
        key, alias, path, pattern, cast, expected = rule[:6]
        want_n = rule[6] if len(rule) > 6 else 1
        text = src.text(alias, path)
        found = list(re.finditer(pattern, text, flags=re.M))
        if key == "kb.agents.think_billing":
            if len(found) < 1:
                raise SystemExit("%s: pattern not found in %s@%s" % (key, path, alias))
            lines = [line_of(text, m.start()) for m in found]
            out[key] = entry(alias, path, lines, len(found), found[0].group(1))
            continue
        if len(found) != want_n:
            raise SystemExit("%s: pattern matched %d times in %s@%s (want %d)" % (key, len(found), path, alias,
                                                                                 want_n))
        values = {cast(m.group(1)) for m in found}
        if len(values) != 1:
            raise SystemExit("%s: the %d matches disagree: %r" % (key, want_n, sorted(values)))
        m = found[0]
        value = cast(m.group(1))
        if expected is not None and value != expected:
            raise SystemExit("%s: source says %r, the figures print %r" % (key, value, expected))
        lns = [line_of(text, f.start()) for f in found]
        ln = lns[0] if want_n == 1 else lns
        out[key] = entry(alias, path, ln, value, text.splitlines()[lns[0] - 1])
    return out


def _func(tree: ast.AST, name: str, cls: str | None = None) -> ast.FunctionDef:
    scope = tree
    if cls is not None:
        scope = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == cls)
    hits = [n for n in ast.walk(scope) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name]
    if len(hits) != 1:
        raise SystemExit("function %s.%s found %d times" % (cls, name, len(hits)))
    return hits[0]


def _num(node: ast.AST) -> float:
    """Evaluate a numeric literal expression such as 1.0 / 3.0."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp):
        ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
        return ops[type(node.op)](_num(node.left), _num(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_num(node.operand)
    raise SystemExit("not a numeric literal: %s" % ast.dump(node))


def episode_facts(src: Sources) -> dict:
    out = {}
    path = "kinebench/episode.py"
    text = src.text("kb_r20", path)
    tree = ast.parse(text)
    lines = text.splitlines()
    # HIDDEN and FINISH
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name == "HIDDEN":
                out["kb.episode.HIDDEN"] = entry("kb_r20", path, node.lineno, sorted(ast.literal_eval(node.value)),
                                                 lines[node.lineno - 1])
            elif name == "FINISH":
                d = ast.literal_eval(node.value)
                out["kb.episode.FINISH"] = entry("kb_r20", path, node.lineno, d["name"], lines[node.lineno - 1])
                schema = d["input_schema"]
                out["kb.episode.FINISH_required"] = entry("kb_r20", path, node.lineno, list(schema["required"]),
                                                          "FINISH input_schema required %s, properties %s" % (
                                                              schema["required"], sorted(schema["properties"])))
    assert out["kb.episode.HIDDEN"]["value"] == ["listen", "say"], out["kb.episode.HIDDEN"]
    assert out["kb.episode.FINISH"]["value"] == "finish"
    assert out["kb.episode.FINISH_required"]["value"] == ["answer"], out["kb.episode.FINISH_required"]
    # stop(): the order of the reasons it returns
    stop = _func(tree, "stop", "Episode")
    seg = "\n".join(lines[stop.lineno - 1:stop.end_lineno])
    order = re.findall(r'return "(\w+)"', seg)
    tail = re.findall(r'or "(\w+)"\)', seg)
    order = order + tail
    if order != ["error", "finish", "time", "calls", "end_turn"]:
        raise SystemExit("Episode.stop order changed: %r" % order)
    out["kb.episode.stop_order"] = entry("kb_r20", path, [stop.lineno, stop.end_lineno], order,
                                         "def stop(self, usage, error) -> str")
    # line ranges of the methods the figure draws
    ranges = {}
    for name in ("__post_init__", "_serve", "done", "tools", "think", "settle", "episode_time", "call", "stop",
                 "record"):
        f = _func(tree, name, "Episode")
        ranges[name] = [f.lineno, f.end_lineno]
    link = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == "_BudgetSteppingLink")
    ranges["_BudgetSteppingLink"] = [link.lineno, link.end_lineno]
    fin = next(i + 1 for i, s in enumerate(lines) if s.strip() == 'if safe_tool == "finish":')
    ranges["call: finish intercepted"] = [fin, fin + 4]
    out["kb.episode.ranges"] = entry("kb_r20", path, None, ranges, "ast line ranges")
    out["kb.episode.loc"] = {"value": {"kb_r20": len(lines), "kb_r21": len(src.text("kb_r21", path).splitlines())},
                             "commit": "a48b3d02, 96587d73", "path": path, "line": None, "source": "line count"}
    return out


def tool_names(src: Sources, alias: str) -> list[str]:
    text = src.text(alias, "mcp_server/server.py")
    return re.findall(r"^@guarded_tool\n(?:async )?def (\w+)\(", text, flags=re.M)


def mcp_facts(src: Sources) -> dict:
    out = {}
    names = tool_names(src, "kb_r20")
    if len(names) != 14:
        raise SystemExit("expected 14 MCP tools, found %d: %r" % (len(names), names))
    out["kb.mcp.tools"] = entry("kb_r20", "mcp_server/server.py", None, names, "@guarded_tool definitions")
    for alias in ("kb_r21", "sk_r9", "sk_r10"):
        other = tool_names(src, alias)
        if sorted(other) != sorted(names):
            raise SystemExit("MCP tool names differ on %s: %r" % (alias, other))
    hidden = src.text("kb_r20", "kinebench/episode.py")
    assert 'HIDDEN = {"say", "listen"}' in hidden
    out["kb.episode.tool_count"] = {"value": len(names) - 2 + 1, "commit": "a48b3d02",
                                    "path": "mcp_server/server.py + kinebench/episode.py", "line": None,
                                    "source": "len(list_tools()) - len(HIDDEN) + 1 (finish)"}
    return out


SERVER_GUARDS = {   # guard name: pattern that must match exactly once in mcp_server/server.py on every commit (F2)
    "Finite": r"^Finite = Annotated\[float, Field\(allow_inf_nan=False\)\]$",
    "Stride": r"^Stride = Annotated\[float, Field\(allow_inf_nan=False, ge=-MAX_WALK_DISTANCE, le=MAX_WALK_DISTANCE\)\]$",
    "_motion lock": r"^_motion = threading\.Lock\(\)$",
    "busy reply": r"is still running; call stop to end it",
    "stop never takes it": r"stop never takes it\.",
    "Failed: <reason>": r'^    return f"Failed: \{reason\}"$',
    "strict JSON log": r"json\.dumps\(_plain\(value\), allow_nan=False\)",
    "log never fails a tool": r"must never fail a tool",
    "schema refusals logged": r"isinstance\(error\.__cause__, ValidationError\)",
}


def server_facts(src: Sources) -> dict:
    """pick's parameters on each branch, and the server guards on all four commits (F2)."""
    out = {}
    path = "mcp_server/server.py"
    for alias, prefix in (("kb_r20", "kb"), ("sk_r9", "sk9"), ("sk_r10", "sk10")):
        f = _func(ast.parse(src.text(alias, path)), "pick")
        names = [a.arg for a in f.args.args]
        out[prefix + ".server.pick_params"] = entry(alias, path, f.lineno, names,
                                                    "async def pick(%s)" % ", ".join(names))
    for alias, prefix in (("sk_r9", "sk9"), ("sk_r10", "sk10")):          # F6 panel titles
        tree = ast.parse(src.text(alias, path))
        for tool in ("place", "walk_to"):
            f = _func(tree, tool)
            names = [a.arg for a in f.args.args]
            out["%s.server.%s_params" % (prefix, tool)] = entry(alias, path, f.lineno, names,
                                                                "async def %s(%s)" % (tool, ", ".join(names)))
    for p in ("sk9", "sk10"):
        if out[p + ".server.place_params"]["value"] != ["x", "y", "z"] or \
                out[p + ".server.walk_to_params"]["value"] != ["forward", "left", "heading_degrees"]:
            raise SystemExit("%s place/walk_to parameters changed" % p)
    if out["kb.server.pick_params"]["value"] != ["x", "y", "z", "width"]:
        raise SystemExit("KineBench pick parameters changed: %r" % out["kb.server.pick_params"]["value"])
    for p in ("sk9", "sk10"):
        if out[p + ".server.pick_params"]["value"] != ["x", "y", "z", "width", "height"]:
            raise SystemExit("%s pick parameters changed: %r" % (p, out[p + ".server.pick_params"]["value"]))
    table = {}
    for alias in ("kb_r20", "kb_r21", "sk_r9", "sk_r10"):
        text = src.text(alias, path)
        row = {}
        for name, pat in SERVER_GUARDS.items():
            hits = list(re.finditer(pat, text, flags=re.M))
            if len(hits) != 1:
                raise SystemExit("guard %r matched %d times in %s@%s (want 1)" % (name, len(hits), path, alias))
            row[name] = line_of(text, hits[0].start())
        table[COMMITS[alias][0][:8]] = row
    out["server.guards"] = {"value": table, "commit": ", ".join(table), "path": path, "line": None,
                            "source": "each guard pattern matches once on every commit: " + ", ".join(SERVER_GUARDS)}
    return out


def task_facts(src: Sources) -> dict:
    path = "kinebench/tasks.py"
    text = src.text("kb_r20", path)
    tree = ast.parse(text)
    lines = text.splitlines()
    task_cls = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == "Task")
    defaults = {}
    for st in task_cls.body:
        if isinstance(st, ast.AnnAssign) and st.value is not None and isinstance(st.target, ast.Name):
            if st.target.id in ("robot_seconds", "max_calls", "chance"):
                defaults[st.target.id] = _num(st.value)
    tasks = []
    for call in ast.walk(tree):
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "Task":
            pos = call.args
            if len(pos) < 5 or not isinstance(pos[0], ast.Constant):
                continue
            kw = {k.arg: _num(k.value) for k in call.keywords if k.arg in ("robot_seconds", "max_calls", "chance")}
            score_fn = pos[3].id
            f = _func(tree, score_fn)
            seg = "\n".join(lines[f.lineno - 1:f.end_lineno])
            tasks.append({
                "id": pos[0].value,
                "robot_seconds": kw.get("robot_seconds", defaults["robot_seconds"]),
                "max_calls": int(kw.get("max_calls", defaults["max_calls"])),
                "chance": kw.get("chance", defaults["chance"]),
                "score": score_fn,
                "settles": "episode.settle(SETTLE)" in seg,
                "line": call.lineno,
            })
    ids = [t["id"] for t in tasks]
    want = ["pick-named", "place-on-pad", "count", "nearest-hand", "sort-two", "walk-to-ball", "walk-and-pick"]
    if ids != want:
        raise SystemExit("TASKS changed: %r" % ids)
    no_settle = [t["id"] for t in tasks if not t["settles"]]
    if no_settle != ["count"]:
        raise SystemExit("settle coverage changed: %r" % no_settle)
    return {"kb.tasks.TASKS": entry("kb_r20", path, None, tasks, "Task(...) entries in TASKS"),
            "kb.tasks.defaults": entry("kb_r20", path, task_cls.lineno, defaults, "class Task defaults")}


def vision_facts(src: Sources) -> dict:
    """LinkCameras.NAMES and the docstring that follows it, from the class body (F2)."""
    path = "skills/vision.py"
    text = src.text("kb_r20", path)
    tree = ast.parse(text)
    lines = text.splitlines()
    cls = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == "LinkCameras")
    body = cls.body
    i = next(k for k, st in enumerate(body) if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Name)
             and st.targets[0].id == "NAMES")
    names = list(ast.literal_eval(body[i].value))
    doc = body[i + 1].value.value if (i + 1 < len(body) and isinstance(body[i + 1], ast.Expr)) else ""
    if names != ["depth", "head", "eye_left", "eye_right", "phone_rear"]:
        raise SystemExit("LinkCameras.NAMES changed: %r" % names)
    if "no wrist cameras" not in doc:
        raise SystemExit("LinkCameras.NAMES docstring no longer says the simulated robot has no wrist cameras")
    return {"kb.vision.LinkCameras.NAMES": entry("kb_r20", path, body[i].lineno, names, lines[body[i].lineno - 1]),
            "kb.vision.LinkCameras.no_wrist": entry("kb_r20", path, body[i + 1].lineno, doc,
                                                    lines[body[i + 1].lineno - 1])}


def skills_branch_facts(src: Sources) -> dict:
    """Where an omitted pick height fails closed: the R10 delta, not the R9 base (F2, F6).

    R10 replaces every height-or-default with ``eff_h = MAX_HEIGHT if height is None else float(height)``;
    R9 has none of those and its pick docstring says an omitted height only keeps the full stop margin.
    """
    pat = r"eff_h = MAX_HEIGHT if height is None else float\(height\)"
    path = "skills/robot.py"
    r10 = src.text("sk_r10", path)
    r9 = src.text("sk_r9", path)
    hits10 = [line_of(r10, m.start()) for m in re.finditer(pat, r10)]
    hits9 = [line_of(r9, m.start()) for m in re.finditer(pat, r9)]
    if not hits10 or hits9:
        raise SystemExit("fail-closed height rule: R10 has %d, R9 has %d (want >= 1 and 0)" % (len(hits10), len(hits9)))
    s9 = src.text("sk_r9", "mcp_server/server.py")
    if re.search(r"fails? closed", s9):
        raise SystemExit("R9 server.py now mentions failing closed; recheck the F2 branch-delta row")
    # R9: with no height the object-cylinder sweep checks on approach and empty retract are skipped.
    skip = r"if height is None:\n\s+return (?:None|kinematics\.transit_clear\()"
    skips9 = [line_of(r9, m.start()) for m in re.finditer(skip, r9)]
    if not skips9:
        raise SystemExit("R9 no longer skips the object sweep check when height is None; recheck F2/F6")
    out = {"sk10.robot.eff_h_fail_closed": entry("sk_r10", path, hits10, len(hits10), r10.splitlines()[hits10[0] - 1]),
           "sk9.robot.eff_h_fail_closed": {"value": 0, "commit": COMMITS["sk_r9"][0][:8], "path": path, "line": None,
                                           "source": "pattern absent: " + pat.replace("\\", "")},
           "sk9.robot.height_none_skips": entry("sk_r9", path, skips9, len(skips9),
                                                "if height is None: return None (or transit_clear without the "
                                                "object check)")}
    out.update(_skills_gate_presence(src))
    return out


# Gates F6 draws, with where they exist: (key, path, pattern, on R9, on R10). A bool pattern must match exactly once
# where it exists and nowhere where it does not; an int gives the exact number of matches (0 = absent).
SKILL_GATES = [
    ("parked_pick_refusal", "skills/robot.py",
     r'f"cannot pick with the \{side\} arm while it is parked beside an object; "', False, True),
    ("set_parked_call", "skills/robot.py", r'self\.link\.call\("set_parked", \*\*params\)', False, True),
    ("rpc_set_parked", "lowlevel/daemon.py", r"^    def rpc_set_parked\(", False, True),
    ("min_upright_cos", "skills/robot.py", r"^def _min_upright_cos\(", False, True),
    ("sag_unstick_pose", "skills/robot.py", r"^def _sag_unstick_pose\(", False, True),
    ("brake_distance", "skills/robot.py", r"^def _brake_distance\(", False, True),
    ("torso_sag_safe", "skills/robot.py", r"^def _torso_sag_safe\(", True, True),
    ("place_parks", "skills/robot.py",
     r'f"released it at the spot, but the \{side\} arm cannot fold back without hitting it, so it stays "', True, True),
    ("ray_carving", "skills/robot.py", r"^def _has_ray_carved_overhang\(", True, True),
    ("open_and_let_go", "skills/robot.py", r"^    def _open_and_let_go\(self, side: Side\)", True, True),
    # pick: argument gates, plan, execution, lift and weighing (the box lines of F6 panel a)
    ("pick_finite", "skills/robot.py", r"bad = _not_finite\(x=x, y=y, z=z, width=width, ", True, True),
    ("pick_standing", "skills/robot.py", r'"pick works only while standing still\. Call stand first\."', True, True),
    ("pick_hand_full", "skills/robot.py", r"already holds something\. place it, or release the \{side\} hand to drop it",
     True, True),
    ("pick_width_gate", "skills/robot.py",
     r'"the gripper takes objects \{MIN_WIDTH \* 100:\.0f\} to \{MAX_WIDTH \* 100:\.0f\} cm wide"', True, True),
    ("pick_height_gate", "skills/robot.py",
     r'"height must be \{MIN_HEIGHT \* 100:\.0f\} to \{MAX_HEIGHT \* 100:\.0f\} cm when provided"', True, True),
    ("grasp_route", "skills/robot.py", r"verifies every leg \(`tuck -> high -> above ->\s+grasp -> lifted -> carry`\)",
     True, True),
    ("torque_gate", "skills/robot.py", r"abs\(val\) <= 0\.92 \* _HELD_TORQUE_LIMITS\[name\]", True, True),
    ("collision_grid", "skills/robot.py", r"sampled at <= 6 mm spacing", True, True),
    ("hand_up_085", "skills/robot.py", r"_hand_up\(side, cand\)\[2\]\) < 0\.85", 2, 0),
    ("arrival", "skills/robot.py", r"if float\(np\.linalg\.norm\(reached - spot\)\) > GRASP_ARRIVAL:", 2, 2),
    ("jaws_settle", "skills/robot.py", r"the gripper gives no steady reading, so a grip cannot be checked", True, True),
    ("jaw_travel", "skills/robot.py", r"if opened - contact < JAW_MOVED:", True, True),
    ("grip_short", "skills/robot.py", r"if not grip_holds\(contact, GRIP_CLOSED\):", True, True),
    ("squeeze", "skills/robot.py", r"target = max\(GRIP_CLOSED, contact - GRIP_SQUEEZE\)", True, True),
    ("lift_slip", "skills/robot.py", r"it slipped out of the hand during the lift", True, True),
    ("weighed", "skills/robot.py", r"float\(measured\) < MIN_WEIGHED_KG", True, True),
    ("lift_arrival", "skills/robot.py", r"np\.array\(\[x, y, z \+ LIFT\]\)\)\) > GRASP_ARRIVAL", True, True),
    ("cancel_keeps_squeeze", "skills/robot.py",
     r"If cancelled early while still running \(jaw opened < `JAW_MOVED`\), restores the active closing squeeze",
     True, True),
    # place
    ("place_empty", "skills/robot.py", r'"neither hand holds anything"', True, True),
    ("place_standing", "skills/robot.py", r'"place works only while standing still\. Call stand first\."', True, True),
    ("place_retraction", "skills/robot.py", r"post-release empty-retraction pre-check", True, True),
    ("place_not_reached", "skills/robot.py",
     r"the hand did not reach the spot \(something under it may be in the way\)", True, True),
    # walk_to (panel b)
    ("walk_finite", "skills/robot.py", r"bad = _not_finite\(forward=forward, left=left, heading_degrees=heading_degrees\)",
     True, True),
    ("walk_fold", "skills/robot.py",
     r"self\._fold_held_arms\(before\)  # a hand holding something walks with its arm folded to the body", True, True),
    ("walk_parked_refusal", "skills/robot.py",
     r'f"cannot stow \{named\} without hitting an object it is parked beside; ', True, True),
    ("overhead_check", "skills/robot.py", r"overhead = self\._check_overhead\(forward, left\)", True, True),
    ("level_look", "skills/robot.py", r"self\._look_from\(self\.status\(\), LEVEL_TILT, level_pan\(\(ahead, aside\)\)\)",
     True, True),
    ("support_test", "skills/robot.py",
     r"Unified direct work-table support test shared by LEVEL_TILT, confirmation looks, and WATCH_TILT", True, True),
    ("watch_look", "skills/robot.py", r"self\._look_from\(self\.status\(\), WATCH_TILT, watch_pan\(\(forward, left\)\)\)",
     True, True),
    ("per_tick_block", "skills/robot.py", r'f"stopped: something is \{blocked:\.2f\} m \{edge\}"', True, True),
    ("no_floor_reading", "skills/robot.py", r"Raises CameraUnavailable when the floor ahead is out of\s+view or mostly unread",
     True, True),
    ("travel_stop", "skills/robot.py", r"if commanded_travel > distance \+ TRAVEL_MARGIN:", True, True),
    ("behind_stop", "skills/robot.py", r"if along < -DRIFT:", True, True),
    ("jump_stop", "skills/robot.py", r"told\) \+ JUMP:", True, True),
    ("past_stop", "skills/robot.py", r"if not settled and past > DRIFT:", True, True),
    ("off_goal_stop", "skills/robot.py", r"if settled and np\.linalg\.norm\(remaining\) > DRIFT:", True, True),
    ("timeout", "skills/robot.py", r'"timed out before reaching the goal"', True, True),
    ("halt_stands", "skills/robot.py", r"End a walk short of its goal standing still, as a finished one ends", True, True),
    ("walk_stands", "skills/robot.py", r"# R2-5, AR2-7: settle and stand here", True, True),
]


def _skills_gate_presence(src: Sources) -> dict:
    """Which F6 gates are in the R9 base and which only in the R10 delta; fails if that changes."""
    out = {}
    for name, path, pat, on9, on10 in SKILL_GATES:
        lines = {}
        for alias, want in (("sk_r9", on9), ("sk_r10", on10)):
            n_want = int(want) if isinstance(want, bool) else want
            text = src.text(alias, path)
            hits = [line_of(text, m.start()) for m in re.finditer(pat, text, flags=re.M)]
            if len(hits) != n_want:
                raise SystemExit("gate %s: %d matches in %s@%s, want %d" % (name, len(hits), path, alias, n_want))
            lines[alias] = (hits[0] if len(hits) == 1 else hits) if hits else None
        alias = "sk_r10" if on10 else "sk_r9"
        text = src.text(alias, path)
        first = lines[alias] if isinstance(lines[alias], int) else lines[alias][0]
        out["sk.gate." + name] = {
            "value": {"R9": bool(on9), "R10": bool(on10)},
            "commit": "%s, %s" % (COMMITS["sk_r9"][0][:8], COMMITS["sk_r10"][0][:8]),
            "path": path,
            "line": {COMMITS["sk_r9"][0][:8]: lines["sk_r9"], COMMITS["sk_r10"][0][:8]: lines["sk_r10"]},
            "source": text.splitlines()[first - 1].strip(),
        }
    # the R10 uprightness cone: its literals, for the provenance record
    text = src.text("sk_r10", "skills/robot.py")
    f = _func(ast.parse(text), "_min_upright_cos")
    seg = "\n".join(text.splitlines()[f.lineno - 1:f.end_lineno])
    want = ["if height is None or height <= 2.5 * width:", "return 0.70",
            "max_deg = max(10.0, min(19.5, 24.5 - 0.85 * aspect))", "max_deg = max(16.0, min(19.5, 24.5 - 0.60 * aspect))"]
    if not all(w in seg for w in want):
        raise SystemExit("_min_upright_cos changed; recheck the F6 uprightness chip")
    out["sk10.robot.min_upright_cos"] = entry("sk_r10", "skills/robot.py", [f.lineno, f.end_lineno], want,
                                              "def _min_upright_cos(width, height, *, placing=False)")
    return out


def r9_parity(src: Sources) -> dict:
    """Every sk10.* rule re-run on the R9 base: True where the same pattern gives the same value at edfd7ab4.

    F6 draws the R9 base in solid lines and only the R10 delta dash-dot, so each number it prints for a base gate
    must read the same at both commits.
    """
    same, lines = {}, {}
    for rule in RULES:
        key, alias, path, pattern, cast = rule[:5]
        if alias != "sk_r10":
            continue
        want_n = rule[6] if len(rule) > 6 else 1
        text = src.text("sk_r9", path)
        found = list(re.finditer(pattern, text, flags=re.M))
        if len(found) != want_n:
            same[key], lines[key] = False, None
            continue
        r10 = re.search(pattern, src.text("sk_r10", path), flags=re.M)
        same[key] = cast(found[0].group(1)) == cast(r10.group(1))
        lines[key] = line_of(text, found[0].start())
    return {"sk.r9_parity": {"value": same, "commit": COMMITS["sk_r9"][0][:8], "path": "per key (see RULES)",
                             "line": lines, "source": "the sk10.* RULES patterns re-run at the R9 base"}}


# --- TK1Face isolation, dispatch, wire and depth guard (F4) -------------------------------------------------
IOS = "ios/TK1Face/"
HARNESS = "tests/test_audit_20261207_sim_kb_ios.py"
HARNESS_TEST = "test_r21_opus_r20_1_5_ios_json_depth_and_sensors_restart_and_interrupted_harness"
OPS = ["face", "photo", "depth", "pose", "status"]


def _exists(src: Sources, alias: str, path: str) -> bool:
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(src.repo), "cat-file", "-e",
                        "%s:%s" % (COMMITS[alias][0], path)], capture_output=True)
    return r.returncode == 0


def _pin(src: Sources, key, alias, path, pattern, cast=str, expected=None, want_n=1, span=None):
    """One rule as in RULES, optionally limited to the 1-based line range `span` of the file."""
    text = src.text(alias, path)
    lo = 0
    seg = text
    if span is not None:
        starts = [0] + [i + 1 for i, ch in enumerate(text) if ch == "\n"]
        lo = starts[span[0] - 1]
        seg = text[lo:starts[span[1]] if span[1] < len(starts) else len(text)]
    found = list(re.finditer(pattern, seg, flags=re.M))
    if len(found) != want_n:
        raise SystemExit("%s: pattern matched %d times in %s@%s (want %d)" % (key, len(found), path, alias, want_n))
    values = {cast(m.group(1)) for m in found}
    if len(values) != 1:
        raise SystemExit("%s: the %d matches disagree: %r" % (key, want_n, sorted(values)))
    value = cast(found[0].group(1))
    if expected is not None and value != expected:
        raise SystemExit("%s: source says %r, the figures print %r" % (key, value, expected))
    lns = [line_of(text, lo + m.start(1)) for m in found]  # the line holding the captured value
    return entry(alias, path, lns[0] if want_n == 1 else lns, value, text.splitlines()[lns[0] - 1])


def _absent(src: Sources, key, alias, path, pattern):
    if _exists(src, alias, path) and re.search(pattern, src.text(alias, path), flags=re.M):
        raise SystemExit("%s: expected no match in %s@%s" % (key, path, alias))


def _payload(node: ast.AST):
    """Evaluate a test payload built from string literals, + and * by an int, and .encode(...)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes, int)):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult)):
        a, b = _payload(node.left), _payload(node.right)
        return a + b if isinstance(node.op, ast.Add) else a * b
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "encode"
            and not node.keywords):
        return _payload(node.func.value).encode(*[_payload(a) for a in node.args])
    raise SystemExit("not a literal payload: %s" % ast.dump(node))


def _json_depth(s: str) -> int:
    """Deepest {/[ nesting outside JSON strings."""
    depth = deepest = 0
    in_str = esc = False
    for ch in s:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            depth += 1
            deepest = max(deepest, depth)
        elif ch in "}]":
            depth -= 1
    return deepest


def ios_facts(src: Sources) -> dict:
    """TK1Face facts printed by F4, at R20 (a48b3d02) and the R21 delta (96587d73); fails if any moves."""
    out = {}

    def put(key, *a, **k):
        out[key] = _pin(src, key, *a, **k)
        return out[key]

    # build settings: Swift 5 language mode with complete strict-concurrency checking, at both commits
    for alias, tag in (("kb_r20", ""), ("kb_r21", ".r21")):
        put("ios.project.SWIFT_VERSION" + tag, alias, "ios/project.yml", r'^\s+SWIFT_VERSION: "(\d+)"$', str, "5")
        put("ios.project.SWIFT_STRICT_CONCURRENCY" + tag, alias, "ios/project.yml",
            r"^\s+SWIFT_STRICT_CONCURRENCY: (\w+)$", str, "complete")

    # isolation declarations, exactly as written; R21-only types are asserted absent at R20
    decls = [
        ("LineServer", "LineServer.swift", "final class LineServer: @unchecked Sendable", True),
        ("Lines", "Lines.swift", "struct Lines: Sendable", True),
        ("Wire", "Wire.swift", "enum Wire", True),
        ("Pinhole", "Pinhole.swift", "enum Pinhole", True),
        ("RobotLink", "RobotLink.swift", "final class RobotLink: @unchecked Sendable", True),
        ("Sensors", "Sensors.swift", "final class Sensors: NSObject, ARSessionDelegate, @unchecked Sendable", True),
        ("SensorsState", "SensorsState.swift", "struct SensorsState: Sendable", True),
        ("Face", "Face.swift", "@MainActor\n@Observable\nfinal class Face", True),
        ("Expression", "Face.swift", "enum Expression: String, CaseIterable, Sendable", True),
        ("RobotResponder", "RobotProtocol.swift", "struct RobotResponder: Sendable", False),
        ("SensorsController", "SensorsState.swift", "final class SensorsController<Frame>: @unchecked Sendable", False),
    ]
    for name, fname, decl, at_r20 in decls:
        pat = r"^(" + re.escape(decl) + r") \{$"
        flat = decl.replace("\n", " ")
        if at_r20:
            put("ios.decl." + name, "kb_r20", IOS + fname, pat, lambda s: s.replace("\n", " "), flat)
            put("ios.decl.%s.r21" % name, "kb_r21", IOS + fname, pat, lambda s: s.replace("\n", " "), flat)
        else:
            put("ios.decl." + name, "kb_r21", IOS + fname, pat, lambda s: s.replace("\n", " "), flat)
            _absent(src, "ios.decl." + name, "kb_r20", IOS + fname, pat)
    put("ios.RobotLink.start_mainactor", "kb_r20", IOS + "RobotLink.swift", r"^\s+(@MainActor)\n\s+func start\(\) \{$")
    put("ios.RobotLink.r21.start_mainactor", "kb_r21", IOS + "RobotLink.swift", r"^\s+(@MainActor)\n\s+func start\(\) \{$")
    # locks: R20 Sensors holds `lock` (state, latest frame, world) and `photoLock` (JPEG encoding); R21 moves the
    # state behind SensorsController's NSLock and keeps photoLock in Sensors
    lock = r"^\s+(private let lock = NSLock\(\))$"
    put("ios.Sensors.lock", "kb_r20", IOS + "Sensors.swift", lock)
    _absent(src, "ios.Sensors.lock", "kb_r21", IOS + "Sensors.swift", lock)
    put("ios.Sensors.photoLock", "kb_r20", IOS + "Sensors.swift", r"^\s+(private let photoLock = NSLock\(\))$")
    put("ios.Sensors.r21.photoLock", "kb_r21", IOS + "Sensors.swift", r"^\s+(private let photoLock = NSLock\(\))$")
    put("ios.SensorsController.lock", "kb_r21", IOS + "SensorsState.swift", lock)
    _absent(src, "ios.SensorsController.lock", "kb_r20", IOS + "SensorsState.swift", lock)

    # LineServer: identical at both commits; its queues and the behaviours the figure names
    ls = IOS + "LineServer.swift"
    if src.text("kb_r20", ls) != src.text("kb_r21", ls):
        raise SystemExit("LineServer.swift changed between R20 and R21; recheck F4 panel (a)")
    out["ios.LineServer.unchanged"] = entry("kb_r21", ls, None, True, "identical text at %s and %s" % (
        COMMITS["kb_r20"][0][:8], COMMITS["kb_r21"][0][:8]))
    put("ios.queue.server", "kb_r20", ls, r'private let queue = DispatchQueue\(label: "([\w.-]+)", autoreleaseFrequency: \.workItem\)',
        str, "line-server")
    put("ios.queue.connection", "kb_r20", ls,
        r'work: DispatchQueue\(label: "([\w.-]+)", qos: \.userInitiated, autoreleaseFrequency: \.workItem\)', str,
        "line-server.connection")
    put("ios.queue.connection_qos", "kb_r20", ls,
        r'work: DispatchQueue\(label: "line-server\.connection", qos: (\.\w+), autoreleaseFrequency', str, ".userInitiated")
    put("ios.LineServer.oversize_drop", "kb_r20", ls, r"^\s+(self\.drop\(connection\))  // a request past Lines\.requestMax$")
    put("ios.LineServer.one_line", "kb_r20", ls, r"^\s+(let reply = self\.answer\(line\))$")
    put("ios.LineServer.contentProcessed", "kb_r20", ls, r"completion: (\.contentProcessed) \{", str, ".contentProcessed")
    put("ios.LineServer.finalMessage", "kb_r20", ls, r"transmit\(nil, context: (\.finalMessage), isComplete: true", str,
        ".finalMessage")
    put("ios.LineServer.evictStaleIdle", "kb_r20", ls, r"^\s+private func (evictStaleIdle)\(\) -> Bool \{$")
    put("ios.LineServer.evict_when_full", "kb_r20", ls,
        r"^\s+(if clients\.count >= Self\.maxConnections && !evictStaleIdle\(\)) \{$")
    put("ios.LineServer.armSend", "kb_r20", ls, r"^\s+private func (armSend)\(_ connection: NWConnection\) \{$")
    put("ios.LineServer.again", "kb_r20", ls,
        r"queue\.asyncAfter\(deadline: \.now\(\) \+ (retry)\) \{ \[weak self\] in self\?\.listen\(\) \}")

    # dispatch: the op labels, the interrupted gate, the default refusal, at R20 (RobotLink) and R21 (RobotProtocol)
    sites = (("kb_r20", IOS + "RobotLink.swift", r"^    private func answer\(_ line: Data\) -> Data \{$", ""),
             ("kb_r21", IOS + "RobotProtocol.swift", r"^    func answer\(_ line: Data\) -> Data \{$", ".r21"))
    for alias, path, fn, tag in sites:
        text = src.text(alias, path)
        m = re.search(fn, text, flags=re.M)
        start, end = m.start(), text.index("\n    }\n", m.start())
        cases = [(c.group(1), line_of(text, start + c.start()))
                 for c in re.finditer(r'^\s+case "(\w+)":$', text[start:end], flags=re.M)]
        if [c[0] for c in cases] != OPS:
            raise SystemExit("ops at %s: %r" % (alias, cases))
        out["ios.ops" + tag] = entry(alias, path, [c[1] for c in cases], OPS, text.splitlines()[line_of(text, start) - 1])
        span = (line_of(text, start), line_of(text, end))
        put("ios.unknown_op" + tag, alias, path, r'^\s+return refuse\("(unknown op \\\(op\))"\)$', str, r"unknown op \(op)",
            span=span)
        g = put("ios.interrupted_gate" + tag, alias, path,
                r'^\s+if \[("photo", "depth", "pose")\]\.contains\(op\) && (?:sensors\.isInterrupted|isInterrupted\(\)) \{\n'
                r'\s+return refuse\("the camera session is interrupted"\)$', span=span)
        g["value"] = [s.strip('"') for s in g["value"].split(", ")]
        guard = (r"^\s+(guard let request = try\? JSONSerialization\.jsonObject\(with: line\) as\? \[String: Any\] else)"
                 if alias == "kb_r20" else r"^\s+(guard let request = Lines\.parseRequest\(line\) else)")
        put("ios.not_object" + tag, alias, path, guard + r' \{\n\s+return Wire\.line\(\["id": NSNull\(\), "ok": false, '
            r'"reason": "the request is not a JSON object"\], id: NSNull\(\)\)$', span=span)
    _absent(src, "ios.r21.no_parse_in_link", "kb_r21", IOS + "RobotLink.swift", r"JSONSerialization")
    _absent(src, "ios.r21.no_main_in_responder", "kb_r21", IOS + "RobotProtocol.swift", r"DispatchQueue")
    # main-actor hops: main.sync only for the face and the battery level, main.async only for the connected dot
    for alias, tag in (("kb_r20", ""), ("kb_r21", ".r21")):
        path = IOS + "RobotLink.swift"
        text = src.text(alias, path)
        lines = text.splitlines()
        sync = [line_of(text, m.start()) for m in re.finditer(r"DispatchQueue\.main\.sync", text)]
        asyn = [line_of(text, m.start()) for m in re.finditer(r"DispatchQueue\.main\.async", text)]
        if len(sync) != 2 or len(asyn) != 1:
            raise SystemExit("main hops at %s: sync %r async %r" % (alias, sync, asyn))
        face_hop = "\n".join(lines[sync[0] - 1:sync[0] + 4])
        if "face.expression = expression" not in face_hop or "batteryLevel" not in lines[sync[1] - 1] or \
                "face.connected = count > 0" not in lines[asyn[0] - 1]:
            raise SystemExit("main hops at %s moved: recheck F4" % alias)
        out["ios.main_hops" + tag] = entry(alias, path, sync + asyn, {"sync": ["face", "battery"], "async": ["connected"]},
                                           lines[sync[0] - 1])

    # the depth guard (R21 only): byte screen, string-aware counter, parse order, the documented hazard
    ln = IOS + "Lines.swift"
    put("ios.Lines.r21.requestMax", "kb_r21", ln, r"static let requestMax = (64 \* 1024)", str, "64 * 1024")
    put("ios.Lines.r21.stack_kib", "kb_r21", ln, r"overflows a (\d+) KiB GCD worker stack around depth ~\d+ on nested", int, 512)
    put("ios.Lines.r21.overflow_depth", "kb_r21", ln, r"overflows a \d+ KiB GCD worker stack around depth ~(\d+) on nested",
        int, 470)
    put("ios.Lines.r21.withinJSONDepth", "kb_r21", ln,
        r"^\s+static func (withinJSONDepth)\(_ data: Data, maxDepth: Int = jsonMaxDepth\) -> Bool \{$")
    b = put("ios.Lines.r21.byte_screen", "kb_r21", ln, r"^\s+if (byte == 0x00 \|\| byte == 0xFE \|\| byte == 0xFF) \{\n"
            r"\s+return false$")
    b["value"] = re.findall(r"0x[0-9A-F]{2}", b["value"])
    put("ios.Lines.r21.escape", "kb_r21", ln, r"^\s+\} else if (byte == 0x5C) \{")
    put("ios.Lines.r21.depth_limit", "kb_r21", ln, r"^\s+depth \+= 1\n\s+(if depth > maxDepth) \{\n\s+return false$")
    put("ios.Lines.r21.underflow", "kb_r21", ln, r"^\s+case 0x7D, 0x5D:.*\n\s+(if depth == 0) \{\n\s+return false$")
    put("ios.Lines.r21.accept", "kb_r21", ln, r"^\s+return (!inString && depth == 0)$")
    put("ios.Lines.r21.parse_order", "kb_r21", ln, r"^\s+(guard withinJSONDepth\(line, maxDepth: maxDepth\) else \{ return nil \})\n"
        r"\s+return \(try\? JSONSerialization\.jsonObject\(with: line\)\) as\? \[String: Any\]$")
    for path in (ln, IOS + "RobotLink.swift", IOS + "LineServer.swift"):
        _absent(src, "ios.depth_guard_r20", "kb_r20", path, r"withinJSONDepth|jsonMaxDepth")

    # Wire: the two fixed fallbacks and the pre-check (unchanged at R21)
    wire = IOS + "Wire.swift"
    if src.text("kb_r20", wire) != src.text("kb_r21", wire):
        raise SystemExit("Wire.swift changed between R20 and R21; recheck F4")
    put("ios.Wire.nonfinite", "kb_r20", wire, r'"reason": "(the phone\'s reply held a number that is not finite)"\]\)')
    put("ios.Wire.encode_fail", "kb_r20", wire, r'"reason":"(the phone could not encode its reply)"\}"#')
    put("ios.Wire.precheck", "kb_r20", wire, r"^\s+guard (JSONSerialization\.isValidJSONObject\(object\)) else \{ return nil \}$")

    # robot side (skills/phone.py at R20)
    ph = "skills/phone.py"
    put("kb.phone.REPLY_MAX", "kb_r20", ph, r"^REPLY_MAX = (\d+ << \d+)$", str, "16 << 20")
    put("kb.phone.PHOTO_MAX_PIXELS", "kb_r20", ph, r"^PHOTO_MAX_PIXELS = (\d+ \* \d+)$", str, "3840 * 2880")
    put("kb.phone.PHOTO_TIMEOUT", "kb_r20", ph, r"^PHOTO_TIMEOUT = " + NUM + r"$", float, 2.0)
    put("kb.phone.CAPTION_MAX", "kb_r20", ph, r"^CAPTION_MAX = (\d+)$", int, 120)
    put("kb.phone.QUIET", "kb_r20", ph, r"^QUIET = " + NUM + r"$", float, 10.0)
    put("kb.phone.LOCK_WAIT", "kb_r20", ph, r"^LOCK_WAIT = " + NUM + r"$", float, 0.1)
    put("kb.phone.timeout", "kb_r20", ph,
        r'def __init__\(self, host: str = "tk1-face\.local", port: int = PORT, timeout: float = ' + NUM + r"\)", float, 0.5)
    put("kb.phone.one_request", "kb_r20", ph, r"^\s+if not self\._lock\.acquire\((timeout=LOCK_WAIT)\):$")
    put("kb.phone.reason_check", "kb_r20", ph,
        r'^\s+(if not isinstance\(reason, str\) or \(reason not in REASONS and reason != f"unknown op \{op\}"\)):$')
    put("kb.phone.reason_replaced", "kb_r20", ph,
        r'"(the phone refused with a reason the TK1Face app does not send), so it is not shown')
    put("kb.phone.request_line", "kb_r20", ph,
        r'self\._socket\.sendall\(\((json\.dumps\(\{"op": op, "id": request_id, \*\*params\}\) \+ "\\n")\)\.encode\(\)\)')
    put("kb.phone.ids", "kb_r20", ph, r"self\._ids = (itertools\.count\(1\))")
    put("kb.phone.whole_deadline", "kb_r20", ph, r"^\s+# (The timeout is for the whole reply): a peer that sent a byte")
    put("kb.phone.reply_cap", "kb_r20", ph, r"^\s+(if len\(self\._buffer\) > REPLY_MAX):$")
    put("kb.phone.reply_dict", "kb_r20", ph, r"^\s+(if not isinstance\(reply, dict\)):")
    put("kb.phone.strict_id", "kb_r20", ph, r"^\s+(if type\(reply_id\) is not int or reply_id != request_id):")
    put("kb.phone.b64_validate", "kb_r20", ph, r"base64\.b64decode\(raw_\w+, (validate=True)\)", str, "validate=True", 2)
    put("kb.phone.jpeg_header", "kb_r20", ph, r"^\s+(if image\.size != \(intrinsics\.width, intrinsics\.height\)):$")
    put("kb.phone.size_check", "kb_r20", ph, r"^\s+(if width \* height > PHOTO_MAX_PIXELS):$")
    put("kb.phone.stale_skew", "kb_r20", ph, r"^\s+(if age < -FRAME_SKEW):$")
    put("kb.phone.stale_age", "kb_r20", ph, r"^\s+(if age > FRAME_MAX_AGE):$")
    put("kb.phone.no_age", "kb_r20", ph, r'return f"the phone\'s \{what\} (carries no frame age): update the TK1Face app"',
        str, "carries no frame age", 2)
    put("kb.phone.session_pin", "kb_r20", ph, r"^\s+(elif world != self\._world):  # its origin is in the old world$")
    put("kb.phone.no_world", "kb_r20", ph, r"^\s+(if not isinstance\(world, str\) or not world):$")
    text = src.text("kb_r20", ph)
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id == "REASONS")
    reasons = [e.value for e in node.value.args[0].elts]
    if len(reasons) != 7 or len(set(reasons)) != 7:
        raise SystemExit("REASONS: %r" % reasons)
    out["kb.phone.REASONS"] = entry("kb_r20", ph, [node.lineno, node.end_lineno], reasons, "REASONS = frozenset(")

    # every reason the app writes is in REASONS and every REASON is written by the app, at both commits
    lit = r'(?:refuse\(|"reason": ?)"([^"]+)"'
    mirror = {}
    for alias, files in (("kb_r20", ["RobotLink.swift", "Wire.swift"]),
                         ("kb_r21", ["RobotProtocol.swift", "RobotLink.swift", "Wire.swift"])):
        seen = {}
        for fname in files:
            t = src.text(alias, IOS + fname)
            for m in re.finditer(lit, t):
                seen.setdefault(m.group(1), []).append("%s:%d" % (fname, line_of(t, m.start())))
        extra = set(seen) - set(reasons) - {r"unknown op \(op)"}
        missing = set(reasons) - set(seen)
        if extra or missing:
            raise SystemExit("REASONS mirror at %s: extra %r, missing %r" % (alias, sorted(extra), sorted(missing)))
        mirror[COMMITS[alias][0][:8]] = {r: seen[r] for r in reasons}
    out["ios.reasons_mirror"] = {"value": True, "commit": "%s, %s" % (COMMITS["kb_r20"][0][:8], COMMITS["kb_r21"][0][:8]),
                                 "path": IOS + "{RobotLink,RobotProtocol,Wire}.swift", "line": mirror,
                                 "source": "refuse(...) and \"reason\" literals == skills/phone.py REASONS + unknown op"}

    # the R21 harness test: the payloads it sends, what it expects, and that it is absent at R20
    text = src.text("kb_r21", HARNESS)
    if HARNESS_TEST in src.text("kb_r20", HARNESS):
        raise SystemExit("the R21 harness test is already at R20")
    f = _func(ast.parse(text), HARNESS_TEST)
    if not any(isinstance(d, ast.Attribute) and d.attr == "slow" for d in f.decorator_list):
        raise SystemExit("harness test is no longer marked slow")
    span = (f.lineno, f.end_lineno)
    out["ios.harness.test"] = entry("kb_r21", HARNESS, [f.lineno, f.end_lineno], HARNESS_TEST,
                                    text.splitlines()[f.lineno - 1])
    put("ios.harness.opt", "kb_r21", HARNESS, r'^\s+"(-O)",$', span=span)
    put("ios.harness.strict", "kb_r21", HARNESS, r'^\s+"(-strict-concurrency=complete)",$', span=span)
    put("ios.harness.gcd_queue", "kb_r21", HARNESS, r'^// Direct verification on the exact \.userInitiated per-connection '
        r'GCD queue configuration \((512 KiB) stack\)\nlet gcdQueue = DispatchQueue\(label: "line-server\.connection", '
        r'qos: \.userInitiated', span=span)
    put("ios.harness.sigbus", "kb_r21", HARNESS, r"^\s+# 1\. 600-deep nested JSON object \(~3\.6 KiB, previously (SIGBUS rc=\d+) "
        r"on 512 KiB GCD stack\)$", str, "SIGBUS rc=138", span=span)
    want = {"deep_obj_600": ("refused", 1), "deep_arr_600": ("refused", 2), "deep_obj_9": ("refused", 3),
            "utf16_payload": ("refused", 4), "depth_8": ("accepted", 5), "tricky_caption": ("accepted", 6)}
    cases = []
    for n in ast.walk(f):
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in want:
            name = n.targets[0].id
            v = n.value
            inner = _payload(v.func.value) if isinstance(v, ast.Call) else _payload(v)
            data = _payload(v)
            raw = data if isinstance(data, bytes) else data.encode()
            cases.append({"name": name, "line": n.lineno, "outcome": want[name][0], "id": want[name][1],
                          "bytes": len(raw), "depth": _json_depth(inner), "nul_bytes": raw.count(0),
                          "open_braces": inner.count("{")})
    cases.sort(key=lambda c: c["line"])
    if [c["name"] for c in cases] != list(want):
        raise SystemExit("harness cases: %r" % [c["name"] for c in cases])
    put("ios.harness.refused", "kb_r21", HARNESS, r'^\s+assert r[1-4] == \{"id": None, "ok": False, "reason": '
        r'"(the request is not a JSON object)"\}, r[1-4]$', str, "the request is not a JSON object", 4, span=span)
    put("ios.harness.depth_8_ok", "kb_r21", HARNESS, r'^\s+(assert r5\["ok"\] is True and r5\["id"\] == 5), r5$', span=span)
    put("ios.harness.caption_ok", "kb_r21", HARNESS, r'^\s+(assert r6 == \{"id": 6, "ok": True\}), r6$', span=span)
    put("ios.harness.same_conn", "kb_r21", HARNESS, r"^\s+r7 = json\.loads\(_rpc\(conn, b'(\{\"op\":\"pose\",\"id\":7\})'\)\)$",
        span=span)
    put("ios.harness.interrupted", "kb_r21", HARNESS, r'^\s+assert ri == \{"id": op_idx, "ok": False, "reason": '
        r'"(the camera session is interrupted)"\}, ri$', span=span)
    put("ios.harness.new_conn", "kb_r21", HARNESS, r"^\s+r12 = json\.loads\(_rpc\(fresh, b'(\{\"op\":\"status\",\"id\":12\})'\)\)$",
        span=span)
    put("ios.harness.alive", "kb_r21", HARNESS, r"^\s+fresh\.close\(\)\n        (assert app\.poll\(\) is None)$", span=span)
    # how it is built and run: host swiftc (Xcode), real TK1Face sources, loopback TCP; never an iPhone
    put("ios.harness.xcrun", "kb_r21", HARNESS, r'^\s+(pytest\.skip\("needs Xcode\'s swiftc"\))$', span=span)
    put("ios.harness.werror", "kb_r21", HARNESS, r'^\s+"(-warnings-as-errors)",$', span=span)
    put("ios.harness.swift5", "kb_r21", HARNESS, r'^\s+"-swift-version",\n\s+"(5)",$', str, "5", span=span)
    put("ios.harness.loopback", "kb_r21", HARNESS, r"^parameters\.requiredInterfaceType = (\.loopback)$", span=span)
    lo, hi = span
    body = "\n".join(text.splitlines()[lo - 1:hi])
    compiled = re.findall(r'^\s+str\(ios / "(\w+\.swift)"\),$', body, flags=re.M)
    if compiled != ["LineServer.swift", "Lines.swift", "Wire.swift", "Face.swift", "RobotProtocol.swift",
                    "SensorsState.swift"]:
        raise SystemExit("harness compiles %r" % compiled)
    out["ios.harness.sources"] = entry("kb_r21", HARNESS, [lo, hi], compiled,
                                       "str(ios / ...) arguments to xcrun swiftc")
    out["ios.harness.cases"] = entry("kb_r21", HARNESS, [c["line"] for c in cases], cases,
                                     "payloads evaluated from the test's string expressions (ast)")
    return out


# --- task validity (F8) ------------------------------------------------------------------------------------
def validity_facts(src: Sources) -> dict:
    """The `validate` rule, the two control agents, seer's documented count and the test pin, at R20 (F8)."""
    out = {}

    def put(key, *a, **k):
        out[key] = _pin(src, key, *a, **k)
        return out[key]

    main = "kinebench/__main__.py"
    put("kb.validate.rule", "kb_r20", main,
        r'^\s+(fine = \(not _is_errored\(oracle\)\) and \(not _is_errored\(null\)\) and oracle\["success"\] and not '
        r'null\["success"\])$')
    put("kb.validate.seeds_default", "kb_r20", main, r'validate\.add_argument\("--seeds", type=int, default=(\d+)\)', int, 3)
    put("kb.validate.seed_loop", "kb_r20", main, r"^\s+(for seed in range\(args\.seeds\)):$")
    put("kb.validate.oracle_call", "kb_r20", main, r"^\s+oracle = (run_one\(agents\.OracleAgent\(\), task_id, seed\))$")
    put("kb.validate.null_call", "kb_r20", main, r"^\s+null = (run_one\(agents\.NullAgent\(\), task_id, seed\))$")
    put("kb.validate.marks", "kb_r20", main, r"f\"\{('ok  ' if fine else 'BAD ')\} \{task_id:14\} seed \{seed\}")
    put("kb.validate.exit", "kb_r20", main, r"^\s+(return 1 if bad else 0)$")
    put("kb.validate.is_errored", "kb_r20", main, r'^\s+(return record\.get\("error"\) is not None)$')
    # the control agents (agents.py): null finishes at once with an empty answer; oracle runs the task's own oracle
    ag = "kinebench/agents.py"
    tree = ast.parse(src.text("kb_r20", ag))
    for cls, key, pat in (("NullAgent", "kb.agents.null_run", r'^\s+(episode\.call\("finish", \{"answer": ""\}\))$'),
                          ("OracleAgent", "kb.agents.oracle_run", r"^\s+(episode\.task\.oracle\(episode\))$")):
        f = _func(tree, "run", cls)
        put(key, "kb_r20", ag, pat, span=(f.lineno, f.end_lineno))
    for name in ("null", "oracle", "seer"):
        put("kb.agents.name." + name, "kb_r20", ag, r'^\s+name = "(%s)"$' % name, str, name)
    put("kb.agents.seer_scope", "kb_r20", ag, r"(It handles pick-named; on other tasks it gives up)\.")
    # how the module docstring and SeeingAgent describe the three agents
    put("kb.agents.oracle_doc", "kb_r20", ag,
        r"^`oracle` (reads the scene's ground truth and solves the task through the same tools), an upper bound")
    put("kb.agents.null_doc", "kb_r20", ag, r"`null` (does nothing), the floor\.")
    put("kb.agents.seer_doc", "kb_r20", ag,
        r'^\s+"""(A scripted baseline with no privileged knowledge): it sees its way to the object')
    # seer's tools in order of first use, and how often it calls locate
    seer = _func(tree, "run", "SeeingAgent")
    tools = []
    for n in sorted((n for n in ast.walk(seer) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                     and n.func.attr == "call" and isinstance(n.func.value, ast.Name) and n.func.value.id == "episode"),
                    key=lambda n: (n.lineno, n.col_offset)):
        if n.args[0].value not in tools:
            tools.append(n.args[0].value)
    locates = sum(1 for n in ast.walk(seer)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "locate")
    if tools != ["finish", "stand", "point_head", "look", "locate", "pick"] or locates != 5:
        raise SystemExit("SeeingAgent.run changed: tools %r, %d locate calls" % (tools, locates))
    out["kb.agents.seer_tools"] = entry("kb_r20", ag, [seer.lineno, seer.end_lineno], tools,
                                        "episode.call(<tool>, ...) in SeeingAgent.run, in order of first use")
    out["kb.agents.seer_locate_calls"] = entry("kb_r20", ag, [seer.lineno, seer.end_lineno], locates,
                                               "calls of the inner locate(u, v) in SeeingAgent.run")
    # what the record holds per episode (Episode.record)
    ep = "kinebench/episode.py"
    rec = _func(ast.parse(src.text("kb_r20", ep)), "record", "Episode")
    span = (rec.lineno, rec.end_lineno)
    for field, rhs in (("success", r"score\.success"), ("score", r"score\.score"), ("tool_calls", r"len\(self\.calls\)"),
                       ("robot_seconds", r"_safe_round\(self\.episode_time, 2\)")):
        put("kb.episode.record." + field, "kb_r20", ep, r'^\s+"(%s)": %s,$' % (field, rhs), str, field, span=span)
    # repository documentation (T2)
    doc = "docs/kinebench.md"
    put("kb.docs.validate_comment", "kb_r20", doc, r"kinebench validate\s+# (oracle passes and null fails, on every task)$")
    put("kb.docs.seer_3_of_6", "kb_r20", doc, r"(3 of 6) `pick-named` scenes, which shows the tools are enough", str, "3 of 6")
    put("kb.docs.grip_same", "kb_r20", doc,
        r"the oracle\s+and null agents scored the same on seeds (0 to 19) of the four grip tasks", str, "0 to 19")
    put("kb.docs.seer_same", "kb_r20", doc, r"and `seer` on seeds (0 to 7) of `pick-named`", str, "0 to 7")
    put("kb.docs.floor_ceiling", "kb_r20", doc,
        r"^\| `null`, `oracle` \| Nothing\. (The floor and the ceiling: does nothing, and solves each task from the true "
        r"positions) \|$")
    put("kb.docs.seer_desc", "kb_r20", doc,
        r"^\| `seer` \| Nothing\. (A scripted baseline that knows only the instruction: tilts the head, finds the object "
        r"by colour, `locate`s it and picks)\. 3 of 6 ")
    # the planned seer rerun is a valid command line at R20: run --agent seer --tasks pick-named --seeds 6
    put("kb.cli.make_names", "kb_r20", ag, r'^\s+if spec in (\("null", "oracle", "seer"\)):$')
    put("kb.cli.run_tasks_help", "kb_r20", main,
        r'go\.add_argument\("--tasks", default="all", help="(comma-separated task ids, or all)"\)')
    put("kb.cli.run_seeds", "kb_r20", main, r"^\s+path = run\(agent, task_ids, (list\(range\(args\.seeds\)\)), args\.out\)$")
    # the parametrized test: oracle passes and null fails on every task, at one seed; the file is marked slow
    tp = "tests/test_kinebench.py"
    test = "test_the_oracle_solves_the_task_and_doing_nothing_does_not"
    f = _func(ast.parse(src.text("kb_r20", tp)), test)
    span = (f.lineno - 1, f.end_lineno)
    put("kb.tests.oracle_null_param", "kb_r20", tp, r'^(@pytest\.mark\.parametrize\("task_id", list\(TASKS\)\))\ndef ' + test,
        span=span)
    put("kb.tests.oracle_null_seed", "kb_r20", tp, r"^\s+episode = Episode\(TASKS\[task_id\], seed=(\d+)\)$", int, 3, span=span)
    put("kb.tests.oracle_null_assert", "kb_r20", tp, r'^\s+(assert score\.success is should_pass), f"\{agent\.name\}: ',
        span=span)
    put("kb.tests.slow", "kb_r20", tp, r"^pytestmark = pytest\.mark\.(slow)$", str, "slow")
    return out


# --- storyboard (F1) ---------------------------------------------------------------------------------------
def storyboard_facts(src: Sources) -> dict:
    """Body modes, instruction templates, object kinds and the sampling rules the storyboard prints, at R20 (F1)."""
    out = {}

    def put(key, *a, **k):
        out[key] = _pin(src, key, *a, **k)
        return out[key]

    path = "kinebench/tasks.py"
    text = src.text("kb_r20", path)
    tree = ast.parse(text)
    lines = text.splitlines()
    calls = sorted((n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                    and n.func.id == "Task" and len(n.args) >= 5 and isinstance(n.args[0], ast.Constant)),
                   key=lambda n: n.lineno)
    bodies, instructions, truths = {}, {}, {}
    for call in calls:
        task_id, setup_fn = call.args[0].value, call.args[2].id
        f = _func(tree, setup_fn)
        rets = [n.value for n in ast.walk(f) if isinstance(n, ast.Return) and isinstance(n.value, ast.Call)
                and isinstance(n.value.func, ast.Name) and n.value.func.id == "Setup"]
        if len(rets) != 1 or not isinstance(rets[0].args[1], ast.Name):
            raise SystemExit("%s: expected one return Setup(instruction, BODY, ...)" % setup_fn)
        instr, body = rets[0].args[0], rets[0].args[1]
        bodies[task_id] = {"body": body.id, "line": body.lineno, "setup": setup_fn}
        instructions[task_id] = {"template": ast.get_source_segment(text, instr), "line": instr.lineno,
                                 "setup": setup_fn}
        # the ground truth each scorer reads: the keys of Setup's fourth argument (a dict literal)
        truth = rets[0].args[3] if len(rets[0].args) > 3 else None
        if not isinstance(truth, ast.Dict) or not all(isinstance(k, ast.Constant) for k in truth.keys):
            raise SystemExit("%s: expected a dict literal as the truth argument of Setup(...)" % setup_fn)
        truths[task_id] = {"keys": [k.value for k in truth.keys], "line": truth.lineno, "setup": setup_fn}
    if [b["body"] for b in bodies.values()] != ["STAND"] * 5 + ["LEGS"] * 2:
        raise SystemExit("task bodies changed: %r" % {k: v["body"] for k, v in bodies.items()})
    out["kb.tasks.bodies"] = entry("kb_r20", path, [b["line"] for b in bodies.values()], bodies,
                                   "second argument of each setup's return Setup(...)")
    out["kb.tasks.instructions"] = entry("kb_r20", path, [v["line"] for v in instructions.values()], instructions,
                                         "first argument of each setup's return Setup(...)")
    out["kb.tasks.truth_keys"] = entry("kb_r20", path, [v["line"] for v in truths.values()], truths,
                                       "keys of the truth dict, the fourth argument of each setup's return Setup(...)")
    # object kinds, colours, item mass, pad size and the sampling rules
    kinds = {}
    for node in tree.body:
        if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name) and node.value.func.id == "Kind"):
            name, shape, size, width = (ast.literal_eval(a) for a in node.value.args)
            kinds[name] = {"shape": shape, "size": list(size), "width": width, "line": node.lineno}
    if list(kinds) != ["block", "bottle", "can"]:
        raise SystemExit("KINDS changed: %r" % list(kinds))
    out["kb.tasks.KINDS"] = entry("kb_r20", path, [k["line"] for k in kinds.values()], kinds,
                                  "Kind(name, shape, size, width) for BLOCK, BOTTLE, CAN")
    put("kb.tasks.KINDS_order", "kb_r20", path, r"^KINDS = (\(BLOCK, BOTTLE, CAN\))$")
    put("kb.tasks.Kind.width_doc", "kb_r20", path, r'^\s+"""(Width across the gripper jaws, metres)\."""$')
    put("kb.tasks.Kind.half_height", "kb_r20", path, r"^\s+(return self\.size\[-1\])$")
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id == "COLOURS")
    colours = {k: list(v) for k, v in ast.literal_eval(node.value).items()}
    if list(colours) != ["red", "green", "blue", "yellow", "purple"]:
        raise SystemExit("COLOURS changed: %r" % list(colours))
    out["kb.tasks.COLOURS"] = entry("kb_r20", path, [node.lineno, node.end_lineno], colours, "COLOURS = {")
    put("kb.tasks.item_mass", "kb_r20", path,
        r"return Prop\(self\.name, self\.kind\.shape, self\.kind\.size, centre, " + NUM + r", COLOURS\[self\.colour\]\)",
        float, 0.15)
    put("kb.tasks.Pad.thickness", "kb_r20", path, r"^\s+thickness: float = " + NUM + r"$", float, 0.004)
    region = put("kb.tasks.REGION", "kb_r20", path, r"^REGION = (\(\([\d.]+, [\d.]+\), \([\d.]+, [\d.]+\)\))$",
                 ast.literal_eval, ((0.17, 0.33), (0.02, 0.25)))
    region["value"] = [list(t) for t in region["value"]]
    put("kb.tasks.REGION_doc", "kb_r20", path,
        r'^"""(Where objects go on the table: x ahead of the robot and \|y\| to either side, metres)\."""$')
    put("kb.tasks.SPACING", "kb_r20", path, r"^SPACING = " + NUM + r"$", float, 0.07)
    put("kb.tasks.spot_rule", "kb_r20", path, r"if all\((math\.dist\(\(x, y\), other\) > SPACING) for other in taken\)")
    put("kb.tasks.spot_grid", "kb_r20", path, r'"""A free spot on one side of the table, (on a 1 cm grid), at least SPACING')
    put("kb.tasks.spot_round", "kb_r20", path, r"x = (round\(float\(rng\.uniform\(\*REGION\[0\]\)\), 2\))$")
    put("kb.tasks.walk_range", "kb_r20", path, r"distance, bearing = float\(rng\.uniform\((1\.2, 1\.7)\)\)", str, "1.2, 1.7")
    # the work table of the five STAND tasks (the TABLE prop): x-y half-extents and centre, for the key's schematic
    table_head = r'^TABLE = Prop\(\n\s+"table",\n\s+"box",\n'
    put("kb.tasks.TABLE_half_xy", "kb_r20", path, table_head + r'\s+\((0\.2, 0\.35), TABLE_TOP / 2\),$',
        str, "0.2, 0.35")
    put("kb.tasks.TABLE_centre_xy", "kb_r20", path,
        table_head + r'\s+\(0\.2, 0\.35, TABLE_TOP / 2\),\n\s+\((0\.35, 0\.0), TABLE_TOP / 2\),$', str, "0.35, 0.0")
    put("kb.tasks.TABLE_doc", "kb_r20", path, r'^"""(A low table 0\.15 m in front of the robot)\. ')
    # body modes (spec/robot.py)
    sp = "spec/robot.py"
    put("kb.spec.STAND", "kb_r20", sp, r'^(STAND = Body\("stand", \(\), floating=False, base_height=DIMENSIONS\.working_height\))$')
    put("kb.spec.STAND_doc", "kb_r20", sp, r'^"""(The top module alone on a pedestal stand, at the height it stands on its legs)\."""$')
    put("kb.spec.LEGS", "kb_r20", sp, r'^(LEGS = Body\("legs", LEG_JOINTS, floating=True, base_height=DIMENSIONS\.hip_height\))$')
    put("kb.spec.floating_doc", "kb_r20", sp, r'^\s+"""(False when the lower module is fixed to the world)\."""$')
    # what look returns (mcp_server/server.py)
    sv = "mcp_server/server.py"
    put("kb.server.look_default", "kb_r20", sv, r'^def look\(camera: str = "(depth)"\) -> Image:$', str, "depth")
    put("kb.server.look_doc", "kb_r20", sv, r"A photo from 'depth' \((the depth camera's colour view, the default)\)")
    put("kb.server.look_size", "kb_r20", sv, r"refer to the 'depth' photo only, (640 wide by 480 high), origin at top left",
        str, "640 wide by 480 high")
    put("kb.server.look_jpeg", "kb_r20", sv, r'Pil\.fromarray\(frame\)\.save\(buffer, format="(JPEG)", quality=85\)', str, "JPEG")
    put("kb.server.point_head_tilt", "kb_r20", sv, r"(Tilt down to see a table in front of the robot)\.")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--robot-repo", default=os.environ.get("TK1_ROBOT_REPO"),
                    help="path to the tk1 robot git repository (or set TK1_ROBOT_REPO)")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    if not a.robot_repo:
        ap.error("--robot-repo (or TK1_ROBOT_REPO) is required")
    repo = Path(a.robot_repo).expanduser().resolve()
    src = Sources(repo)
    consts = {}
    consts.update(run_rules(src))
    consts.update(episode_facts(src))
    consts.update(mcp_facts(src))
    consts.update(server_facts(src))
    consts.update(task_facts(src))
    consts.update(vision_facts(src))
    consts.update(skills_branch_facts(src))
    consts.update(r9_parity(src))
    consts.update(ios_facts(src))
    consts.update(validity_facts(src))
    consts.update(storyboard_facts(src))
    doc = {
        "generated_by": "figures/extract_p08_constants.py",
        "generated_at": _dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "commits": {k: {"sha": v[0], "label": v[1], "date": commit_date(repo, v[0])} for k, v in COMMITS.items()},
        "constants": dict(sorted(consts.items())),
    }
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print("wrote %s: %d constants from %d commits" % (out.name, len(consts), len(COMMITS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
