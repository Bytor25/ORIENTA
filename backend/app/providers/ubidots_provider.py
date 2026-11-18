from app.providers.base_provider import SensorDataProvider


class UbidotsProvider(SensorDataProvider):
    """Integration boundary for Ubidots. Implemented in a later phase."""

    def _pending(self):
        raise NotImplementedError("Ubidots integration is not enabled yet")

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
