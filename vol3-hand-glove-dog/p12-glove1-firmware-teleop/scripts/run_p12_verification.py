#!/usr/bin/env python3
"""Deterministic software verification runner for Paper 12 (tk2026p12).

Reproduces every quantitative verification claim in Paper 12 directly from the
pinned source repositories without modifying either repository:
  - glove1 primary pin: be72db4cc21017556b0714bbaae9595c34f93506
  - hand1 cross-repo pin: 336cc7415d90bf4454b6909c5ca8171a7477fef7

Usage (from the Paper 12 directory):
  PYTHONDONTWRITEBYTECODE=1 python -B scripts/run_p12_verification.py \\
      --glove1-repo ../../../glove1 --hand1-repo ../../../tkhand
"""

from __future__ import annotations

import argparse
import collections
import concurrent.futures
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import numpy as np

GLOVE1_PIN = "be72db4cc21017556b0714bbaae9595c34f93506"
HAND1_PIN = "336cc7415d90bf4454b6909c5ca8171a7477fef7"
OPT_LEVELS = ("-O0", "-O1", "-O2", "-O3", "-Os")
BASE_CXXFLAGS = (
    "-std=c++17",
    "-ffp-contract=off",
    "-Wall",
    "-Wextra",
    "-Werror",
    "-fsanitize=address,undefined",
    "-fno-sanitize-recover=all",
)


def _archive_commit(repo: Path, commit: str, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    p1 = subprocess.Popen(
        ["git", "-C", str(repo), "archive", commit],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    p2 = subprocess.Popen(
        ["tar", "-x", "-C", str(dst)],
        stdin=p1.stdout,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert p1.stdout is not None
    p1.stdout.close()
    _, err2 = p2.communicate()
    _, err1 = p1.communicate()
    if p1.returncode != 0 or p2.returncode != 0:
        raise RuntimeError(f"git archive {commit} failed: {err1.decode()} {err2.decode()}")


def _compile_cpp(sources: list[Path], out: Path, opt: str, includes: list[Path] | None = None) -> None:
    cmd = ["clang++", opt, *BASE_CXXFLAGS]
    for inc in includes or []:
        cmd += ["-I", str(inc)]
    cmd += [str(s) for s in sources] + ["-o", str(out)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or res.stderr.strip():
        raise RuntimeError(f"compile failed ({opt} {out.name}):\n{res.stdout}\n{res.stderr}")


def _classify_reply(reply: str) -> str:
    if reply.startswith("S "):
        parts = reply.split()
        if len(parts) >= 4 and parts[2] == "1" and parts[3] == "1":
            return "S en=1 fresh=1"
        return "S (disabled or stale)"
    if reply == "OK":
        return "OK (X release)"
    if reply.startswith("OK glove1 "):
        return "OK V (version/resync)"
    if reply.startswith("OK en="):
        return "OK Q (status)"
    if reply.startswith("OK index_abd="):
        return "OK L (limits)"
    if reply.startswith("OK "):
        return "OK Z (home counts)"
    if reply == "BEGIN ok":
        return "BEGIN ok"
    if reply == "BEGIN fault":
        return "BEGIN fault"
    if reply == "ERR line too long":
        return "ERR line too long"
    if reply == "ERR bad byte in line":
        return "ERR bad byte in line"
    if reply == "ERR unknown command":
        return "ERR unknown command"
    if reply == "ERR need 13 numbers":
        return "ERR need 13 numbers"
    if reply.startswith("ERR home must be 13"):
        return "ERR home must be 13..."
    if reply == "ERR home: servo bus down":
        return "ERR home: servo bus down"
    if reply.startswith("ERR release the joints"):
        return "ERR release the joints..."
    if reply.startswith("ERR disabled: "):
        return reply
    if reply.startswith("ERR fault:"):
        return "ERR fault: ..."
    if reply.startswith("ERR bus:"):
        return "ERR bus: ..."
    return f"OTHER: {reply[:32]}"


# ---------------------------------------------------------------------------
# Multi-session C++ differential runner (unmodified controller.cpp + fake_bus.hpp)
# ---------------------------------------------------------------------------
BATCH_REPLAY_CPP = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <memory>
#include <string>
#include "fake_bus.hpp"

static void dump_truth(const FakeBus &bus) {
  printf("TRUTH refused=%d max_goal=%d", bus.refused, bus.max_goal);
  for (int j = 0; j < NUM_JOINTS; ++j) {
    printf(" %u:%d:%d", (unsigned)bus.servo[j].torque, (int)bus.servo[j].goal,
           bus.servo[j].tripped ? 1 : 0);
  }
  printf("\n");
}

int main() {
  std::unique_ptr<FakeBus> bus;
  std::unique_ptr<glove1::Controller> c;
  uint32_t now = 0;
  char reply[1024];

  std::string raw;
  int ch = 0;
  while (true) {
    raw.clear();
    bool got_any = false;
    while ((ch = fgetc(stdin)) != EOF) {
      got_any = true;
      if (ch == '\n') break;
      raw.push_back((char)ch);
    }
    if (!got_any && ch == EOF) break;

    if (raw == "===SESSION===") {
      bus.reset();
      c.reset();
      now = 0;
      printf("===SESSION===\n");
      continue;
    }
    if (!c) {
      if (raw.rfind("# start ", 0) == 0) {
        now = (uint32_t)strtoul(raw.c_str() + 8, nullptr, 10);
        continue;
      }
      bus = std::make_unique<FakeBus>();
      c = std::make_unique<glove1::Controller>(*bus, raw == "# execution");
      printf("%s\n", c->begin(now) ? "BEGIN ok" : "BEGIN fault");
      if (!raw.empty() && raw[0] == '#') continue;
    }
    if (raw == "# begin") {
      printf("%s\n", c->begin(now) ? "BEGIN ok" : "BEGIN fault");
    } else if (raw == "# truth") {
      dump_truth(*bus);
    } else if (raw.rfind("# feed ", 0) == 0) {
      // Hex-encoded raw line fed byte-by-byte through Controller::feed() including NUL/overlong.
      const char *hex = raw.c_str() + 7;
      size_t n = strlen(hex);
      bool done = false;
      for (size_t i = 0; i + 1 < n; i += 2) {
        char tmp[3] = {hex[i], hex[i + 1], 0};
        char byte = (char)strtoul(tmp, nullptr, 16);
        if (c->feed(byte, now, reply, sizeof reply)) {
          printf("%s\n", reply);
          done = true;
        }
      }
      if (!done && c->feed('\n', now, reply, sizeof reply)) {
        printf("%s\n", reply);
      }
    } else if (raw.rfind("# fault ", 0) == 0) {
      char kind[32] = {};
      int a = 0, b = 0;
      int cnt = sscanf(raw.c_str() + 8, "%31s %d %d", kind, &a, &b);
      if (cnt >= 2) {
        if (!strcmp(kind, "dead")) {
          bus->dead = a;
        } else if (!strcmp(kind, "deaf")) {
          bus->deaf = a;
          bus->deaf_writes = (cnt >= 3) ? b : 0;
        } else if (!strcmp(kind, "fail_frames")) {
          bus->fail_frames = a;
        } else if (!strcmp(kind, "fail_reads")) {
          bus->fail_reads = a;
        } else if (!strcmp(kind, "fail_writes")) {
          bus->fail_writes = a;
        } else if (!strcmp(kind, "hw_error")) {
          if (a >= 0 && a < NUM_JOINTS) bus->servo[a].hw_error = (uint32_t)((cnt >= 3) ? b : 1);
        } else if (!strcmp(kind, "fail_enable_at")) {
          bus->fail_enable_at = a;
        }
      }
    } else if (!raw.empty() && raw[0] == '@') {
      for (long left = atol(raw.c_str() + 1); left > 0; left -= CONTROL_PERIOD_MS) {
        now += CONTROL_PERIOD_MS;
        bus->advance(CONTROL_PERIOD_MS);
        c->tick(now);
      }
    } else if (!raw.empty() && raw[0] == '!') {
      int j = 0, counts = 0;
      if (sscanf(raw.c_str() + 1, "%d %d", &j, &counts) == 2 && j >= 0 && j < NUM_JOINTS) {
        bus->servo[j].position = counts;
      }
    } else if (!raw.empty() && raw[0] == '~') {
      bus->power = atoi(raw.c_str() + 1) != 0;
    } else {
      c->handle(raw.c_str(), now, reply, sizeof reply);
      printf("%s\n", reply);
    }
  }
  return 0;
}
"""


# ---------------------------------------------------------------------------
# Framing & Transport Fuzz C++ Driver (unmodified serial_tx.hpp + dxl2.h)
# ---------------------------------------------------------------------------
FRAMING_FUZZ_CPP = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <string>
#include <vector>
#include "firmware/src/dxl2.h"
#include "firmware/src/serial_tx.hpp"

struct Rng {
  uint64_t s;
  explicit Rng(uint64_t seed) : s(seed ? seed : 1) {}
  uint32_t next() {
    s ^= s >> 12;
    s ^= s << 25;
    s ^= s >> 27;
    return (uint32_t)((s * 0x2545F4914F6CDD1DULL) >> 32);
  }
  uint32_t range(uint32_t n) { return next() % n; }
};

struct FuzzSink {
  int avail = 63;
  bool return_err = false;
  std::vector<uint8_t> stream;
  int availableForWrite() const { return avail; }
  size_t write(const uint8_t *buf, size_t len) {
    if (return_err) return (size_t)(uint32_t)-1;
    size_t n = len;
    if ((int)n > avail) n = (size_t)(avail > 0 ? avail : 0);
    stream.insert(stream.end(), buf, buf + n);
    return n;
  }
};

struct MockPort {
  std::vector<uint8_t> rx;
  size_t pos = 0;
  int available() const { return pos < rx.size() ? (int)(rx.size() - pos) : 0; }
  int read() { return pos < rx.size() ? (int)rx[pos++] : -1; }
  void write(const uint8_t *, size_t) {}
  void flush() {}
};

struct MockClock {
  uint32_t us = 0;
  uint32_t micros() {
    us += 10;
    return us;
  }
};

static std::vector<uint8_t> build_status(uint8_t id, uint8_t err, const std::vector<uint8_t> &payload) {
  std::vector<uint8_t> params;
  params.push_back(err);
  params.insert(params.end(), payload.begin(), payload.end());
  uint8_t out[300];
  size_t n = dxl2::build_packet(id, dxl2::INST_STATUS, params.data(), params.size(), out, sizeof out);
  return std::vector<uint8_t>(out, out + n);
}

int main() {
  // Part A: 10,000 ReplyTx operations (mix of send_line and pump across stalls/wraparound).
  Rng rng(20261209ULL);
  glove1::ReplyTx tx;
  FuzzSink sink;
  uint32_t now = 0xFFFFFF80u;  // exercises uint32_t wraparound
  uint64_t seq = 1;
  uint64_t lines_queued = 0;
  uint64_t op_send = 0;
  uint64_t op_pump = 0;
  std::vector<std::string> valid_lines;
  const int TX_OPS = 10000;

  for (int op = 0; op < TX_OPS; ++op) {
    now += rng.range(16);
    if (rng.range(10) < 3) {
      // Queue a distinct traceable reply line (length 16..480)
      uint32_t pad_len = rng.range(420);
      std::string msg = "S " + std::to_string(seq) + " 1 1 ";
      msg.append(pad_len, (char)('A' + (seq % 26)));
      msg += " #" + std::to_string(seq);
      valid_lines.push_back(msg);
      tx.send_line(msg.c_str(), now);
      ++lines_queued;
      ++op_send;
      ++seq;
    } else {
      uint32_t mode = rng.range(10);
      if (mode < 4) {
        sink.avail = 0;  // stalled endpoint
        sink.return_err = false;
        now += rng.range(40);
      } else if (mode == 4) {
        sink.avail = 63;
        sink.return_err = true;  // CDC reset (uint32_t)-1 sentinel
      } else {
        sink.avail = 1 + (int)rng.range(63);
        sink.return_err = false;
      }
      tx.pump(sink, now);
      ++op_pump;
    }
  }
  // Drain remaining buffered lines cleanly at the end so every queued line is accounted for.
  sink.avail = 63;
  sink.return_err = false;
  for (int i = 0; i < 5000 && (tx.pending() || tx.sep_pending() > 0); ++i) {
    tx.pump(sink, now);
  }

  // Parse emitted stream into \r\n-terminated frames just as app/link.py does.
  uint64_t frames_delivered = 0;
  uint64_t poisoned_partial_drops = 0;
  uint64_t forged_or_spliced = 0;
  size_t i = 0;
  while (i < sink.stream.size()) {
    size_t start = i;
    while (i + 1 < sink.stream.size() && !(sink.stream[i] == '\r' && sink.stream[i + 1] == '\n')) {
      ++i;
    }
    if (i + 1 >= sink.stream.size()) {
      ++forged_or_spliced;  // unterminated trailing fragment
      break;
    }
    bool has_nul = false;
    for (size_t k = start; k < i; ++k) {
      if (sink.stream[k] == 0) {
        has_nul = true;
        break;
      }
    }
    if (has_nul) {
      ++poisoned_partial_drops;
    } else {
      std::string frame((const char *)&sink.stream[start], i - start);
      // Extract seq from prefix "S <seq> " and verify exact match with valid_lines[seq - 1].
      uint64_t got_seq = 0;
      if (frame.rfind("S ", 0) == 0) {
        got_seq = strtoull(frame.c_str() + 2, nullptr, 10);
      }
      if (got_seq >= 1 && got_seq <= valid_lines.size() && frame == valid_lines[got_seq - 1]) {
        ++frames_delivered;
      } else {
        ++forged_or_spliced;
      }
    }
    i += 2;
  }
  const uint64_t total_dropped = tx.dropped();
  const uint64_t clean_whole_line_drops =
      total_dropped >= poisoned_partial_drops ? (total_dropped - poisoned_partial_drops) : 0;

  // Part B: 5,000 randomized dxl2::Transport RX packet cases.
  const int DXL_PKTS = 5000;
  uint64_t dxl_valid_accepted = 0;
  uint64_t dxl_rejected_corrupt_or_echo = 0;
  uint64_t dxl_hw_alerts_preserved = 0;
  uint64_t dxl_false_accepts = 0;

  for (int k = 0; k < DXL_PKTS; ++k) {
    MockPort port;
    MockClock clk;
    dxl2::Transport<MockPort, MockClock> tr(port, clk);
    const uint8_t id = (uint8_t)(1 + rng.range(13));
    const uint8_t plen = (uint8_t)(1 + rng.range(10));
    std::vector<uint8_t> payload(plen);
    for (uint8_t j = 0; j < plen; ++j) payload[j] = (uint8_t)rng.range(256);
    if (plen >= 4 && (k % 3 == 0)) {
      payload[0] = 0xFF;
      payload[1] = 0xFF;
      payload[2] = 0xFD;
      payload[3] = 0x00;  // header-forging trap requiring byte stuffing
    }

    uint32_t kind = rng.range(5);
    uint8_t out_buf[32] = {};
    uint8_t err_out = 0;
    if (kind == 0) {
      // Valid status packet (possibly preceded by echoed instruction packet)
      if (rng.range(2)) {
        uint8_t echo[32];
        size_t en = dxl2::build_packet(id, dxl2::INST_READ, payload.data(), plen, echo, sizeof echo);
        port.rx.insert(port.rx.end(), echo, echo + en);
      }
      auto st = build_status(id, 0x00, payload);
      port.rx.insert(port.rx.end(), st.begin(), st.end());
      bool ok = tr.rx_status(id, out_buf, plen, 5000, &err_out);
      if (ok && memcmp(out_buf, payload.data(), plen) == 0 && err_out == 0) {
        ++dxl_valid_accepted;
      } else {
        ++dxl_false_accepts;
      }
    } else if (kind == 1) {
      // Valid status packet carrying Hardware Error Alert (0x80) + protocol error bit (0x04)
      auto st = build_status(id, 0x84, payload);
      port.rx = st;
      bool ok = tr.rx_status(id, out_buf, plen, 5000, &err_out);
      if (!ok && (err_out & dxl2::ERR_ALERT_BIT) != 0) {
        ++dxl_hw_alerts_preserved;
        ++dxl_rejected_corrupt_or_echo;
      } else {
        ++dxl_false_accepts;
      }
    } else if (kind == 2) {
      // Bit-flipped CRC
      auto st = build_status(id, 0x00, payload);
      st.back() ^= 0x55;
      port.rx = st;
      bool ok = tr.rx_status(id, out_buf, plen, 5000, &err_out);
      if (!ok) ++dxl_rejected_corrupt_or_echo;
      else ++dxl_false_accepts;
    } else if (kind == 3) {
      // Wrong responder ID
      auto st = build_status((uint8_t)(id + 1), 0x00, payload);
      port.rx = st;
      bool ok = tr.rx_status(id, out_buf, plen, 5000, &err_out);
      if (!ok) ++dxl_rejected_corrupt_or_echo;
      else ++dxl_false_accepts;
    } else {
      // Pure random noise / truncated packet
      size_t n = 1 + rng.range(48);
      port.rx.resize(n);
      for (size_t j = 0; j < n; ++j) port.rx[j] = (uint8_t)rng.range(256);
      bool ok = tr.rx_status(id, out_buf, plen, 5000, &err_out);
      if (!ok) ++dxl_rejected_corrupt_or_echo;
      else ++dxl_false_accepts;
    }
  }

  printf("{\"tx_ops\":%d,\"op_send\":%llu,\"op_pump\":%llu,\"lines_queued\":%llu,"
         "\"frames_delivered\":%llu,\"total_dropped\":%llu,"
         "\"clean_whole_line_drops\":%llu,\"poisoned_partial_drops\":%llu,"
         "\"forged_or_spliced\":%llu,"
         "\"dxl2_packets\":%d,\"dxl_valid_accepted\":%llu,"
         "\"dxl_rejected_corrupt_or_echo\":%llu,\"dxl_hw_alerts_preserved\":%llu,"
         "\"dxl_false_accepts\":%llu}\n",
         TX_OPS, (unsigned long long)op_send, (unsigned long long)op_pump,
         (unsigned long long)lines_queued, (unsigned long long)frames_delivered,
         (unsigned long long)total_dropped, (unsigned long long)clean_whole_line_drops,
         (unsigned long long)poisoned_partial_drops, (unsigned long long)forged_or_spliced,
         DXL_PKTS, (unsigned long long)dxl_valid_accepted,
         (unsigned long long)dxl_rejected_corrupt_or_echo,
         (unsigned long long)dxl_hw_alerts_preserved,
         (unsigned long long)dxl_false_accepts);
  return 0;
}
"""


# ---------------------------------------------------------------------------
# Exhaustive 9,330,688 present_counts() round-trip verifier
# ---------------------------------------------------------------------------
PRESENT_COUNTS_CPP = r"""
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

// Exact mirror of firmware/src/controller.cpp:put_fixed2 + angle_ formula
// and app/link.py:637 (z + round(sign * a * 4096 / 360.0) using IEEE round-to-even).
static double py_round_even(double x) {
  double f = floor(x);
  double frac = x - f;
  if (frac < 0.5) return f;
  if (frac > 0.5) return f + 1.0;
  long long fi = (long long)f;
  return (fi % 2 == 0) ? f : (f + 1.0);
}

int main() {
  uint64_t total = 0;
  uint64_t mismatches = 0;
  for (int sidx = 0; sidx < 2; ++sidx) {
    const int sign = sidx == 0 ? -1 : 1;
    for (int z = 1479; z <= 2617; ++z) {
      for (int pos = 0; pos <= 4095; ++pos) {
        const double raw_deg = (double)sign * (double)(pos - z) * (360.0 / 4096.0);
        // firmware put_fixed2: half-away-from-zero to 0.01 deg
        const long c = (long)(raw_deg * 100.0 + (raw_deg >= 0.0 ? 0.5 : -0.5));
        const double parsed = (double)c / 100.0;
        const int rec = z + (int)py_round_even((double)sign * parsed * 4096.0 / 360.0);
        if (rec != pos) ++mismatches;
        ++total;
      }
    }
  }
  printf("{\"states\":%llu,\"mismatches\":%llu}\n",
         (unsigned long long)total, (unsigned long long)mismatches);
  return mismatches == 0 ? 0 : 1;
}
"""


def _generate_grammar_scripts(num_scripts: int, seed_offset: int = 0) -> list[list[str]]:
    scripts: list[list[str]] = []
    start_clocks = [0, 100, 0x7FFFFFF0, 0x7FFFFFFF, 0xFFFFFF9C, 0xFFFFFFF0, 0xFFFFFFFF]
    tag_lens = [1, 2, 8, 63, 64, 65, 66, 100]
    raw_counts = [0, 4095, -5000, 70000, -2147483648, 2147483647]
    for idx in range(num_scripts):
        rng = random.Random(seed_offset + idx)
        s: list[str] = []
        if idx % 3 == 0:
            t0 = start_clocks[idx % len(start_clocks)]
            if idx % 6 == 0:
                t0 = 4294967000 + rng.randint(0, 295)
            s.append(f"# start {t0}")
        if idx % 2 == 1:
            s.append("# execution")
        s += ["V", "Q", "L", "E"]
        n_steps = 80
        for _ in range(n_steps):
            pick = rng.randrange(20)
            if pick < 4:
                vals = [f"{rng.uniform(-450.0, 450.0):.1f}" for _ in range(13)]
                s.append("T " + " ".join(vals))
            elif pick < 8:
                vals = [f"{rng.uniform(-90.0, 90.0):.2f}" for _ in range(13)]
                s.append("P " + " ".join(vals))
            elif pick == 8:
                s.append("H")
            elif pick == 9:
                s.append("Q")
            elif pick == 10:
                s.append("L")
            elif pick == 11:
                tl = rng.choice(tag_lens)
                if rng.randrange(4) == 0:
                    tag = "a" * max(1, tl - 1) + "!"
                else:
                    tag = "A" * tl
                s.append(f"V {tag}")
            elif pick == 12:
                sub = rng.randrange(5)
                if sub == 0:
                    s.append("Z")
                elif sub == 1:
                    s.append("Z ?")
                elif sub == 2:
                    vals = [str(2048 + rng.randint(-600, 600)) for _ in range(13)]
                    s.append("Z " + " ".join(vals))
                elif sub == 3:
                    vals = [str(2048) for _ in range(rng.choice([12, 14]))]
                    s.append("Z " + " ".join(vals))
                else:
                    s.append("Z " + " ".join(["2048.5"] * 13))
            elif pick == 13:
                s.append(f"! {rng.randrange(13)} {rng.choice(raw_counts)}")
            elif pick == 14:
                s.append(f"~ {rng.randrange(2)}")
            elif pick == 15:
                s.append("X")
            elif pick == 16:
                s.append("E")
            elif pick == 17:
                s.append(rng.choice(["v", "q", "T1 2", "  Q", "Q\r", "T nan " + "0 " * 12, "P 1 2 3"]))
            elif pick == 18:
                s.append("# begin")
            else:
                # Overlong (>=512 B) or embedded NUL via # feed
                if rng.randrange(2) == 0:
                    payload = b"V " + b"x" * 515
                else:
                    payload = b"Q\x00extra"
                s.append("# feed " + payload.hex())
            s.append(f"@ {rng.choice([10, 10, 20, 40, 120])}")
        s.append("# truth")
        scripts.append(s)
    return scripts


def _generate_fault_scripts(num_scripts: int, seed_offset: int = 10000) -> list[list[str]]:
    scripts: list[list[str]] = []
    for idx in range(num_scripts):
        rng = random.Random(seed_offset + idx)
        s: list[str] = []
        if idx % 2 == 1:
            s.append("# execution")
        s += ["V", "Q", "E"]
        for _ in range(75):
            pick = rng.randrange(16)
            if pick < 3:
                # Inject one of the 5 shared FakeBus/SimBus fault classes
                fk = rng.randrange(5)
                if fk == 0:
                    s.append(f"# fault dead {rng.choice([-1, rng.randrange(13)])}")
                elif fk == 1:
                    s.append(f"# fault deaf {rng.randrange(13)} {rng.randint(1, 4)}")
                elif fk == 2:
                    s.append(f"# fault fail_frames {rng.randint(1, 4)}")
                elif fk == 3:
                    s.append(f"# fault fail_reads {rng.randint(1, 4)}")
                else:
                    s.append(f"# fault hw_error {rng.randrange(13)} {rng.choice([0, 1, 4, 32])}")
            elif pick < 6:
                s.append("T " + " ".join(f"{rng.uniform(-400, 400):.1f}" for _ in range(13)))
            elif pick < 8:
                s.append("P " + " ".join(f"{rng.uniform(-60, 60):.2f}" for _ in range(13)))
            elif pick == 8:
                s.append("H")
            elif pick == 9:
                s.append("Q")
            elif pick == 10:
                s.append("E")
            elif pick == 11:
                s.append("X")
            elif pick == 12:
                s.append("Z")
            elif pick == 13:
                s.append(rng.choice(["T 1 2", "bogus", "Z 1 2 3"]))
            elif pick == 14:
                s.append("# feed " + (b"T " + b"1" * 520).hex())
            else:
                s.append(f"~ {rng.randrange(2)}")
            s.append(f"@ {rng.choice([10, 20, 40, 120])}")
            if rng.randrange(15) == 0:
                s.append("# truth")
        s.append("# truth")
        scripts.append(s)
    return scripts


def _generate_wrap_scripts(num_scripts: int = 120) -> list[list[str]]:
    scripts: list[list[str]] = []
    starts = [0x7FFFFFF0, 0x7FFFFFFE, 0x7FFFFFFF, 0xFFFFFF90, 0xFFFFFFF0, 0xFFFFFFFE, 0xFFFFFFFF, 0]
    for idx in range(num_scripts):
        rng = random.Random(20000 + idx)
        s = [f"# start {starts[idx % len(starts)]}"]
        if idx % 2 == 1:
            s.append("# execution")
        s += ["V", "Q", "E"]
        for _ in range(40):
            pick = rng.randrange(8)
            if pick < 2:
                s.append("T " + " ".join(f"{rng.uniform(-500, 500):.1f}" for _ in range(13)))
            elif pick < 4:
                s.append("P " + " ".join(f"{rng.uniform(-80, 80):.2f}" for _ in range(13)))
            elif pick == 4:
                s.append("H")
            elif pick == 5:
                s.append("Q")
            elif pick == 6:
                s.append(f"! {rng.randrange(13)} {rng.choice([-2147483648, 2147483647, -5000, 70000, 0, 4095])}")
            else:
                s.append("# feed " + (b"H\x00" if idx % 3 == 0 else b"X" * 512).hex())
            s.append(f"@ {rng.choice([10, 20, 90, 100, 110, 120])}")
        s.append("# truth")
        scripts.append(s)
    return scripts


def _run_py_batch(scripts: list[list[str]], glove_mod_sim, glove_mod_p, fault_mode: str | None = None):
    SimBus = glove_mod_sim.SimBus
    SimController = glove_mod_sim.SimController
    N = len(glove_mod_p.JOINTS)
    out: list[str] = []
    for script in scripts:
        out.append("===SESSION===")
        bus = None
        sim = None
        now = 0
        for line in script:
            if sim is None:
                if line.startswith("# start "):
                    now = int(line[8:]) & 0xFFFFFFFF
                    continue
                bus = SimBus()
                sim = SimController(bus, execution_mode=(line == "# execution"))
                if fault_mode == "wrong_cap" and not sim.execution:
                    sim.cap_ma = 156
                out.append("BEGIN ok" if sim.begin(now) else "BEGIN fault")
                if line.startswith("#"):
                    continue
            assert bus is not None
            if line == "# begin":
                out.append("BEGIN ok" if sim.begin(now) else "BEGIN fault")
            elif line == "# truth":
                parts = [f"TRUTH refused={bus.refused} max_goal={bus.max_goal}"]
                for s in bus.servo:
                    parts.append(f"{int(s.torque)}:{int(s.goal)}:{1 if s.tripped else 0}")
                out.append(" ".join(parts))
            elif line.startswith("# feed "):
                raw_b = bytes.fromhex(line[7:])
                non_nul = raw_b.replace(b"\x00", b"")
                if len(non_nul) >= 512:
                    sim._check_link_timeout(now)
                    out.append("ERR line too long")
                elif b"\x00" in raw_b:
                    sim._check_link_timeout(now)
                    out.append("ERR bad byte in line")
                else:
                    out.append(sim.handle(raw_b.decode("latin-1"), now)[1])
            elif line.startswith("# fault "):
                toks = line[8:].split()
                kind = toks[0]
                a = int(toks[1])
                b = int(toks[2]) if len(toks) > 2 else 0
                if kind == "dead":
                    bus.dead = a
                elif kind == "deaf":
                    bus.deaf = a
                    bus.deaf_writes = b
                elif kind == "fail_frames":
                    bus.fail_frames = a
                elif kind == "fail_reads":
                    bus.fail_reads = a
                elif kind == "fail_writes":
                    bus.fail_writes = a
                elif kind == "hw_error" and 0 <= a < N:
                    bus.servo[a].hw_error = b
                elif kind == "fail_enable_at":
                    bus.fail_enable_at = a
            elif line.startswith("@"):
                for _ in range(0, int(line[1:]), glove_mod_p.CONTROL_PERIOD_MS):
                    now = (now + glove_mod_p.CONTROL_PERIOD_MS) & 0xFFFFFFFF
                    bus.advance(glove_mod_p.CONTROL_PERIOD_MS)
                    if fault_mode == "skip_bus_release":
                        saved = sim.bus_errors
                        sim.tick(now)
                        if sim.reason == "bus":
                            sim.enabled = True
                            sim.reason = "none"
                            sim.bus_errors = saved
                    else:
                        sim.tick(now)
            elif line.startswith("!"):
                j, counts = (int(v) for v in line[1:].split())
                if 0 <= j < N:
                    bus.servo[j].position = counts
            elif line.startswith("~"):
                bus.power = int(line[1:]) != 0
            else:
                out.append(sim.handle(line, now)[1])
    return out


def _run_cpp_batch(exe: Path, scripts: list[list[str]]) -> list[str]:
    payload_lines: list[str] = []
    for s in scripts:
        payload_lines.append("===SESSION===")
        payload_lines.extend(s)
    payload = "\n".join(payload_lines) + "\n"
    res = subprocess.run([str(exe)], input=payload, capture_output=True, text=True, check=False)
    if res.returncode != 0 or res.stderr.strip():
        raise RuntimeError(f"C++ runner failed ({exe.name}, rc={res.returncode}):\n{res.stderr[:500]}")
    return res.stdout.splitlines()


def _compare_and_tally(cpp_out: list[str], py_out: list[str], scripts: list[list[str]]) -> dict:
    assert len(cpp_out) == len(py_out), f"length mismatch: {len(cpp_out)} vs {len(py_out)}"
    diffs = 0
    for i, (a, b) in enumerate(zip(cpp_out, py_out)):
        if a != b:
            diffs += 1
            if diffs <= 3:
                print(f"DIFF at line {i}:\n  cpp={a!r}\n  py ={b!r}", file=sys.stderr)
    assert diffs == 0, f"{diffs} divergences found"
    hist: collections.Counter[str] = collections.Counter()
    truth_dumps = 0
    refused_total = 0
    for ln in cpp_out:
        if ln == "===SESSION===":
            continue
        if ln.startswith("TRUTH "):
            truth_dumps += 1
            toks = dict(tok.split("=", 1) for tok in ln.split()[1:3])
            refused_total += int(toks["refused"])
            continue
        hist[_classify_reply(ln)] += 1
    fault_directives = sum(1 for s in scripts for ln in s if ln.startswith("# fault "))
    input_lines = sum(len(s) for s in scripts)
    total_replies = sum(hist.values())
    assert refused_total == 0, f"non-zero bus refusals: {refused_total}"
    return {
        "scripts": len(scripts),
        "input_lines": input_lines,
        "replies": total_replies,
        "truth_dumps": truth_dumps,
        "fault_directives": fault_directives,
        "divergences": diffs,
        "bus_refusals": refused_total,
        "reply_classes": dict(hist.most_common()),
    }


def _run_mutations(glove_dir: Path, hand_dir: Path, work_dir: Path) -> dict:
    # 20 targeted C++ firmware safety mutants tested against firmware_host_test
    cpp_mutants: list[tuple[str, str, str, str]] = [
        ("C01_limit_nan", "firmware/src/controller.cpp",
         "if (j < 0 || j >= NUM_JOINTS || !(want == want) || !(deg == deg)) return 0.0;",
         "if (j < 0 || j >= NUM_JOINTS) return 0.0;"),
        ("C02_limit_cap_hi", "firmware/src/controller.cpp",
         "double ma = clamp(want, -(double)cap_ma_, (double)cap_ma_);",
         "double ma = clamp(want, -(double)cap_ma_, (double)cap_ma_ + 10.0);"),
        ("C03_limit_cap_lo", "firmware/src/controller.cpp",
         "double ma = clamp(want, -(double)cap_ma_, (double)cap_ma_);",
         "double ma = clamp(want, -(double)cap_ma_ - 10.0, (double)cap_ma_);"),
        ("C04_limit_box_hi", "firmware/src/controller.cpp",
         "if ((deg >= JOINTS[j].hi && ma > 0.0) || (deg <= JOINTS[j].lo && ma < 0.0)) ma = 0.0;",
         "if ((deg >= JOINTS[j].hi + 5.0 && ma > 0.0) || (deg <= JOINTS[j].lo && ma < 0.0)) ma = 0.0;"),
        ("C05_limit_box_lo", "firmware/src/controller.cpp",
         "if ((deg >= JOINTS[j].hi && ma > 0.0) || (deg <= JOINTS[j].lo && ma < 0.0)) ma = 0.0;",
         "if ((deg >= JOINTS[j].hi && ma > 0.0) || (deg <= JOINTS[j].lo - 5.0 && ma < 0.0)) ma = 0.0;"),
        ("C06_configure_limit_before_mode", "firmware/src/controller.cpp",
         "if (limit != (uint32_t)cap_ma_) ok = ok && bus_.write(id, ADDR_CURRENT_LIMIT, (uint32_t)cap_ma_, 2);\n    if (mode != MODE_CURRENT) ok = ok && bus_.write(id, ADDR_OPERATING_MODE, MODE_CURRENT, 1);",
         "if (mode != MODE_CURRENT) ok = ok && bus_.write(id, ADDR_OPERATING_MODE, MODE_CURRENT, 1);\n    if (limit != (uint32_t)cap_ma_) ok = ok && bus_.write(id, ADDR_CURRENT_LIMIT, (uint32_t)cap_ma_, 2);"),
        ("C07_configure_clear_wdg", "firmware/src/controller.cpp",
         "bus_.write(id, ADDR_BUS_WATCHDOG, 0, 1)", "true"),
        ("C08_configure_hw_zero", "firmware/src/controller.cpp",
         "return ok && right() && goal == 0 && hw == 0;", "return ok && right() && goal == 0;"),
        ("C09_link_timeout_gt", "firmware/src/controller.cpp",
         "(int32_t)(now_ms - last_cmd_ms_) > LINK_TIMEOUT_MS",
         "(int32_t)(now_ms - last_cmd_ms_) > LINK_TIMEOUT_MS + 50"),
        ("C10_bus_error_limit", "firmware/src/controller.cpp",
         "const int BUS_ERROR_LIMIT = 3;", "const int BUS_ERROR_LIMIT = 4;"),
        ("C11_slew_dt_cap", "firmware/src/controller.cpp",
         "const double dt = (raw_dt_ms > 50 ? 50 : raw_dt_ms) / 1000.0;",
         "const double dt = raw_dt_ms / 1000.0;"),
        ("C12_quiet_bus_skip_poll", "firmware/src/controller.cpp",
         "if (pending) {\n    if (bus_errors_ < BUS_ERROR_LIMIT) bus_errors_++;\n    return;\n  }",
         "if (pending) {\n    if (bus_errors_ < BUS_ERROR_LIMIT) bus_errors_++;\n  }"),
        ("C13_hw_alert_release", "firmware/src/controller.cpp",
         "if (bus_.hw_alert() && enabled_) {  // Protocol 2.0 Hardware Error Alert (0x80): release immediately (GLOVE1-FWA-1)",
         "if (false && bus_.hw_alert() && enabled_) {"),
        ("C14_line_too_long_check", "firmware/src/controller.cpp",
         "if (overlong) {", "if (false && overlong) {"),
        ("C15_bad_byte_check", "firmware/src/controller.cpp",
         "} else if (bad_byte) {", "} else if (false && bad_byte) {"),
        ("C16_dxl_crc_check", "firmware/src/dxl2.h",
         "if (expect_stuff || rx_crc != crc || rx_id != expected_id)",
         "if (expect_stuff || rx_id != expected_id)"),
        ("C17_dxl_hw_alert_order", "firmware/src/dxl2.h",
         "if (err_out) *err_out = rx_err;\n          if (out_len != expected_len || (rx_err & ERR_PROTO_MASK) != 0)",
         "if (out_len != expected_len || (rx_err & ERR_PROTO_MASK) != 0) { need_idle_wait_ = true; return false; }\n          if (err_out) *err_out = rx_err;\n          if (false)"),
        ("C18_dxl_expect_stuff", "firmware/src/dxl2.h",
         "if (expect_stuff || rx_crc != crc || rx_id != expected_id)",
         "if (rx_crc != crc || rx_id != expected_id)"),
        ("C19_replytx_poison_sep", "firmware/src/serial_tx.hpp",
         "if (mid_line_ && sep_pending_ == 0) sep_pending_ = ABORT_SEP_LEN;",
         "if (false && mid_line_ && sep_pending_ == 0) sep_pending_ = ABORT_SEP_LEN;"),
        ("C20_replytx_stall_timeout", "firmware/src/serial_tx.hpp",
         "(uint32_t)(now_ms - last_progress_ms_) >= STALL_TIMEOUT_MS",
         "(uint32_t)(now_ms - last_progress_ms_) >= STALL_TIMEOUT_MS * 10"),
    ]

    def run_cpp_mutant(item: tuple[str, str, str, str]) -> tuple[str, bool]:
        mid, rel, old, new = item
        mdir = work_dir / f"mut_{mid}"
        shutil.copytree(glove_dir / "firmware", mdir / "firmware")
        shutil.copytree(glove_dir / "tests", mdir / "tests")
        target = mdir / rel
        txt = target.read_text()
        assert txt.count(old) == 1, f"mutant {mid} pattern count={txt.count(old)} in {rel}"
        target.write_text(txt.replace(old, new, 1))
        exe = mdir / "host_test"
        comp = subprocess.run(
            ["clang++", "-O1", "-std=c++17", "-ffp-contract=off",
             "-I", str(mdir),
             str(mdir / "firmware/src/controller.cpp"),
             str(mdir / "tests/firmware_host_test.cpp"),
             "-o", str(exe)],
            capture_output=True, text=True, check=False,
        )
        if comp.returncode != 0:
            return mid, True
        run = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30, check=False)
        return mid, (run.returncode != 0)

    # 15 targeted Python host safety mutants tested against targeted pytest files
    py_mutants: list[tuple[str, str, str, str, str]] = [
        ("P01_start_home_tol", "app/teleop.py", "START_HOME_TOL_DEG = 15.0", "START_HOME_TOL_DEG = 40.0", "tests/test_docs.py"),
        ("P02_rollback_suppress", "app/teleop.py", "with contextlib.suppress(BaseException):\n                self.glove.stop()", "with contextlib.suppress(Exception):\n                self.glove.stop()", "tests/test_audit_20261207_fw_app.py -k r33"),
        ("P03_mapping_pinky_fb_zero", "app/mapping.py", "0.0 if h in COPIES else MAP[h].get(o, 0.0)", "MAP[h].get(o, 0.0)", "tests/test_mapping.py"),
        ("P04_mapping_cond_reject", "app/mapping.py", "_MAX_ARM_COND = 1e3", "_MAX_ARM_COND = 1e12", "tests/test_audit_20261207_fw_app.py::test_opus_r5_1_mapping_singularity_guard_zeroes_singular_arm_only"),
        ("P05_mapping_ulp_clamp", "app/mapping.py", "if arm_peak > cap_ma_f:", "if False and arm_peak > cap_ma_f:", "tests/test_audit_20261207_fw_app.py -k r30"),
        ("P06_link_poison_prefix", "app/link.py", 'self._write_all(b"\\x00\\nV " + seq_bytes + b"\\n")', 'self._write_all(b"V " + seq_bytes + b"\\n")', "tests/test_audit_20261207_fw_app.py -k dirty"),
        ("P07_link_nul_reject", "app/link.py", 'if b"\\x00" in raw:', 'if False and b"\\x00" in raw:', "tests/test_audit_20261207_fw_app.py -k poison"),
        ("P08_link_refuse_enabled", "app/link.py", "status = self.check_disabled() if refuse_enabled else self.query()", "status = self.query()", "tests/test_audit_20261207_fw_app.py::test_r28_check_fail_closed_q_pre_l_validation_post_l_recheck_and_readonly_info"),
        ("P09_policy_rate_floor", "app/policy.py", "if not (hz_f > 1000.0 / P.LINK_TIMEOUT_MS):", "if not (hz_f > 1.0):", "tests/test_app.py"),
        ("P10_recorder_stale_abort", "app/recorder.py", "MAX_CONSECUTIVE_STALE = 3", "MAX_CONSECUTIVE_STALE = 30", "tests/test_app.py tests/test_audit_20261207_fw_app.py -k recorder"),
        ("P11_recorder_rollback_del", "app/recorder.py", "del self.joint[joint_start:]", "pass", "tests/test_audit_20261207_fw_app.py -k rollback"),
        ("P12_teleop_start_tol_check", "app/teleop.py", "if abs(operator[n] - K.HAND_HOME[n]) > self.start_tol_deg", "if abs(operator[n] - K.HAND_HOME[n]) > self.start_tol_deg + 10.0", "tests/test_audit_20261207_fw_app.py -k r33"),
        ("P13_mapping_thumb_gain", "app/mapping.py", "_THUMB_FLEX = 1.0 / (1.0 + HAND1_THUMB_IP_PER_MCP)", "_THUMB_FLEX = 1.0", "tests/test_mapping.py"),
        ("P14_mapping_pinky_abd_gain", "app/mapping.py", "20.0 / 15.0", "1.0", "tests/test_mapping.py"),
        ("P15_link_dirty_tx_flush", "app/link.py", "if self._dirty_tx:", "if False:", "tests/test_audit_20261207_fw_app.py -k dirty"),
    ]

    # Verify exact match counts up front, adjusting patterns only if a symbol name differs
    cpp_results: dict[str, bool] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for mid, killed in pool.map(run_cpp_mutant, cpp_mutants):
            cpp_results[mid] = killed

    def run_py_mutant(item: tuple[str, str, str, str, str]) -> tuple[str, bool]:
        mid, rel, old, new, pytest_args = item
        mdir = work_dir / f"mut_{mid}"
        shutil.copytree(glove_dir, mdir, ignore=shutil.ignore_patterns("*.stl", "__pycache__"))
        env = dict(
            os.environ,
            HAND1_REPO=str(hand_dir),
            PYTHONDONTWRITEBYTECODE="1",
            OMP_NUM_THREADS="1",
            OPENBLAS_NUM_THREADS="1",
            VECLIB_MAXIMUM_THREADS="1",
            NUMEXPR_NUM_THREADS="1",
        )
        cmd = [sys.executable, "-B", "-m", "pytest", "-x", "-q", *pytest_args.split()]
        # Verify unmutated baseline passes (rc == 0) so missing deps or collection
        # errors can never masquerade as a mutant kill.
        baseline = subprocess.run(cmd, cwd=str(mdir), env=env, capture_output=True, text=True, timeout=60, check=False)
        if baseline.returncode != 0:
            raise RuntimeError(
                f"unmutated baseline pytest failed for {mid} (rc={baseline.returncode}):\n"
                f"{baseline.stdout}\n{baseline.stderr}"
            )
        target = mdir / rel
        txt = target.read_text()
        assert txt.count(old) == 1, f"mutant {mid} pattern count={txt.count(old)} in {rel}"
        target.write_text(txt.replace(old, new, 1))
        run = subprocess.run(cmd, cwd=str(mdir), env=env, capture_output=True, text=True, timeout=60, check=False)
        # Accept pytest TESTS_FAILED (rc == 1) or an uncaught KeyboardInterrupt
        # propagated by a rollback-suppression mutant (pytest INTERRUPTED, rc == 2).
        killed_by_kbi = run.returncode == 2 and "KeyboardInterrupt" in (run.stdout + run.stderr)
        if run.returncode not in (0, 1) and not killed_by_kbi:
            raise RuntimeError(
                f"unexpected pytest exit code {run.returncode} for mutant {mid}:\n"
                f"{run.stdout}\n{run.stderr}"
            )
        return mid, (run.returncode == 1 or killed_by_kbi)

    py_results: dict[str, bool] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for mid, killed in pool.map(run_py_mutant, py_mutants):
            py_results[mid] = killed

    return {
        "cpp_total": len(cpp_mutants),
        "cpp_killed": sum(1 for v in cpp_results.values() if v),
        "cpp_details": cpp_results,
        "py_total": len(py_mutants),
        "py_killed": sum(1 for v in py_results.values() if v),
        "py_details": py_results,
    }


def _run_startup_exception_injection(glove_dir: Path) -> dict:
    from app.link import GloveClient, ManualClock, SimLink
    from app.sim import SimGlove
    from app.teleop import Bridge, Hand1, SimHand1

    class CustomBaseExc(BaseException):
        pass

    class CountingLink:
        def __init__(self, inner, counter, target_idx, when, exc_cls):
            self._inner = inner
            self._counter = counter
            self._target = target_idx
            self._when = when
            self._exc = exc_cls

        def __getattr__(self, name):
            return getattr(self._inner, name)

        def request(self, line: str, *args, **kwargs):
            idx = self._counter[0]
            self._counter[0] += 1
            if idx == self._target and self._when == "before":
                raise self._exc(f"injected before req {idx}: {line}")
            res = self._inner.request(line, *args, **kwargs)
            if idx == self._target and self._when == "after":
                raise self._exc(f"injected after req {idx}: {line}")
            return res

    # First verify fault-free start executes exactly 13 wire requests
    clk = ManualClock(5_000_000_000)
    sg = SimGlove(size="M")
    sh = SimHand1(lambda: clk() // 1_000_000)
    cnt = [0]
    glink = CountingLink(SimLink(sg, clk), cnt, -1, "", RuntimeError)
    hlink = CountingLink(sh, cnt, -1, "", RuntimeError)
    br = Bridge(GloveClient(glink, clk), Hand1(hlink), size="M")
    br.start()
    n_reqs = cnt[0]
    br.stop()
    assert n_reqs == 13, f"expected 13 wire requests, got {n_reqs}"

    exc_types = (KeyboardInterrupt, CustomBaseExc, RuntimeError)
    passed = 0
    total = 0
    for req_i in range(n_reqs):
        for when in ("before", "after"):
            for exc_cls in exc_types:
                total += 1
                clk = ManualClock(5_000_000_000)
                sg = SimGlove(size="M")
                sh = SimHand1(lambda: clk() // 1_000_000)
                c2 = [0]
                gl = CountingLink(SimLink(sg, clk), c2, req_i, when, exc_cls)
                hl = CountingLink(sh, c2, req_i, when, exc_cls)
                br = Bridge(GloveClient(gl, clk), Hand1(hl), size="M")
                caught = False
                try:
                    br.start()
                except exc_cls:
                    caught = True
                assert caught, f"exception swallowed at req={req_i} when={when} exc={exc_cls}"
                assert not sg.controller.enabled, f"glove left enabled at req={req_i} {when}"
                assert not sh.enabled, f"hand1 left enabled at req={req_i} {when}"
                passed += 1
    assert total == 78 and passed == 78
    return {"requests": n_reqs, "cases": total, "passed": passed}


def _run_hand1_parity(hand_dir: Path, work_dir: Path) -> dict:
    from app.link import GloveClient, ManualClock, SimLink
    from app.sim import SimGlove
    from app.teleop import Bridge, Hand1, SimHand1

    h1_exe = work_dir / "hand1_replay"
    _compile_cpp(
        [
            hand_dir / "firmware/src/controller.cpp",
            hand_dir / "firmware/src/kinematics.cpp",
            hand_dir / "tests/firmware_replay.cpp",
        ],
        h1_exe,
        "-O2",
        includes=[hand_dir / "firmware"],
    )

    # 1. 53 protocol/boundary commands comparing compiled hand1::Controller vs SimHand1
    rng = random.Random(33600)
    cmds_53: list[tuple[int, str]] = [
        (0, "V"),
        (0, "V tag42"),
        (0, "L"),
        (0, "Q"),
        (10, "P " + " ".join(["0.00"] * 18)),
        (10, "E"),
        (20, "Q"),
        (30, "P " + " ".join(["10.00"] * 18)),
        (40, "Q"),
        (50, "X"),
        (60, "Q"),
        (70, "E"),  # must refuse after stop without P
        (80, "P " + " ".join(["0.00"] * 18)),
        (90, "E"),
    ]
    t_ms = 100
    while len(cmds_53) < 53:
        k = len(cmds_53) % 5
        if k == 0:
            vals = [f"{rng.uniform(-30, 95):.2f}" for _ in range(18)]
            cmds_53.append((t_ms, "P " + " ".join(vals)))
        elif k == 1:
            cmds_53.append((t_ms, "Q"))
        elif k == 2:
            cmds_53.append((t_ms, "V seq" + str(len(cmds_53))))
        elif k == 3:
            cmds_53.append((t_ms, "bogus"))
        else:
            cmds_53.append((t_ms, "P 1 2 3"))
        t_ms += 10

    def run_hand1_both(script_cmds: list[tuple[int, str]]) -> tuple[int, float]:
        inp_lines: list[str] = []
        last_t = 0
        for tm, cmd in script_cmds:
            while last_t < tm:
                last_t += 10
                inp_lines.append(f"T {last_t}")
            inp_lines.append(f"C {tm} {cmd}")
        res = subprocess.run([str(h1_exe)], input="\n".join(inp_lines) + "\n", capture_output=True, text=True, check=False)
        assert res.returncode == 0 and not res.stderr.strip(), res.stderr
        cpp_lines = res.stdout.splitlines()

        t_box = [0]
        sh = SimHand1(lambda: t_box[0])
        py_lines: list[str] = []
        for tm, cmd in script_cmds:
            t_box[0] = tm
            rep = sh.request(cmd)
            ok = 0 if rep.startswith("ERR") else 1
            py_lines.append(f"{ok} {rep}")

        assert len(cpp_lines) == len(py_lines)
        mismatches = 0
        max_diff_deg = 0.0
        for c_ln, p_ln in zip(cpp_lines, py_lines):
            if c_ln == p_ln:
                continue
            # For Q lines, check protocol + state prefix and numeric tolerance
            if c_ln.startswith("1 Q ") and p_ln.startswith("1 Q "):
                ct, pt = c_ln.split(), p_ln.split()
                if ct[:5] != pt[:5] or len(ct) != len(pt):
                    mismatches += 1
                    continue
                for cv, pv in zip(ct[5:], pt[5:]):
                    if cv == "|" and pv == "|":
                        continue
                    diff = abs(float(cv) - float(pv))
                    if diff > max_diff_deg:
                        max_diff_deg = diff
                    if diff > 0.02:
                        mismatches += 1
            else:
                mismatches += 1
        return mismatches, max_diff_deg

    mm_53, diff_53 = run_hand1_both(cmds_53)
    assert mm_53 == 0, f"53-cmd hand1 parity mismatches: {mm_53}"

    # 2. 2,000-step differential trajectory
    cmds_2000: list[tuple[int, str]] = [(0, "P " + " ".join(["0.00"] * 18)), (0, "E")]
    t_ms = 10
    for step in range(2000):
        if step % 2 == 0:
            ang = 45.0 * (0.5 + 0.5 * math.sin(step * 0.03))
            vals = [f"{(ang if j % 3 != 0 else 0.2 * ang - 4.0):.2f}" for j in range(18)]
            cmds_2000.append((t_ms, "P " + " ".join(vals)))
        else:
            cmds_2000.append((t_ms, "Q"))
        t_ms += 10
    mm_2000, diff_2000 = run_hand1_both(cmds_2000)
    assert mm_2000 == 0, f"2000-step hand1 parity mismatches: {mm_2000}"

    # 3. 100-cycle closed-loop Bridge run (SimGlove + SimHand1 -> verify 0.0 N m spurious torque)
    clk = ManualClock(5_000_000_000)
    sg = SimGlove(size="M")
    sh = SimHand1(lambda: clk() // 1_000_000)
    br = Bridge(GloveClient(SimLink(sg, clk), clk), Hand1(sh), size="M")
    br.start()
    max_spurious_ma = 0.0
    for _ in range(100):
        clk.advance_ms(10)
        br.step()
        max_spurious_ma = max(max_spurious_ma, max(abs(v) for v in br.currents))
    br.stop()
    assert max_spurious_ma == 0.0

    # 4. Exact 18-joint hand1 unslewed speeds from hand1@336cc74:cad/parameters.py
    ns: dict = {}
    exec((hand_dir / "cad/parameters.py").read_text(), ns)
    speeds_map = ns["SERVO_SPEED_DEG_PER_S"]
    joint_speeds = [
        {
            "code": j.code,
            "name": j.name,
            "servo": j.servo,
            "ratio": j.ratio,
            "speed_deg_s": round(speeds_map[j.servo] / j.ratio, 1),
        }
        for j in ns["JOINTS"]
    ]
    return {
        "cmd_53_mismatches": mm_53,
        "cmd_53_max_diff_deg": round(diff_53, 4),
        "steps_2000_mismatches": mm_2000,
        "steps_2000_max_diff_deg": round(diff_2000, 4),
        "bridge_100_cycles_max_ma": max_spurious_ma,
        "joint_speeds": joint_speeds,
    }


def _run_numeric_sweeps(glove_dir: Path, work_dir: Path) -> dict:
    from app import mapping as M
    from app import recorder as R
    from app.sim import SimGlove
    from cad import kinematics as K
    from cad import parameters as P

    # 1. Exhaustive 9,330,688 present_counts() states
    pc_cpp = work_dir / "present_counts_check.cpp"
    pc_cpp.write_text(PRESENT_COUNTS_CPP)
    pc_exe = work_dir / "present_counts_check"
    _compile_cpp([pc_cpp], pc_exe, "-O2")
    pc_res = json.loads(subprocess.check_output([str(pc_exe)], text=True))
    assert pc_res["states"] == 9330688 and pc_res["mismatches"] == 0

    # 2. 8,000 adversarial near-cap ULP + extreme magnitude torque vectors
    rng = np.random.default_rng(20261209)
    hand_m = P.HANDS["M"]
    q_home = K.full(K.HAND_HOME)
    J = K.jacobian(hand_m, q_home)
    caps = (155.0, 318.0, 3.0, 5.0, 7.0, 11.0, 1e-6, 1e6)
    max_overshoot = 0.0
    min_cos = 1.0
    n_ulp = 8000
    for idx in range(n_ulp):
        cap = caps[idx % len(caps)]
        cap_nm = abs(P.servo_torque_nm(cap))
        raw = rng.normal(size=13)
        if idx % 10 == 0:
            mag = 10.0 ** float(rng.uniform(150.0, 300.0))
        elif idx % 3 == 0:
            # Near-cap ULP straddle
            mag = cap_nm * (1.0 + float(rng.integers(-8, 9)) * 1e-15)
        else:
            mag = float(cap_nm * rng.uniform(0.01, 5.0))
        tau = raw / max(float(np.max(np.abs(raw))), 1e-12) * mag
        tau_map = dict(zip(K.HAND_NAMES, tau.tolist()))
        cur = np.asarray(M.servo_currents(hand_m, q_home, tau_map, cap_ma=cap), dtype=float)
        assert np.all(np.isfinite(cur))
        over = float(np.max(np.abs(cur)) - cap)
        if over > max_overshoot:
            max_overshoot = over
        # Check direction preservation per arm block on moderate finite magnitudes
        if 1e-6 < mag < 1e100:
            for blk in M._ARM_BLOCKS:
                Ja = J[blk, blk]
                ta = tau[blk]
                if np.linalg.norm(ta) == 0:
                    continue
                s_real = np.array([P.servo_torque_nm(c_i) for c_i in cur[blk]], dtype=float)
                t_real = Ja.T @ s_real
                nr = float(np.linalg.norm(t_real))
                if nr > 0:
                    cos = float(np.dot(ta, t_real) / (np.linalg.norm(ta) * nr))
                    if cos < min_cos:
                        min_cos = cos
    assert max_overshoot <= 0.0, f"ULP overshoot: {max_overshoot}"

    # 3. 5,007 adversarial Shepperd quaternion matrices + 600 SimGlove.tick() poses
    rng_q = np.random.default_rng(777)
    max_norm_err = 0.0
    specials = [
        np.zeros((3, 3)),
        np.eye(3),
        -np.eye(3),
        np.diag([1.0, -1.0, -1.0]),
        np.diag([-1.0, 1.0, -1.0]),
        np.diag([-1.0, -1.0, 1.0]),
        np.full((3, 3), 1e30),
    ]
    n_mat = 5007
    for idx in range(n_mat):
        mat = specials[idx] if idx < len(specials) else rng_q.normal(scale=10.0 ** rng_q.uniform(-6, 6), size=(3, 3))
        q = R.quaternion(mat)
        assert len(q) == 4 and all(math.isfinite(x) for x in q)
        err = abs(math.sqrt(sum(x * x for x in q)) - 1.0)
        if err > max_norm_err:
            max_norm_err = err

    sg = SimGlove(size="M")
    rng_g = np.random.default_rng(888)
    simglove_ok = 0
    while simglove_ok < 600:
        pose = {}
        for name in K.HAND_NAMES:
            lo, hi = K.HAND_RANGE[name]
            if rng_g.random() < 0.25:
                pose[name] = float(lo if rng_g.random() < 0.5 else hi)
            else:
                pose[name] = float(rng_g.uniform(lo, hi))
        sg.operator = lambda _t, p=pose: p
        try:
            sg.tick(10)
        except K.Unreachable:
            continue
        assert all(math.isfinite(x) for x in sg.deg)
        simglove_ok += 1

    # 4. 20,000-sample servo-box coupled hyperextension probe per hand size (M, L)
    hyper: dict[str, float] = {}
    for size in ("M", "L"):
        hand = P.HANDS[size]
        rng_h = np.random.default_rng(20261209 if size == "M" else 20261210)
        min_pip = 0.0
        los = np.array([j.lo for j in P.JOINTS], dtype=float)
        his = np.array([j.hi for j in P.JOINTS], dtype=float)
        names = [j.name for j in P.JOINTS]
        for _ in range(20000):
            sample = rng_h.uniform(los, his)
            smap = dict(zip(names, sample.tolist()))
            try:
                hq = K.hand_angles(hand, smap)
            except Exception:
                continue
            for fn in ("index_pip", "middle_pip", "ring_pip"):
                if hq[fn] < min_pip:
                    min_pip = float(hq[fn])
        hyper[size] = round(min_pip, 1)

    return {
        "present_counts_states": pc_res["states"],
        "present_counts_mismatches": pc_res["mismatches"],
        "ulp_vectors": n_ulp,
        "ulp_max_overshoot_ma": max_overshoot,
        "ulp_min_cos_theta": round(min_cos, 12),
        "shepperd_matrices": n_mat,
        "shepperd_max_norm_err": max_norm_err,
        "simglove_extreme_poses": 600,
        "hyperextension_20k_min_pip_deg": hyper,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Paper 12 deterministic verification suite.")
    here = Path(__file__).resolve().parent
    paper_dir = here.parent
    parser.add_argument("--glove1-repo", type=Path, default=(paper_dir / "../../../glove1").resolve())
    parser.add_argument("--hand1-repo", type=Path, default=(paper_dir / "../../../tkhand").resolve())
    parser.add_argument("--out", type=Path, default=paper_dir / "figures/data/verification_results.json")
    args = parser.parse_args()

    clang_ver = subprocess.check_output(["clang++", "--version"], text=True).splitlines()[0]

    with tempfile.TemporaryDirectory(prefix="p12_verify_") as td:
        work = Path(td)
        glove_dir = work / "glove1"
        hand_dir = work / "hand1"
        _archive_commit(args.glove1_repo, GLOVE1_PIN, glove_dir)
        _archive_commit(args.hand1_repo, HAND1_PIN, hand_dir)

        sys.path.insert(0, str(glove_dir))
        from app import sim as glove_sim
        from cad import parameters as glove_p
        from tests import test_app as glove_test_app

        # 1. Five-tier sanitizer builds + fixed 235-line replay SHA-256
        fixed_script_base = glove_test_app.replay_script()
        fixed_worn = list(fixed_script_base)
        fixed_exec = ["# execution"] + list(fixed_script_base)
        tier_exes: dict[str, Path] = {}
        batch_cpp = work / "batch_replay.cpp"
        batch_cpp.write_text(BATCH_REPLAY_CPP)
        fixed_shas: dict[str, dict[str, str]] = {}
        fixed_reply_lines: dict[str, int] = {}
        for opt in OPT_LEVELS:
            tag = opt.lstrip("-")
            ht_exe = work / f"host_test_{tag}"
            rp_exe = work / f"firmware_replay_{tag}"
            bt_exe = work / f"batch_replay_{tag}"
            _compile_cpp([glove_dir / "firmware/src/controller.cpp", glove_dir / "tests/firmware_host_test.cpp"], ht_exe, opt)
            _compile_cpp([glove_dir / "firmware/src/controller.cpp", glove_dir / "tests/firmware_replay.cpp"], rp_exe, opt)
            _compile_cpp([glove_dir / "firmware/src/controller.cpp", batch_cpp], bt_exe, opt, includes=[glove_dir / "tests"])
            tier_exes[opt] = bt_exe

            ht_res = subprocess.run([str(ht_exe)], capture_output=True, text=True, check=False)
            assert ht_res.returncode == 0 and not ht_res.stderr.strip(), ht_res.stderr

            for mode, scr in (("worn", fixed_worn), ("execution", fixed_exec)):
                rp_res = subprocess.run([str(rp_exe)], input="\n".join(scr) + "\n", capture_output=True, text=True, check=False)
                assert rp_res.returncode == 0 and not rp_res.stderr.strip(), rp_res.stderr
                digest = hashlib.sha256(rp_res.stdout.encode()).hexdigest()
                fixed_shas.setdefault(mode, {})[opt] = digest
                fixed_reply_lines[mode] = len(rp_res.stdout.splitlines())

        assert len(set(fixed_shas["worn"].values())) == 1
        assert len(set(fixed_shas["execution"].values())) == 1
        worn_sha = next(iter(fixed_shas["worn"].values()))
        exec_sha = next(iter(fixed_shas["execution"].values()))
        assert worn_sha.startswith("d231aa74e60d9b12"), worn_sha
        assert exec_sha.startswith("632a5fcc61a94c93"), exec_sha

        # 2. Vendored 7-seed differential replay (exact seeds from tests/test_audit_20261207_fw_app.py:3561)
        seven_scripts: list[list[str]] = []
        N = len(glove_p.JOINTS)
        for seed in (0, 1, 7, 42, 99, 248, 399):
            rng = np.random.default_rng(seed)
            fuzz: list[str] = []
            if seed in (7, 248):
                fuzz.append("# start 4294967200")
            if seed % 2 == 1:
                fuzz.append("# execution")
            fuzz += ["V", "Q", "E"]
            for step in range(80):
                choice = int(rng.integers(0, 8))
                if choice in (0, 1, 2):
                    vals = [
                        f"{int(rng.integers(-60, 61)) + int(rng.integers(0, 10)) * 0.1 + 0.05:.2f}"
                        if rng.random() < 0.5
                        else f"{rng.uniform(-90, 90):.2f}"
                        for _ in range(N)
                    ]
                    fuzz.append("P " + " ".join(vals))
                elif choice in (3, 4):
                    vals = [f"{rng.uniform(-400, 400):.1f}" for _ in range(N)]
                    fuzz.append("T " + " ".join(vals))
                elif choice == 5:
                    fuzz.append(f"! {int(rng.integers(0, N))} {2048 + int(rng.integers(-500, 500))}")
                elif choice == 6:
                    fuzz += ["Q", "H"]
                else:
                    fuzz += ["X", "Z", "E"]
                fuzz.append(f"@ {int(rng.choice([10, 10, 20, 40, 120]))}")
                if step % 29 == 28:
                    fuzz += ["~ 0", "@ 20", "Q", "~ 1", "@ 20", "E"]
            seven_scripts.append(fuzz)
        seven_py = _run_py_batch(seven_scripts, glove_sim, glove_p)
        seven_cpp = _run_cpp_batch(tier_exes["-O2"], seven_scripts)
        seven_stats = _compare_and_tally(seven_cpp, seven_py, seven_scripts)

        # 3. Campaign A: 1,500 grammar scripts across all 5 optimization tiers
        grammar_scripts = _generate_grammar_scripts(1500, seed_offset=0)
        grammar_py = _run_py_batch(grammar_scripts, glove_sim, glove_p)
        grammar_stats = None
        for opt in OPT_LEVELS:
            cpp_out = _run_cpp_batch(tier_exes[opt], grammar_scripts)
            st = _compare_and_tally(cpp_out, grammar_py, grammar_scripts)
            if grammar_stats is None:
                grammar_stats = st
            else:
                assert st["replies"] == grammar_stats["replies"]
        assert grammar_stats is not None
        grammar_stats["opt_tiers"] = list(OPT_LEVELS)
        grammar_stats["total_build_scripts"] = grammar_stats["scripts"] * len(OPT_LEVELS)
        grammar_stats["total_build_replies"] = grammar_stats["replies"] * len(OPT_LEVELS)

        # 4. Campaign B: 600 fault-injection scripts (all 5 FakeBus fault mechanisms)
        fault_scripts = _generate_fault_scripts(600, seed_offset=10000)
        fault_py = _run_py_batch(fault_scripts, glove_sim, glove_p)
        fault_cpp = _run_cpp_batch(tier_exes["-O2"], fault_scripts)
        fault_stats = _compare_and_tally(fault_cpp, fault_py, fault_scripts)

        # 5. Campaign C: 120 wraparound & boundary scripts
        wrap_scripts = _generate_wrap_scripts(120)
        wrap_py = _run_py_batch(wrap_scripts, glove_sim, glove_p)
        wrap_cpp = _run_cpp_batch(tier_exes["-O2"], wrap_scripts)
        wrap_stats = _compare_and_tally(wrap_cpp, wrap_py, wrap_scripts)

        # 6. Campaign D: Oracle sensitivity (2 deliberate faults in SimController)
        probe_scripts = grammar_scripts[:20] + fault_scripts[:20]
        probe_cpp = _run_cpp_batch(tier_exes["-O2"], probe_scripts)
        oracle_caught = 0
        for fmode in ("wrong_cap", "skip_bus_release"):
            bad_py = _run_py_batch(probe_scripts, glove_sim, glove_p, fault_mode=fmode)
            if bad_py != probe_cpp:
                oracle_caught += 1
        assert oracle_caught == 2

        # 7. Framing & transport fuzz (ReplyTx 10,000 ops + dxl2 5,000 packets)
        ff_cpp = work / "framing_fuzz.cpp"
        ff_cpp.write_text(FRAMING_FUZZ_CPP)
        ff_exe = work / "framing_fuzz"
        _compile_cpp([ff_cpp], ff_exe, "-O2", includes=[glove_dir])
        ff_out = subprocess.run([str(ff_exe)], capture_output=True, text=True, check=False)
        assert ff_out.returncode == 0 and not ff_out.stderr.strip(), ff_out.stderr
        framing_stats = json.loads(ff_out.stdout)
        assert framing_stats["forged_or_spliced"] == 0
        assert framing_stats["dxl_false_accepts"] == 0
        assert framing_stats["lines_queued"] == (
            framing_stats["frames_delivered"] + framing_stats["total_dropped"]
        )
        assert framing_stats["total_dropped"] == (
            framing_stats["clean_whole_line_drops"] + framing_stats["poisoned_partial_drops"]
        )
        assert framing_stats["dxl2_packets"] == (
            framing_stats["dxl_valid_accepted"] + framing_stats["dxl_rejected_corrupt_or_echo"]
        )

        # 8. Numeric sweeps, startup exception injection, hand1 parity, mutations
        numeric_stats = _run_numeric_sweeps(glove_dir, work)
        startup_stats = _run_startup_exception_injection(glove_dir)
        hand1_stats = _run_hand1_parity(hand_dir, work)
        mutation_stats = _run_mutations(glove_dir, hand_dir, work)

    results = {
        "schema": "p12-verification-results/1",
        "glove1_pin": GLOVE1_PIN,
        "hand1_pin": HAND1_PIN,
        "compiler": clang_ver,
        "five_tier_sanitizers": {
            "opt_levels": list(OPT_LEVELS),
            "fixed_replay_input_lines_per_mode": len(fixed_worn),
            "fixed_replay_reply_lines_per_mode": fixed_reply_lines["worn"],
            "worn_sha256": worn_sha,
            "execution_sha256": exec_sha,
            "all_tiers_identical": True,
        },
        "vendored_seven_seeds": seven_stats,
        "grammar_five_tier": grammar_stats,
        "fault_injection": fault_stats,
        "wraparound_boundary": wrap_stats,
        "oracle_sensitivity": {"seeded": 2, "caught": oracle_caught},
        "framing_fuzz": framing_stats,
        "numeric_sweeps": numeric_stats,
        "startup_exception_injection": startup_stats,
        "cross_repo_hand1_parity": hand1_stats,
        "safety_mutations": mutation_stats,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {args.out}")
    print(f"  grammar_five_tier: {grammar_stats['replies']:,} replies/tier x 5 = {grammar_stats['total_build_replies']:,}")
    print(f"  fault_injection:   {fault_stats['replies']:,} replies, {fault_stats['fault_directives']:,} fault directives, {fault_stats['truth_dumps']:,} truth dumps")
    print(f"  wraparound:        {wrap_stats['replies']:,} replies across {wrap_stats['scripts']} scripts")
    print(f"  vendored_7_seeds:  {seven_stats['replies']:,} replies across {seven_stats['scripts']} scripts")
    print(f"  framing_fuzz:      {framing_stats['tx_ops']:,} ReplyTx ops ({framing_stats['lines_queued']} queued = {framing_stats['frames_delivered']} delivered + {framing_stats['clean_whole_line_drops']} clean + {framing_stats['poisoned_partial_drops']} poisoned drops) + {framing_stats['dxl2_packets']:,} dxl2 pkts")
    print(f"  numeric_sweeps:    present_counts={numeric_stats['present_counts_states']:,} (0 mm), ulp={numeric_stats['ulp_vectors']:,} (max_over={numeric_stats['ulp_max_overshoot_ma']}), shepperd={numeric_stats['shepperd_matrices']:,}, hyper={numeric_stats['hyperextension_20k_min_pip_deg']}")
    print(f"  startup_exc:       {startup_stats['passed']}/{startup_stats['cases']}")
    print(f"  hand1_parity:      53-cmd={hand1_stats['cmd_53_mismatches']} mm, 2000-step={hand1_stats['steps_2000_mismatches']} mm (max_diff={hand1_stats['steps_2000_max_diff_deg']} deg)")
    print(f"  mutations:         C++ {mutation_stats['cpp_killed']}/{mutation_stats['cpp_total']}, Python {mutation_stats['py_killed']}/{mutation_stats['py_total']}")


if __name__ == "__main__":
    main()
