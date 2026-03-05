from django.db import models

from apps.trading_engine.models import TradingPair


class MarketData(models.Model):
    TIMEFRAME_M1 = "M1"
    TIMEFRAME_M5 = "M5"
    TIMEFRAME_M15 = "M15"
    TIMEFRAME_H1 = "H1"
    TIMEFRAME_H4 = "H4"

    TIMEFRAME_CHOICES = [
        (TIMEFRAME_M1, "M1"),
        (TIMEFRAME_M5, "M5"),
        (TIMEFRAME_M15, "M15"),
        (TIMEFRAME_H1, "H1"),
        (TIMEFRAME_H4, "H4"),
    ]

    pair = models.ForeignKey(TradingPair, on_delete=models.CASCADE, related_name="market_data")
    timeframe = models.CharField(max_length=4, choices=TIMEFRAME_CHOICES)
    timestamp = models.DateTimeField()
    open = models.FloatField()
    high = models.FloatField()
    low = models.FloatField()
    close = models.FloatField()
    volume = models.FloatField()

    class Meta:
        unique_together = ("pair", "timeframe", "timestamp")
        ordering = ["-timestamp"]

    def __str__(self) -> str:
        return f"{self.pair.symbol} {self.timeframe} {self.timestamp}"

