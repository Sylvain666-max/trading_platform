from dataclasses import dataclass
from typing import Any, List, Optional

import MetaTrader5 as MT5
from binance.client import Client as BinanceClient
from django.utils import timezone

from apps.accounts.models import APIKeys


# Chemin vers le terminal MT5 local.
# Adapte ce chemin si ton installation MT5 est ailleurs.
MT5_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"


@dataclass
class MarketCandle:
    timestamp: Any
    open: float
    high: float
    low: float
    close: float
    volume: float


def _get_api_keys(user, platform: str, mode: str) -> Optional[APIKeys]:
    try:
        return APIKeys.objects.get(user=user, platform=platform, mode=mode, is_active=True)
    except APIKeys.DoesNotExist:
        return None


def connect_to_binance(user, mode: str = APIKeys.MODE_DEMO) -> Optional[BinanceClient]:
    """
    Connexion à l'API Binance.
    En pratique, il faudra utiliser des clés spécifiques au mode demo/real (Binance Spot/Futures/Testnet).
    """
    api_keys = _get_api_keys(user, APIKeys.PLATFORM_BINANCE, mode)
    if not api_keys:
        return None
    client = BinanceClient(api_keys.public_key, api_keys.secret_key)
    return client


def connect_to_mt5(user, mode: str = APIKeys.MODE_DEMO) -> bool:
    """
    Connexion à MetaTrader 5.
    On utilise le compte déjà connecté dans l'interface MT5 locale,
    en supposant que l'utilisateur a configuré le compte correspondant
    à ses clés API (APIKeys) dans le terminal.
    """
    api_keys = _get_api_keys(user, APIKeys.PLATFORM_MT5, mode)
    if not api_keys:
        return False

    if not MT5.initialize(MT5_PATH):
        return False

    account_info = MT5.account_info()
    if account_info is None:
        MT5.shutdown()
        return False

    # Optionnel : vérifier que le compte courant correspond à l'account_id stocké.
    if api_keys.account_id and str(account_info.login) != api_keys.account_id:
        # Le terminal MT5 est connecté à un autre compte que celui déclaré.
        MT5.shutdown()
        return False

    return True


def fetch_market_data(user, platform: str, symbol: str, timeframe: str, limit: int = 200) -> List[MarketCandle]:
    """
    Récupération des données de marché depuis Binance ou MT5.
    Cette implémentation est volontairement simplifiée.
    """
    now = timezone.now()
    candles: List[MarketCandle] = []

    if platform == APIKeys.PLATFORM_BINANCE:
        client = connect_to_binance(user)
        if not client:
            return []
        # Exemple simplifié pour Binance (klines)
        interval = {
            "M1": "1m",
            "M5": "5m",
            "M15": "15m",
            "H1": "1h",
            "H4": "4h",
        }.get(timeframe, "1m")
        raw = client.get_klines(symbol=symbol, interval=interval, limit=limit)
        for ts_open, o, h, l, c, v, *_rest in raw:
            # ts_open est en millisecondes depuis l'époque Unix
            ts_dt = timezone.datetime.fromtimestamp(ts_open / 1000.0, tz=timezone.utc)
            candles.append(
                MarketCandle(
                    timestamp=ts_dt,
                    open=float(o),
                    high=float(h),
                    low=float(l),
                    close=float(c),
                    volume=float(v),
                )
            )

    elif platform == APIKeys.PLATFORM_MT5:
        if not connect_to_mt5(user):
            return []
        mt5_timeframe = {
            "M1": MT5.TIMEFRAME_M1,
            "M5": MT5.TIMEFRAME_M5,
            "M15": MT5.TIMEFRAME_M15,
            "H1": MT5.TIMEFRAME_H1,
            "H4": MT5.TIMEFRAME_H4,
        }.get(timeframe, MT5.TIMEFRAME_M1)
        rates = MT5.copy_rates_from(symbol, mt5_timeframe, now, limit)
        if rates is None:
            MT5.shutdown()
            return []
        for r in rates:
            candles.append(
                MarketCandle(
                    # r["time"] est en secondes depuis l'époque Unix
                    timestamp=timezone.datetime.fromtimestamp(r["time"], tz=timezone.utc),
                    open=float(r["open"]),
                    high=float(r["high"]),
                    low=float(r["low"]),
                    close=float(r["close"]),
                    volume=float(r["tick_volume"]),
                )
            )
        MT5.shutdown()

    return candles

