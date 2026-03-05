from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django_cryptography.fields import encrypt


class User(AbstractUser):
    """Extension minimale du modèle utilisateur."""

    timezone = models.CharField(max_length=64, default="UTC")


class APIKeys(models.Model):
    PLATFORM_BINANCE = "binance"
    PLATFORM_MT5 = "mt5"

    PLATFORM_CHOICES = [
        (PLATFORM_BINANCE, "Binance"),
        (PLATFORM_MT5, "MetaTrader 5"),
    ]

    MODE_DEMO = "demo"
    MODE_REAL = "real"

    MODE_CHOICES = [
        (MODE_DEMO, "Démonstration"),
        (MODE_REAL, "Réel"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="api_keys")
    platform = models.CharField(max_length=16, choices=PLATFORM_CHOICES)
    public_key = encrypt(models.CharField(max_length=255, blank=True))
    secret_key = encrypt(models.CharField(max_length=255, blank=True))
    account_id = encrypt(models.CharField(max_length=255, blank=True))
    mode = models.CharField(max_length=8, choices=MODE_CHOICES, default=MODE_DEMO)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "platform", "mode")

    def __str__(self) -> str:
        return f"{self.user.username} - {self.platform} ({self.mode})"

