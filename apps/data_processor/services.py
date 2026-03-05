from datetime import datetime

from django.utils import timezone

from apps.api_connector.services import MarketCandle, fetch_market_data
from apps.data_processor.models import MarketData
from apps.trading_engine.models import TradingPair


def _normalize_timestamp(ts) -> datetime:
    """
    Normalise le timestamp vers un datetime UTC conscient du fuseau horaire.
    """
    if isinstance(ts, datetime):
        return ts if timezone.is_aware(ts) else timezone.make_aware(ts, timezone.utc)

    try:
        value = float(ts)
    except (TypeError, ValueError):
        return timezone.now()

    # Si très grand, on suppose des millisecondes
    if value > 10**12:
        value /= 1000.0

    return timezone.datetime.fromtimestamp(value, tz=timezone.utc)


def store_market_data(user, pair: TradingPair, timeframe: str, candles: list[MarketCandle]) -> None:
    for c in candles:
        ts = _normalize_timestamp(c.timestamp)
        MarketData.objects.update_or_create(
            pair=pair,
            timeframe=timeframe,
            timestamp=ts,
            defaults={
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
            },
        )


def fetch_and_store_market_data(user, pair: TradingPair, timeframe: str, limit: int = 200) -> None:
    candles = fetch_market_data(user, pair.platform, pair.symbol, timeframe, limit=limit)
    store_market_data(user, pair, timeframe, candles)

