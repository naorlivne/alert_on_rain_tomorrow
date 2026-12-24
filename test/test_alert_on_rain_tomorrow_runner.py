import os
import runpy
from unittest import TestCase, mock

from alert_on_rain.alert_on_rain_tomorrow_runner import init

RUNNER = "alert_on_rain.alert_on_rain_tomorrow_runner"
ENTRYPOINT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "alert_on_rain_tomorrow.py")

CONFIG = {
    "OWM_API_KEY": "my_key",
    "CITY": "Tel Aviv",
    "COUNTRY_CODE": "IL",
    "SMTP_SERVER": "smtp.test.com",
    "SENDER_EMAIL": "sender@test.com",
    "RECEIVER_EMAIL": "receiver@test.com",
    "EMAIL_PASSWORD": "password",
    "EMAIL_PORT": "465",
    "TELEGRAM_TOKEN": "123:now_with_colon",
    "CHAT_ID": "123",
}


class RunnerTests(TestCase):

    def run_init(self, rain, storm):
        with mock.patch.dict(os.environ, CONFIG, clear=True), \
                mock.patch(RUNNER + ".WeatherForecast") as self.weather_forecast, \
                mock.patch(RUNNER + ".Telegram") as self.telegram, \
                mock.patch(RUNNER + ".email_alert") as self.email_alert:
            self.weather_forecast.return_value.rain_tomorrow.return_value = rain
            self.weather_forecast.return_value.storm_tomorrow.return_value = storm
            init()

    def assert_alerted_once(self, alert_type):
        self.weather_forecast.assert_called_once_with("my_key", "Tel Aviv", "IL")
        self.telegram.assert_called_once_with("123:now_with_colon")
        self.telegram.return_value.send_alert.assert_called_once_with(123, alert_type)
        self.email_alert.assert_called_once_with("smtp.test.com", "sender@test.com", "receiver@test.com", "password",
                                                 alert_type, 465)

    def test_rain_and_storm(self):
        self.run_init(rain=True, storm=True)
        self.assert_alerted_once("stormy and rain")

    def test_only_rain(self):
        self.run_init(rain=True, storm=False)
        self.assert_alerted_once("rain")

    def test_only_storm(self):
        self.run_init(rain=False, storm=True)
        self.assert_alerted_once("storm")

    def test_clear_weather_does_not_alert(self):
        self.run_init(rain=False, storm=False)
        self.telegram.return_value.send_alert.assert_not_called()
        self.email_alert.assert_not_called()

    def test_every_required_variable_is_required(self):
        for missing in CONFIG:
            config = {key: value for key, value in CONFIG.items() if key != missing}
            with self.subTest(missing=missing), mock.patch.dict(os.environ, config, clear=True), \
                    mock.patch(RUNNER + ".WeatherForecast") as weather_forecast:
                with self.assertRaises(ValueError):
                    init()
                weather_forecast.assert_not_called()


class EntrypointTests(TestCase):

    def test_script_runs_init(self):
        with mock.patch(RUNNER + ".init") as mock_init:
            runpy.run_path(ENTRYPOINT, run_name="__main__")
        mock_init.assert_called_once_with()

    def test_import_does_not_run_init(self):
        with mock.patch(RUNNER + ".init") as mock_init:
            runpy.run_path(ENTRYPOINT, run_name="alert_on_rain_tomorrow")
        mock_init.assert_not_called()
