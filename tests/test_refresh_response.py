import unittest
from unittest.mock import Mock

from scripts.refresh_dongchedi_source import LoginRequired, _fetch_series_payload, _validate_series


class ParameterPageTests(unittest.TestCase):
    def test_login_redirect_stops_without_retry(self):
        session = Mock()
        session.get.return_value.url = "https://www.dongchedi.com/login-required?redirect=example"
        with self.assertRaises(LoginRequired):
            _fetch_series_payload(session, "20041", 5)
        session.get.assert_called_once()

    def test_missing_live_values(self):
        for value in ["", "-", "未明确显示", None]:
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "no matching"):
                _validate_series([dict(series_id=3503, car_name="A", info={"time": {"value": value}})],
                                 "3503", {"充电时间": "time"})

    def test_wrong_series(self):
        with self.assertRaisesRegex(ValueError, "unexpected series"):
            _validate_series([dict(series_id=6116, car_name="A")], "3503", {})

    def test_valid_range(self):
        car = dict(series_id=3503, car_name="A", info={"range": {"value": "650"}})
        _validate_series([car], "3503", {"纯电续航里程(km)工信部": "range"})
