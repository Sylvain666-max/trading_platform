from celery import shared_task
from django.contrib.auth import get_user_model

from apps.data_processor.services import fetch_and_store_market_data
from apps.trading_engine.models import AIConfiguration, TradingPair
from apps.trading_engine.services import analyze_market_with_ai, check_market_hours, execute_trade, self_learn_from_history

User = get_user_model()


@shared_task
def run_trading_cycle(user_id: int, pair_id: int, timeframe: str):
    user = User.objects.get(pk=user_id)
    pair = TradingPair.objects.get(pk=pair_id)

    if not check_market_hours():
        return

    fetch_and_store_market_data(user, pair, timeframe, limit=200)

    from apps.data_processor.models import MarketData

    candles_qs = MarketData.objects.filter(pair=pair, timeframe=timeframe).order_by("-timestamp")[:200]
    candles = [
        # Adaptation minimale pour la fonction d'IA
        type("Candle", (), {
            "timestamp": c.timestamp,
            "open": c.open,
            "high": c.high,
            "low": c.low,
            "close": c.close,
            "volume": c.volume,
        })()
        for c in candles_qs
    ][::-1]

    signal = analyze_market_with_ai(candles)
    if signal.signal in ("buy", "sell"):
        execute_trade(user, pair, signal)


@shared_task
def run_monthly_self_learning():
    for ai_config in AIConfiguration.objects.select_related("user"):
        self_learn_from_history(ai_config.user)

