from app.providers.base_provider import SensorDataProvider


class ThingSpeakProvider(SensorDataProvider):
    """Integration boundary for ThingSpeak. Implemented in a later phase."""

    def _pending(self):
        raise NotImplementedError("ThingSpeak integration is not enabled yet")

    async def get_stations(self):
        return self._pending()

    async def get_station(self, station_id):
        return self._pending()

    async def get_latest_measurement(self, station_id):
        return self._pending()

    async def get_measurements(self, station_id, time_range):
        return self._pending()

    async def get_station_state(self, station_id):
        return self._pending()

    async def get_alerts(self):
        return self._pending()
