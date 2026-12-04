import time
import socket
import argparse
from collections import deque
from dataclasses import dataclass, asdict
import json


@dataclass
class TelemetryEvent:
    timestamp_ns: int
    tick_id: int
    frame_time_ms: float
    jitter_ms: float
    status: str


class RingBufferLogger:
    """Fixed-size lock-free style ring buffer for low-overhead local telemetry."""

    def __init__(self, capacity: int = 1024):
        self.capacity = capacity
        self._buffer = deque(maxlen=capacity)

    def push(self, event: TelemetryEvent) -> None:
        self._buffer.append(event)

    def snapshot(self) -> list[dict]:
        return [asdict(item) for item in self._buffer]

    def __len__(self) -> int:
        return len(self._buffer)


def run_tick_inspector(target_hz: int = 60, samples: int = 10) -> list[TelemetryEvent]:
    """Measures local execution loop precision and tick-rate drift."""
    target_interval = 1.0 / target_hz
    logger = RingBufferLogger(capacity=samples)
    last_time = time.perf_counter()

    for tick in range(1, samples + 1):
        time.sleep(target_interval)
        now = time.perf_counter()
        elapsed_ms = (now - last_time) * 1000.0
        expected_ms = target_interval * 1000.0
        jitter_ms = abs(elapsed_ms - expected_ms)
        status = "OK" if jitter_ms < 2.5 else "DRIFT_WARN"

        event = TelemetryEvent(
            timestamp_ns=time.time_ns(),
            tick_id=tick,
            frame_time_ms=round(elapsed_ms, 3),
            jitter_ms=round(jitter_ms, 3),
            status=status,
        )
        logger.push(event)
        last_time = now

    return list(logger._buffer)


def probe_local_socket(host: str = "127.0.0.1", port: int = 8080, timeout: float = 0.5) -> dict:
    """Checks local TCP port responsiveness for local-first server diagnostics."""
    start = time.perf_counter()
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect((host, port))
        latency_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return {"host": host, "port": port, "reachable": True, "latency_ms": latency_ms}
    except OSError:
        return {"host": host, "port": port, "reachable": False, "latency_ms": None}
    finally:
        sock.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="vespera-cli",
        description="Vespera Core — Lightweight local-first runtime & tick-rate inspector",
    )
    parser.add_argument("--hz", type=int, default=60, help="Target tick rate in Hz (default: 60)")
    parser.add_argument("--samples", type=int, default=5, help="Number of ticks to sample (default: 5)")
    parser.add_argument("--json", action="store_true", help="Output telemetry as JSON")
    args = parser.parse_args()

    events = run_tick_inspector(target_hz=args.hz, samples=args.samples)

    if args.json:
        print(json.dumps([asdict(e) for e in events], indent=2))
    else:
        print(f"[vespera-cli] Sampling {args.samples} ticks @ {args.hz}Hz...")
        for e in events:
            print(
                f"  Tick #{e.tick_id:02d} | Frame: {e.frame_time_ms:6.3f}ms | "
                f"Jitter: {e.jitter_ms:5.3f}ms | [{e.status}]"
            )


if __name__ == "__main__":
    main()
