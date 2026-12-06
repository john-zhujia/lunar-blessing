"""Unit tests for lunar_reminder.py."""

import os
import sys
import types
import unittest
from datetime import date
from unittest import mock

# Ensure repo root is importable
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

try:
    import zhdate  # noqa: F401
    HAS_REAL_ZHDATE = True
except ImportError:
    HAS_REAL_ZHDATE = False
    stub = types.ModuleType("zhdate")

    class _StubZhDate:  # pragma: no cover - used only when zhdate is absent
        def __init__(self, year, month, day):
            self.lunar_year = year
            self.lunar_month = month
            self.lunar_day = day

        @classmethod
        def from_datetime(cls, dt):
            return cls(dt.year, dt.month, dt.day)

        @classmethod
        def today(cls):
            return cls(2026, 1, 1)

        def to_datetime(self):
            import datetime
            return datetime.datetime(self.lunar_year, self.lunar_month, self.lunar_day)

    stub.ZhDate = _StubZhDate
    sys.modules["zhdate"] = stub

import lunar_reminder  # noqa: E402


class SolarAndConfigTests(unittest.TestCase):
    def test_nth_weekday_of_month(self):
        # Mother's Day 2026: 2nd Sunday of May -> 2026-05-10
        self.assertEqual(lunar_reminder.get_nth_weekday_of_month(2026, 5, 6, 2), date(2026, 5, 10))
        # Father's Day 2026: 3rd Sunday of June -> 2026-06-21
        self.assertEqual(lunar_reminder.get_nth_weekday_of_month(2026, 6, 6, 3), date(2026, 6, 21))
        # Thanksgiving 2026: 4th Thursday of November -> 2026-11-26
        self.assertEqual(lunar_reminder.get_nth_weekday_of_month(2026, 11, 3, 4), date(2026, 11, 26))

    def test_solar_festivals(self):
        enabled = ["元旦", "冬至", "清明", "母亲节", "父亲节", "感恩节"]
        self.assertEqual(lunar_reminder.check_solar_festival(date(2026, 1, 1), enabled), "元旦")
        self.assertEqual(lunar_reminder.check_solar_festival(date(2026, 4, 5), enabled), "清明")
        self.assertEqual(lunar_reminder.check_solar_festival(date(2026, 5, 10), enabled), "母亲节")
        self.assertEqual(lunar_reminder.check_solar_festival(date(2026, 6, 21), enabled), "父亲节")
        self.assertEqual(lunar_reminder.check_solar_festival(date(2026, 11, 26), enabled), "感恩节")
        self.assertEqual(lunar_reminder.check_solar_festival(date(2026, 12, 22), enabled), "冬至")
        self.assertIsNone(lunar_reminder.check_solar_festival(date(2026, 7, 1), enabled))

    def test_solstice_and_qingming_fallback(self):
        self.assertEqual(lunar_reminder.get_winter_solstice(2026), date(2026, 12, 22))
        self.assertEqual(lunar_reminder.get_winter_solstice(2099), date(2099, 12, 22))
        self.assertEqual(lunar_reminder.get_qingming(2026), date(2026, 4, 5))
        self.assertEqual(lunar_reminder.get_qingming(2099), date(2099, 4, 5))

    def test_apply_env_overrides(self):
        cfg = lunar_reminder.create_default_config()
        env = {
            "DEEPSEEK_API_KEY": "sk-test-placeholder",
            "PUSHPLUS_TOKEN": "pp-test-token",
            "BLESSING_RECIPIENT": "妈妈",
            "ADVANCE_DAYS": "2",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            updated = lunar_reminder.apply_env_overrides(cfg)
        self.assertEqual(updated["deepseek_api_key"], "sk-test-placeholder")
        self.assertEqual(updated["notification_method"], "wechat")
        self.assertEqual(updated["notification_uri"], "pp-test-token")
        self.assertEqual(updated["blessing_recipient"], "妈妈")
        self.assertEqual(updated["advance_days"], 2)

    def test_generate_blessing_falls_back_without_real_key(self):
        cfg = lunar_reminder.create_default_config()
        text = lunar_reminder.generate_blessing("端午节", cfg)
        self.assertIsNotNone(text)
        self.assertIn("端午节", text)


@unittest.skipUnless(HAS_REAL_ZHDATE, "zhdate package not installed in local environment")
class LunarFestivalTests(unittest.TestCase):
    def test_spring_festival_and_chuxi_2026(self):
        cfg = lunar_reminder.create_default_config()
        # 2026 Spring Festival is 2026-02-17; Chuxi is 2026-02-16
        self.assertEqual(lunar_reminder.check_festival(date(2026, 2, 17), cfg), ("春节", "lunar"))
        self.assertEqual(lunar_reminder.check_festival(date(2026, 2, 16), cfg), ("除夕", "lunar"))


if __name__ == "__main__":
    unittest.main()
