from django.conf import settings
from django.db import models
from django.utils import timezone


class TradingPair(models.Model):
    PLATFORM_BINANCE = "binance"
    PLATFORM_MT5 = "mt5"

    PLATFORM_CHOICES = [
        (PLATFORM_BINANCE, "Binance"),
        (PLATFORM_MT5, "MetaTrader 5"),
    ]

    name = models.CharField(max_length=64)
    symbol = models.CharField(max_length=32)
    platform = models.CharField(max_length=16, choices=PLATFORM_CHOICES)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.symbol} ({self.platform})"


class AIConfiguration(models.Model):
    RISK_FIXED = "fixed"
    RISK_PERCENT = "percent"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_config")
    enabled = models.BooleanField(default=False)
    risk_mode = models.CharField(
        max_length=16,
        choices=[(RISK_FIXED, "Montant fixe"), (RISK_PERCENT, "Pourcentage du capital")],
        default=RISK_PERCENT,
    )
    risk_per_trade = models.FloatField(default=1.0, help_text="Pourcentage du capital ou montant fixe.")
    max_daily_drawdown = models.FloatField(default=5.0, help_text="Pourcentage maximum de perte quotidienne.")
    max_open_trades = models.PositiveIntegerField(default=3)
    last_self_learn = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"Configuration IA de {self.user.username}"


class Trade(models.Model):
    TYPE_BUY = "buy"
    TYPE_SELL = "sell"

    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CANCELLED = "cancelled"

    TRADE_TYPE_CHOICES = [
        (TYPE_BUY, "Achat"),
        (TYPE_SELL, "Vente"),
    ]

    STATUS_CHOICES = [
        (STATUS_OPEN, "Ouvert"),
        (STATUS_CLOSED, "Fermé"),
        (STATUS_CANCELLED, "Annulé"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="trades")
    pair = models.ForeignKey(TradingPair, on_delete=models.CASCADE, related_name="trades")
    trade_type = models.CharField(max_length=8, choices=TRADE_TYPE_CHOICES)
    volume = models.FloatField()
    entry_price = models.FloatField()
    exit_price = models.FloatField(null=True, blank=True)
    stop_loss = models.FloatField(null=True, blank=True)
    take_profit = models.FloatField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_OPEN)
    opened_at = models.DateTimeField(default=timezone.now)
    closed_at = models.DateTimeField(null=True, blank=True)
    profit = models.FloatField(null=True, blank=True)
    external_id = models.CharField(max_length=128, blank=True, help_text="ID de l'ordre sur la plateforme.")

    def __str__(self) -> str:
        return f"{self.user.username} - {self.pair.symbol} - {self.trade_type}"

