from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse

from apps.analytics.models import DailyReport
from apps.data_processor.models import MarketData
from apps.data_processor.services import fetch_and_store_market_data
from apps.trading_engine.models import Trade, TradingPair
from apps.trading_engine.services import get_account_status


@login_required
def home(request):
    trades = Trade.objects.filter(user=request.user).order_by("-opened_at")[:20]
    latest_report = DailyReport.objects.filter(user=request.user).order_by("-date").first()
    account_status = get_account_status(request.user)

    symbol = request.GET.get("symbol", "EURUSD")
    timeframe = request.GET.get("timeframe", "M1")

    pair = TradingPair.objects.filter(symbol=symbol).first()
    chart_labels = []
    chart_data = []
    if pair:
        market_points = (
            MarketData.objects.filter(pair=pair, timeframe=timeframe)
            .order_by("timestamp")[:100]
        )
        for point in market_points:
            chart_labels.append(point.timestamp.isoformat())
            chart_data.append(point.close)

    context = {
        "trades": trades,
        "latest_report": latest_report,
        "account_status": account_status,
        "chart_labels": chart_labels,
        "chart_data": chart_data,
        "current_symbol": symbol,
        "current_timeframe": timeframe,
    }
    return render(request, "dashboard/home.html", context)


@login_required
def start_ia(request):
    if request.method == "POST":
        symbol = request.POST.get("symbol", "EURUSD")
        timeframe = request.POST.get("timeframe", "M1")

        pair = TradingPair.objects.filter(symbol=symbol, is_active=True).first()
        if not pair:
            # Création automatique d'une paire simple si elle n'existe pas encore.
            platform = (
                TradingPair.PLATFORM_MT5 if symbol == "EURUSD" else TradingPair.PLATFORM_BINANCE
            )
            pair = TradingPair.objects.create(
                name=symbol,
                symbol=symbol,
                platform=platform,
                is_active=True,
            )

        fetch_and_store_market_data(request.user, pair, timeframe, limit=200)
        messages.success(request, "Données de marché mises à jour avec succès.")

        return redirect(f"{reverse('dashboard:home')}?symbol={symbol}&timeframe={timeframe}")

    return redirect("dashboard:home")

