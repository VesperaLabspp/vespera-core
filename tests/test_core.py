import unittest
from src.vespera_core import RingBufferLogger, TelemetryEvent, run_tick_inspector, probe_local_socket


class TestVesperaCore(unittest.TestCase):
    def test_ring_buffer_capacity(self):
        buf = RingBufferLogger(capacity=3)
        for i in range(5):
            buf.push(TelemetryEvent(timestamp_ns=i, tick_id=i, frame_time_ms=16.6, jitter_ms=0.1, status="OK"))
        self.assertEqual(len(buf), 3)
        self.assertEqual(buf.snapshot()[0]["tick_id"], 2)

    def test_tick_inspector_returns_exact_samples(self):
        events = run_tick_inspector(target_hz=100, samples=4)
        self.assertEqual(len(events), 4)
        self.assertTrue(all(e.frame_time_ms > 0 for e in events))

    def test_probe_closed_port_gracefully(self):
        result = probe_local_socket(host="127.0.0.1", port=59999, timeout=0.1)
        self.assertFalse(result["reachable"])
        self.assertIsNone(result["latency_ms"])


if __name__ == "__main__":
    unittest.main()
