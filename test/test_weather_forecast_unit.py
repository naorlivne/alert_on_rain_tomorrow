from datetime import datetime, timedelta, timezone
from unittest import TestCase, mock

from alert_on_rain.functions.weather_forecast.forecast import WeatherForecast


@mock.patch("alert_on_rain.functions.weather_forecast.forecast.OWM")
class WeatherForecastTests(TestCase):

    def test_init_requests_3h_forecast_for_the_city(self, mock_owm):
        weather_forecast = WeatherForecast("my_key", "Tel Aviv", "IL")
        mock_owm.assert_called_once_with("my_key")
        manager = mock_owm.return_value.weather_manager.return_value
        manager.forecast_at_place.assert_called_once_with("Tel Aviv,IL", "3h")
        self.assertIs(weather_forecast.three_hour_forecast, manager.forecast_at_place.return_value)

    def test_forecast_results_are_returned_and_not_mixed_up(self, _mock_owm):
        for rain, storm in ((True, False), (False, True), (True, True), (False, False)):
            with self.subTest(rain=rain, storm=storm):
                weather_forecast = WeatherForecast("my_key", "Tel Aviv", "IL")
                weather_forecast.three_hour_forecast = mock.Mock()
                weather_forecast.three_hour_forecast.will_be_rainy_at.return_value = rain
                weather_forecast.three_hour_forecast.will_be_stormy_at.return_value = storm
                self.assertIs(weather_forecast.rain_tomorrow(), rain)
                self.assertIs(weather_forecast.storm_tomorrow(), storm)

    def test_forecast_is_checked_for_tomorrow(self, _mock_owm):
        weather_forecast = WeatherForecast("my_key", "Tel Aviv", "IL")
        weather_forecast.rain_tomorrow()
        weather_forecast.storm_tomorrow()
        forecast = weather_forecast.three_hour_forecast
        for checked in (forecast.will_be_rainy_at, forecast.will_be_stormy_at):
            checked_time = checked.call_args[0][0]
            if checked_time.tzinfo is None:
                checked_time = checked_time.replace(tzinfo=timezone.utc)
            expected_time = datetime.now(timezone.utc) + timedelta(days=1)
            self.assertLess(abs(expected_time - checked_time), timedelta(minutes=5))

    def test_repeated_checks_are_cached(self, _mock_owm):
        weather_forecast = WeatherForecast("my_key", "Tel Aviv", "IL")
        for _ in range(2):
            weather_forecast.rain_tomorrow()
            weather_forecast.storm_tomorrow()
        weather_forecast.three_hour_forecast.will_be_rainy_at.assert_called_once()
        weather_forecast.three_hour_forecast.will_be_stormy_at.assert_called_once()
