#!/usr/bin/env python3
"""
Automated pre-grinder bench test runner for Smart Grind-by-Weight (ESP32-S3).

Runs directly on the host computer connected to the Waveshare ESP32-S3 board
(no mains power / no grinder motor required). Uses only Python 3 stdlib for
all HTTP & WebSocket checks, plus optional `pyserial` for USB Serial capture.

Examples:
  # 1. Flash V2 over USB, inspect boot logs, auto-detect IP, run all API/WS checks
  python3 tools/bench_test.py --flash --hardware v2

  # 2. Board already flashed & on Wi-Fi — run all HTTP + WebSocket checks
  python3 tools/bench_test.py --host smartgrind.local
  python3 tools/bench_test.py --host 192.168.1.42

  # 3. Capture USB Serial boot logs only (no Wi-Fi yet)
  python3 tools/bench_test.py --serial /dev/ttyACM0 --skip-network
"""

from __future__ import annotations

import argparse
import base64
import datetime
import json
import os
import platform
import re
import socket
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[1]

CRASH_PATTERNS = (
    "Guru Meditation Error",
    "Backtrace:",
    "Brownout detector was triggered",
    "Task watchdog got triggered",
    "CORRUPT HEAP",
    "LittleFS Mount Failed",
    "Failed to mount LittleFS",
)

WARN_PATTERNS = (
    "HX711 sample rate detected",
    "near ADC rail",
    "Failed to open adaptive coast NVS",
)


@dataclass
class CheckResult:
    name: str
    status: str  # PASS | WARN | FAIL | SKIP
    detail: str


class BenchRunner:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.results: list[CheckResult] = []
        raw_host = args.host.strip() if args.host else None
        if raw_host:
            if raw_host.startswith("http://"):
                raw_host = raw_host[len("http://") :]
            raw_host = raw_host.rstrip("/")
        self.host: Optional[str] = raw_host
        self._resolved_host_for: Optional[str] = None
        self._resolved_target: Optional[tuple[str, int, str]] = None

    def record(self, name: str, status: str, detail: str) -> None:
        self.results.append(CheckResult(name, status, detail))
        icon = {"PASS": "[PASS]", "WARN": "[WARN]", "FAIL": "[FAIL]", "SKIP": "[SKIP]"}[status]
        print(f"  {icon} {name}: {detail}")

    # ------------------------------------------------------------------
    # Step 1: Optional USB Flash
    # ------------------------------------------------------------------
    def run_usb_flash(self) -> bool:
        if not self.args.flash:
            return True
        if not self.args.hardware:
            self.record("USB Flash", "FAIL", "--hardware v1 or v2 is required with --flash")
            return False

        env_name = (
            "waveshare-esp32s3-touch-amoled-164-v2"
            if self.args.hardware == "v2"
            else "waveshare-esp32s3-touch-amoled-164"
        )
        py = (
            ROOT / "tools/venv/Scripts/python.exe"
            if platform.system() == "Windows"
            else ROOT / "tools/venv/bin/python3"
        )
        python_exe = str(py) if py.exists() else sys.executable
        cmd = [python_exe, "-m", "platformio", "run", "-e", env_name, "-t", "upload"]
        if self.args.serial:
            cmd.extend(["--upload-port", self.args.serial])

        build_env = os.environ.copy()
        build_env.setdefault("PYTHONUTF8", "1")
        build_env.setdefault("PYTHONIOENCODING", "utf-8")
        cache_override = build_env.get("SMART_GRIND_BUILD_CACHE_DIR")
        if cache_override:
            cache_base = Path(cache_override)
        elif not build_env.get("PLATFORMIO_BUILD_CACHE_DIR"):
            if platform.system() == "Windows":
                cache_root = Path(build_env.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
            else:
                cache_root = Path(build_env.get("XDG_CACHE_HOME", Path.home() / ".cache"))
            cache_base = cache_root / "smart-grind-by-weight" / "platformio-build-cache"
        else:
            cache_base = Path(build_env["PLATFORMIO_BUILD_CACHE_DIR"])
        # Keep V1 and V2 PlatformIO object caches strictly separate.
        cache_dir = cache_base if cache_base.name == env_name else (cache_base / env_name)
        build_env["PLATFORMIO_BUILD_CACHE_DIR"] = str(cache_dir)

        print(f"\n=== Flashing {self.args.hardware.upper()} ({env_name}) via USB ===")
        print(f"Cache dir: {build_env['PLATFORMIO_BUILD_CACHE_DIR']}")
        print("Running:", " ".join(cmd))
        try:
            subprocess.run(cmd, cwd=str(ROOT), env=build_env, check=True)
            self.record("USB Flash", "PASS", f"Flashed hardware={self.args.hardware} ({env_name})")
            return True
        except subprocess.CalledProcessError as exc:
            self.record("USB Flash", "FAIL", f"PlatformIO upload exited with code {exc.returncode}")
            return False

    # ------------------------------------------------------------------
    # Step 2: Optional USB Serial Boot Log Capture & Auto-IP Detection
    # ------------------------------------------------------------------
    def _detect_serial_port(self) -> Optional[str]:
        if self.args.serial:
            return self.args.serial
        try:
            import serial.tools.list_ports  # type: ignore
        except ImportError:
            return None
        for p in serial.tools.list_ports.comports():
            desc = f"{p.device} {p.description} {p.hwid}".lower()
            if any(tok in desc for tok in ("esp32", "usb jtag", "ch340", "cp210", "ttyacm", "ttyusb", "usbmodem")):
                return p.device
        return None

    def run_serial_boot_check(self) -> None:
        if not self.args.serial and not self.args.flash:
            return
        try:
            import serial  # type: ignore
        except ImportError:
            self.record("Serial Boot Log", "SKIP", "pyserial not installed (run inside tools/venv or pip install pyserial)")
            return

        port = self._detect_serial_port()
        if not port:
            self.record("Serial Boot Log", "WARN", "No ESP32 USB serial port auto-detected; pass --serial <port>")
            return

        print(f"\n=== Capturing USB Serial boot log on {port} ({self.args.serial_seconds}s) ===")
        lines: list[str] = []
        try:
            with serial.Serial(port, baudrate=115200, timeout=0.25) as ser:
                deadline = time.monotonic() + self.args.serial_seconds
                while time.monotonic() < deadline:
                    raw = ser.readline()
                    if not raw:
                        continue
                    line = raw.decode("utf-8", errors="replace").rstrip()
                    if line:
                        lines.append(line)
                        if self.args.verbose:
                            print("  | " + line)
        except Exception as exc:
            self.record("Serial Boot Log", "FAIL", f"Could not read {port}: {exc}")
            return

        joined = "\n".join(lines)
        crashes = [pat for pat in CRASH_PATTERNS if pat in joined]
        warns = [pat for pat in WARN_PATTERNS if pat in joined]

        if not self.host:
            m_ip = re.search(r"http://([0-9]{1,3}(?:\.[0-9]{1,3}){3})", joined)
            if not m_ip:
                m_ip = re.search(r"\bIP(?:\s+address)?[:=]\s*([0-9]{1,3}(?:\.[0-9]{1,3}){3})", joined, re.I)
            if m_ip:
                self.host = m_ip.group(1)
                print(f"  [INFO] Auto-detected device IP from serial: {self.host}")

        if crashes:
            self.record("Serial Boot Log", "FAIL", f"Crash/mount error detected: {', '.join(crashes)}")
        elif warns:
            self.record("Serial Boot Log", "WARN", f"Captured {len(lines)} lines; warnings: {', '.join(warns)}")
        elif lines:
            self.record("Serial Boot Log", "PASS", f"Captured {len(lines)} clean serial lines (no crash/panic)")
        else:
            self.record("Serial Boot Log", "WARN", f"0 lines received on {port} (press Reset on board or check port)")

    # ------------------------------------------------------------------
    # Host Resolution & HTTP Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_host(host: str) -> tuple[str, int, str]:
        if host.startswith("["):
            end = host.find("]")
            if end != -1:
                host_part = host[1:end]
                rest = host[end + 1 :]
                port_str = rest[1:] if rest.startswith(":") else ""
                return host_part, (int(port_str) if port_str else 80), port_str
        if host.count(":") > 1:
            return host, 80, ""
        host_part, _, port_str = host.partition(":")
        return host_part, (int(port_str) if port_str else 80), port_str

    def _resolve_connect_target(self) -> tuple[str, int, str]:
        assert self.host
        if self._resolved_host_for == self.host and self._resolved_target is not None:
            return self._resolved_target
        host_part, port, port_str = self._parse_host(self.host)
        connect_host = host_part
        # Prefer IPv4 for hostnames (e.g. smartgrind.local on macOS where IPv6
        # link-local mDNS results can fail with Errno 65: No route to host).
        if not self.host.startswith("["):
            try:
                infos = socket.getaddrinfo(host_part, port, socket.AF_INET, socket.SOCK_STREAM)
                if infos:
                    connect_host = str(infos[0][4][0])
            except OSError:
                pass
        self._resolved_host_for = self.host
        self._resolved_target = (connect_host, port, port_str)
        return self._resolved_target

    def _connect_authority(self) -> str:
        connect_host, _, port_str = self._resolve_connect_target()
        if ":" in connect_host and not connect_host.startswith("["):
            connect_host = f"[{connect_host}]"
        return f"{connect_host}:{port_str}" if port_str else connect_host

    def _http(
        self,
        method: str,
        path: str,
        *,
        body: Optional[bytes] = None,
        content_type: Optional[str] = None,
        include_origin: bool = True,
        origin: Optional[str] = None,
        timeout: float = 6.0,
    ) -> tuple[int, str]:
        assert self.host
        url = f"http://{self._connect_authority()}{path}"
        headers: dict[str, str] = {"Host": self.host}
        if origin is not None:
            headers["Origin"] = origin
        elif include_origin:
            headers["Origin"] = f"http://{self.host}"
        if content_type:
            headers["Content-Type"] = content_type
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode("utf-8", errors="replace")

    # ------------------------------------------------------------------
    # Pure-stdlib RFC6455 WebSocket Client (/ws)
    # ------------------------------------------------------------------
    def _ws_exchange(self, send_payload: Optional[dict[str, Any]] = None, timeout: float = 5.0) -> list[dict[str, Any]]:
        assert self.host
        connect_host, port, _ = self._resolve_connect_target()
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET /ws HTTP/1.1\r\n"
            f"Host: {self.host}\r\n"
            f"Origin: http://{self.host}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode("ascii")

        def send_text(sock: socket.socket, text: str) -> None:
            data = text.encode("utf-8")
            mask = os.urandom(4)
            header = bytearray([0x81])
            n = len(data)
            if n < 126:
                header.append(0x80 | n)
            elif n < 65536:
                header.append(0x80 | 126)
                header.extend(struct.pack("!H", n))
            else:
                header.append(0x80 | 127)
                header.extend(struct.pack("!Q", n))
            header.extend(mask)
            masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            sock.sendall(bytes(header) + masked)

        leftover = bytearray()

        def recv_exact(sock: socket.socket, n: int) -> bytes:
            while len(leftover) < n:
                chunk = sock.recv(max(4096, n - len(leftover)))
                if not chunk:
                    raise EOFError("WebSocket closed")
                leftover.extend(chunk)
            out = bytes(leftover[:n])
            del leftover[:n]
            return out

        def recv_frame(sock: socket.socket) -> Optional[str]:
            b1, b2 = recv_exact(sock, 2)
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", recv_exact(sock, 2))[0]
            elif length == 127:
                length = struct.unpack("!Q", recv_exact(sock, 8))[0]
            mask = recv_exact(sock, 4) if masked else b""
            payload = recv_exact(sock, length)
            if masked:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if opcode == 0x1:
                return payload.decode("utf-8", errors="replace")
            if opcode == 0x8:
                return None
            return ""

        messages: list[dict[str, Any]] = []
        with socket.create_connection((connect_host, port), timeout=timeout) as sock:
            sock.settimeout(timeout)
            sock.sendall(handshake)
            resp = b""
            while b"\r\n\r\n" not in resp:
                chunk = sock.recv(1024)
                if not chunk:
                    raise RuntimeError("Empty WebSocket handshake response")
                resp += chunk
            head, tail = resp.split(b"\r\n\r\n", 1)
            leftover.extend(tail)
            first_line = head.split(b"\r\n", 1)[0].decode("ascii", errors="replace")
            if "101" not in first_line:
                raise RuntimeError(f"WebSocket handshake failed: {first_line}")

            if send_payload is not None:
                send_text(sock, json.dumps(send_payload))

            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                txt = recv_frame(sock)
                if txt is None:
                    break
                if not txt:
                    continue
                try:
                    msg = json.loads(txt)
                    messages.append(msg)
                    if send_payload is None:
                        break
                    if msg.get("type") == "ack" or "accepted" in msg:
                        break
                except json.JSONDecodeError:
                    pass
        return messages

    # ------------------------------------------------------------------
    # Step 3: Automated Network / API / WebSocket Checks
    # ------------------------------------------------------------------
    def run_network_checks(self) -> None:
        if self.args.skip_network:
            return
        if not self.host:
            self.host = "smartgrind.local"
            print(f"\n[INFO] No --host provided; defaulting to {self.host}")

        resolved_host, _, _ = self._resolve_connect_target()
        host_part, _, _ = self._parse_host(self.host)
        resolved_note = f" (IPv4 {resolved_host})" if resolved_host != host_part else ""
        print(f"\n=== Running Automated Bench API & WebSocket Checks against http://{self.host}{resolved_note} ===")

        # 1. Smart Grind Studio HTML
        try:
            code, html = self._http("GET", "/")
            ok = code == 200 and "Smart Grind" in html and "History &amp; Coffee Stats" in html
            self.record(
                "Web Studio (GET /)",
                "PASS" if ok else "FAIL",
                f"HTTP {code}, {len(html)} bytes" + ("" if ok else " (missing expected Studio markers)"),
            )
        except Exception as exc:
            self.record("Web Studio (GET /)", "FAIL", f"Unreachable: {exc}")
            return

        # 2. Device Status
        try:
            code, body = self._http("GET", "/api/v1/status")
            data = json.loads(body) if code == 200 else {}
            device = data.get("device") if isinstance(data.get("device"), dict) else {}
            fw = data.get("firmware") if isinstance(data.get("firmware"), dict) else {}
            net = data.get("network") if isinstance(data.get("network"), dict) else {}
            sys_info = data.get("system") if isinstance(data.get("system"), dict) else {}
            hw_rev = device.get("hardware_revision")
            fw_ver = fw.get("version")
            fw_build = fw.get("build")
            ip = net.get("ip")
            free_internal = sys_info.get("free_internal_heap")
            free_psram = sys_info.get("free_psram")
            ok = (
                code == 200
                and hw_rev is not None
                and fw_ver is not None
                and fw_build is not None
                and ip is not None
                and free_internal is not None
                and free_psram is not None
            )
            detail = (
                f"HTTP {code} · fw={fw_ver} (build {fw_build}) hw={hw_rev} ip={ip} "
                f"internal_heap={free_internal}B psram={free_psram}B"
                if ok
                else f"HTTP {code}: {body[:160]}"
            )
            self.record("Status (GET /api/v1/status)", "PASS" if ok else "FAIL", detail)
        except Exception as exc:
            self.record("Status (GET /api/v1/status)", "FAIL", str(exc))

        # 3. Diagnostic Logs
        try:
            code, logs = self._http("GET", "/api/v1/logs")
            crashes = [p for p in CRASH_PATTERNS if p in logs]
            warns = [p for p in WARN_PATTERNS if p in logs]
            if code != 200:
                self.record("Logs (GET /api/v1/logs)", "FAIL", f"HTTP {code}")
            elif crashes:
                self.record("Logs (GET /api/v1/logs)", "FAIL", f"Crash pattern in logs: {', '.join(crashes)}")
            elif warns:
                self.record("Logs (GET /api/v1/logs)", "WARN", f"{len(logs)}B · warnings: {', '.join(warns)}")
            else:
                self.record("Logs (GET /api/v1/logs)", "PASS", f"{len(logs)}B clean diagnostic buffer")
        except Exception as exc:
            self.record("Logs (GET /api/v1/logs)", "FAIL", str(exc))

        # 4. Settings Schema (including manual_hold_mode & grind_layout)
        try:
            code, body = self._http("GET", "/api/v1/settings")
            data = json.loads(body) if code == 200 else {}
            has_keys = all(k in data for k in ("profiles", "swipe_enabled", "manual_hold_mode", "display"))
            layout = data.get("display", {}).get("grind_layout")
            self.record(
                "Settings (GET /api/v1/settings)",
                "PASS" if (code == 200 and has_keys) else "FAIL",
                f"HTTP {code} · manual_hold={data.get('manual_hold_mode')} layout={layout} profiles={len(data.get('profiles', []))}",
            )
        except Exception as exc:
            self.record("Settings (GET /api/v1/settings)", "FAIL", str(exc))

        # 5. Safety Config + Origin CSRF & Bounds Guard (non-destructive)
        safety_data: dict[str, Any] = {}
        try:
            code, body = self._http("GET", "/api/v1/safety")
            safety_data = json.loads(body) if code == 200 else {}
            adaptive_coast = (
                safety_data.get("adaptive_coast")
                if isinstance(safety_data.get("adaptive_coast"), dict)
                else {}
            )
            coast_ms = adaptive_coast.get(
                "learned_coast_time_ms",
                safety_data.get("learned_coast_time_ms"),
            )
            ok = code == 200 and "remote_max_weight_g" in safety_data and "require_cup_on_remote" in safety_data
            self.record(
                "Safety GET (/api/v1/safety)",
                "PASS" if ok else "FAIL",
                f"HTTP {code} · require_cup={safety_data.get('require_cup_on_remote')} max_g={safety_data.get('remote_max_weight_g')} coast_ms={coast_ms}",
            )

            # Verify cross-origin POST is blocked with 403
            c403, _ = self._http(
                "POST",
                "/api/v1/safety",
                body=b'{"remote_max_weight_g":30}',
                content_type="application/json",
                origin="http://evil.example",
            )
            self.record(
                "Safety CSRF Origin Guard",
                "PASS" if c403 == 403 else "FAIL",
                f"Cross-origin POST (Origin: http://evil.example) returned HTTP {c403} (expected 403)",
            )

            # Verify invalid out-of-range weight is rejected with 400
            c400, _ = self._http(
                "POST",
                "/api/v1/safety",
                body=b'{"remote_max_weight_g":999}',
                content_type="application/json",
                include_origin=True,
            )
            self.record(
                "Safety Bounds Guard",
                "PASS" if c400 == 400 else "FAIL",
                f"POST remote_max_weight_g=999 returned HTTP {c400} (expected 400)",
            )
        except Exception as exc:
            self.record("Safety API (/api/v1/safety)", "FAIL", str(exc))

        # 6. Reboot Endpoint CSRF Guard (non-destructive)
        try:
            c403, _ = self._http(
                "POST",
                "/api/v1/reboot",
                body=b"",
                origin="http://evil.example",
            )
            self.record(
                "Reboot CSRF Guard (POST /api/v1/reboot)",
                "PASS" if c403 == 403 else "FAIL",
                f"Cross-origin POST (Origin: http://evil.example) returned HTTP {c403} (expected 403)",
            )
        except Exception as exc:
            self.record("Reboot CSRF Guard (POST /api/v1/reboot)", "FAIL", str(exc))

        # 7. Lifetime Stats Endpoint (/api/v1/stats)
        try:
            code, body = self._http("GET", "/api/v1/stats")
            data = json.loads(body) if code == 200 else {}
            ok = code == 200 and all(k in data for k in ("total_grinds", "total_weight_kg", "motor_runtime_sec"))
            self.record(
                "Lifetime Stats (GET /api/v1/stats)",
                "PASS" if ok else "FAIL",
                f"HTTP {code} · grinds={data.get('total_grinds')} total_kg={data.get('total_weight_kg')} motor_s={data.get('motor_runtime_sec')}",
            )
        except Exception as exc:
            self.record("Lifetime Stats (GET /api/v1/stats)", "FAIL", str(exc))

        # 8. History Archive (/api/v1/history)
        try:
            code, body = self._http("GET", "/api/v1/history")
            data = json.loads(body) if code == 200 else {}
            ok = code == 200 and isinstance(data.get("sessions"), list)
            self.record(
                "History (GET /api/v1/history)",
                "PASS" if ok else "FAIL",
                f"HTTP {code} · {len(data.get('sessions', []))} saved sessions",
            )
        except Exception as exc:
            self.record("History (GET /api/v1/history)", "FAIL", str(exc))

        # 9. Morning Note Status + Clock Sync (/api/v1/note & /api/v1/note/clock)
        try:
            code, body = self._http("GET", "/api/v1/note")
            data = json.loads(body) if code == 200 else {}
            ok = code == 200 and "has_image" in data
            self.record(
                "Morning Note (GET /api/v1/note)",
                "PASS" if ok else "FAIL",
                f"HTTP {code} · has_image={data.get('has_image')} clock_synced={data.get('clock_synced')}",
            )

            epoch = int(time.time())
            local_now = datetime.datetime.now().astimezone()
            tz_offset_min = int((local_now.utcoffset() or datetime.timedelta()).total_seconds() // 60)
            form = urllib.parse.urlencode({"epoch": str(epoch), "tz_offset_min": str(tz_offset_min)}).encode("ascii")
            c_clk, clk_body = self._http(
                "POST",
                "/api/v1/note/clock",
                body=form,
                content_type="application/x-www-form-urlencoded",
                include_origin=True,
            )
            clk_data = json.loads(clk_body) if c_clk == 200 else {}
            ok_clk = c_clk == 200 and bool(clk_data.get("clock_synced"))
            self.record(
                "Note Clock Sync (POST /api/v1/note/clock)",
                "PASS" if ok_clk else "FAIL",
                f"HTTP {c_clk} · tz_offset_min={tz_offset_min} clock_synced={clk_data.get('clock_synced')}",
            )
        except Exception as exc:
            self.record("Morning Note API", "FAIL", str(exc))

        # 10. Live WebSocket Telemetry (/ws)
        try:
            msgs = self._ws_exchange(timeout=5.0)
            if msgs:
                m = msgs[0]
                grind = m.get("grind") if isinstance(m.get("grind"), dict) else {}
                scale = m.get("scale") if isinstance(m.get("scale"), dict) else {}
                phase = grind.get("phase", m.get("phase"))
                mode = grind.get("mode", m.get("mode"))
                weight = scale.get("weight", scale.get("weight_g", m.get("weight")))
                cup_status = scale.get("cup_status")
                if cup_status is not None:
                    scale_ok = cup_status != "scale_unstable"
                else:
                    scale_ok = not m.get("scale_fault", False)
                ok = phase is not None and weight is not None and mode is not None
                self.record(
                    "WebSocket Telemetry (/ws)",
                    "PASS" if ok else "FAIL",
                    f"phase={phase} weight={weight}g mode={mode} scale_ok={scale_ok} cup_status={cup_status}",
                )
            else:
                self.record("WebSocket Telemetry (/ws)", "FAIL", "Connected but received 0 telemetry frames")
        except Exception as exc:
            self.record("WebSocket Telemetry (/ws)", "FAIL", str(exc))

        # 11. Optional Cup-Interlock Refusal Test over /ws
        if self.args.test_cup_interlock:
            if not safety_data.get("require_cup_on_remote"):
                self.record(
                    "Cup Interlock Refusal (/ws)",
                    "SKIP",
                    "require_cup_on_remote is OFF; enable it first to test refusal with empty scale",
                )
            else:
                try:
                    msgs = self._ws_exchange(
                        send_payload={"type": "command", "action": "start", "rid": 9901, "target_weight": 18.0},
                        timeout=4.0,
                    )
                    ack = next((x for x in msgs if x.get("type") == "ack" or "accepted" in x), None)
                    if ack and ack.get("action") == "start" and ack.get("accepted") is False:
                        self.record(
                            "Cup Interlock Refusal (/ws)",
                            "PASS",
                            f"Refused cleanly: reason={ack.get('reason')}",
                        )
                    else:
                        self.record("Cup Interlock Refusal (/ws)", "FAIL", f"Unexpected WS response: {msgs}")
                except Exception as exc:
                    self.record("Cup Interlock Refusal (/ws)", "FAIL", str(exc))

    def print_summary(self) -> int:
        passes = sum(1 for r in self.results if r.status == "PASS")
        warns = sum(1 for r in self.results if r.status == "WARN")
        fails = sum(1 for r in self.results if r.status == "FAIL")
        skips = sum(1 for r in self.results if r.status == "SKIP")
        print("\n=== Bench Test Summary ===")
        print(f"  PASS: {passes}  |  WARN: {warns}  |  FAIL: {fails}  |  SKIP: {skips}")
        print("\nManual visual checks remaining on the desk (see docs/BENCH_TESTING.md):")
        print("  1. Power-cycle USB & verify relay output stays completely OFF during boot.")
        print("  2. Verify AMOLED touch accuracy, Portafilter screen, and Morning Note preview.")
        print("  3. If HX711 is wired: verify tare/calibration stability and '+' pulse button on cup lift.")
        return 1 if fails else 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Automated Smart Grind-by-Weight bench tester")
    parser.add_argument("--flash", action="store_true", help="Flash firmware over USB before testing")
    parser.add_argument("--hardware", choices=("v1", "v2"), help="Hardware revision (required with --flash)")
    parser.add_argument("--serial", help="Serial port (e.g. /dev/ttyACM0 or COM5)")
    parser.add_argument("--serial-seconds", type=float, default=10.0, help="Seconds to capture boot serial log")
    parser.add_argument("--host", help="Device IP or hostname (default: auto from serial or smartgrind.local)")
    parser.add_argument("--skip-network", action="store_true", help="Skip HTTP/WebSocket tests (USB serial only)")
    parser.add_argument(
        "--test-cup-interlock",
        action="store_true",
        help="Send a remote start over /ws with empty scale to verify Cup Interlock refusal",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Print all captured serial lines")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    runner = BenchRunner(args)
    if not runner.run_usb_flash():
        return runner.print_summary()
    runner.run_serial_boot_check()
    runner.run_network_checks()
    return runner.print_summary()


if __name__ == "__main__":
    raise SystemExit(main())
