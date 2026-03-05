from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Optional

import numpy as np
import pandas as pd
from django.conf import settings
from django.utils import timezone
import MetaTrader5 as MT5

from apps.accounts.models import APIKeys
from apps.api_connector.services import MarketCandle, fetch_market_data, connect_to_mt5
from apps.trading_engine.models import AIConfiguration, Trade, TradingPair


SignalType = Optional[Literal["buy", "sell", "hold"]]


@dataclass
class TradeSignal:
    signal: SignalType
    entry_price: Optional[float]
    stop_loss: Optional[float]
    take_profit: Optional[float]


def check_market_hours(dt: Optional[datetime] = None) -> bool:
    """Vérifie que le marché est ouvert (lundi-vendredi)."""
    dt = dt or timezone.now()
    # 0 = lundi, 6 = dimanche
    weekday = dt.weekday()
    return 0 <= weekday <= 4


def calculate_risk(user, balance: float, ai_config: AIConfiguration) -> float:
    """
    Calcule la taille de position optimale selon la configuration IA.
    Simplifié : risk_per_trade% du capital ou montant fixe.
    """
    if ai_config.risk_mode == AIConfiguration.RISK_PERCENT:
        risk_amount = balance * (ai_config.risk_per_trade / 100.0)
    else:
        risk_amount = ai_config.risk_per_trade
    return max(risk_amount, 0.0)


def analyze_market_with_ai(candles: list[MarketCandle]) -> TradeSignal:
    """
    Analyse simple mêlant quelques indicateurs techniques.
    Ce n'est PAS une garantie de 90% de réussite, mais une base extensible.
    """
    if len(candles) < 30:
        return TradeSignal(signal="hold", entry_price=None, stop_loss=None, take_profit=None)

    df = pd.DataFrame(
        [
            {
                "time": c.timestamp,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
            }
            for c in candles
        ]
    )

    close = df["close"]

    # RSI
    delta = close.diff()
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)
    period = 14
    avg_gain = pd.Series(gain).rolling(window=period).mean()
    avg_loss = pd.Series(loss).rolling(window=period).mean()
    rs = avg_gain / (avg_loss + 1e-9)
    rsi = 100 - (100 / (1 + rs))

    # Moyennes mobiles
    ma_short = close.rolling(window=10).mean()
    ma_long = close.rolling(window=30).mean()

    # Bande de Bollinger
    bb_ma = close.rolling(window=20).mean()
    bb_std = close.rolling(window=20).std()
    upper_band = bb_ma + 2 * bb_std
    lower_band = bb_ma - 2 * bb_std

    last_close = close.iloc[-1]
    last_rsi = rsi.iloc[-1]
    last_ma_short = ma_short.iloc[-1]
    last_ma_long = ma_long.iloc[-1]
    last_upper = upper_band.iloc[-1]
    last_lower = lower_band.iloc[-1]

    signal: SignalType = "hold"
    sl = tp = None

    # Exemple de logique simple combinant RSI + MA + bandes
    if last_rsi < 30 and last_close < last_lower and last_ma_short > last_ma_long:
        signal = "buy"
        sl = last_close * 0.99
        tp = last_close * 1.02
    elif last_rsi > 70 and last_close > last_upper and last_ma_short < last_ma_long:
        signal = "sell"
        sl = last_close * 1.01
        tp = last_close * 0.98

    return TradeSignal(signal=signal, entry_price=last_close if signal != "hold" else None, stop_loss=sl, take_profit=tp)


def execute_trade(user, pair: TradingPair, signal: TradeSignal, mode: str = APIKeys.MODE_DEMO) -> Optional[Trade]:
    """
    Exécution simplifiée d'un ordre.
    Dans un vrai système, on enverrait l'ordre via l'API, gérerait les erreurs, etc.
    """
    if signal.signal in (None, "hold"):
        return None

    balance = 1000.0  # TODO: récupérer le solde réel via l'API
    ai_config, _ = AIConfiguration.objects.get_or_create(user=user)
    risk_amount = calculate_risk(user, balance, ai_config)

    if signal.stop_loss and signal.entry_price:
        risk_per_unit = abs(signal.entry_price - signal.stop_loss)
        volume = risk_amount / risk_per_unit if risk_per_unit > 0 else 0.0
    else:
        volume = risk_amount / signal.entry_price if signal.entry_price else 0.0

    trade = Trade.objects.create(
        user=user,
        pair=pair,
        trade_type=signal.signal,
        volume=volume,
        entry_price=signal.entry_price or 0.0,
        stop_loss=signal.stop_loss,
        take_profit=signal.take_profit,
    )
    return trade


def get_account_status(user) -> dict:
    """
    Retourne un statut de compte basé en priorité sur MT5 (si disponible),
    sinon sur les données locales.
    """
    balance = 1000.0
    open_trades = Trade.objects.filter(user=user, status=Trade.STATUS_OPEN).count()

    # Si l'utilisateur a une config MT5 active, on essaie de lire le vrai compte MT5.
    has_mt5_keys = APIKeys.objects.filter(
        user=user, platform=APIKeys.PLATFORM_MT5, is_active=True
    ).exists()
    if has_mt5_keys and connect_to_mt5(user):
        info = MT5.account_info()
        if info is not None:
            balance = float(info.balance)
        # Nombre de positions ouvertes côté MT5
        try:
            open_trades = MT5.positions_total()
        except Exception:
            pass
        MT5.shutdown()

    return {
        "balance": balance,
        "open_trades": open_trades,
    }


def self_learn_from_history(user) -> None:
    """
    Place-holder pour l'auto-apprentissage mensuel.
    On pourrait ici recalibrer des paramètres IA à partir de l'historique des trades.
    """
    ai_config, _ = AIConfiguration.objects.get_or_create(user=user)
    ai_config.last_self_learn = timezone.now()
    ai_config.save()

