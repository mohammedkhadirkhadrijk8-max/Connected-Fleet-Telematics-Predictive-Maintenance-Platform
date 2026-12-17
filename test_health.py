import unittest
from backend import VehicleTelemetry, evaluate_vehicle_health


class HealthTests(unittest.TestCase):
    def test_boundaries(self):
        for temp, rpm, psi, score, status in (
            (102.9, 4499, 26.1, 100, "HEALTHY"),
            (103, 4499, 26.1, 85, "WARNING"),
            (110, 3000, 32, 55, "CRITICAL"),
            (90, 3000, 26, 70, "WARNING"),
            (110, 4500, 26, 0, "CRITICAL"),
        ):
            with self.subTest(temp=temp, rpm=rpm, psi=psi):
                sample = VehicleTelemetry(vehicle_id="test", timestamp="2026-01-01T00:00:00Z",
                    speed_kmh=90, engine_rpm=rpm, engine_temp_c=temp, tire_pressure_psi=psi)
                self.assertEqual(evaluate_vehicle_health(sample)[:2], (score, status))
