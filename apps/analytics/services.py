from datetime import date

from django.db.models import Sum

from apps.analytics.models import DailyReport
from apps.trading_engine.models import Trade


def generate_daily_report(user, target_date: date | None = None) -> DailyReport:
    target_date = target_date or date.today()
    trades = Trade.objects.filter(user=user, opened_at__date=target_date)

    total_profit = trades.aggregate(total=Sum("profit"))["total"] or 0.0
    by_pair = (
        trades.values("pair__symbol")
        .annotate(total=Sum("profit"))
        .order_by("pair__symbol")
    )

    lines = [f"Rapport du {target_date} pour {user.username}"]
    lines.append(f"Profit total: {total_profit:.2f}")
    lines.append("Par paire :")
    for row in by_pair:
        lines.append(f"- {row['pair__symbol']}: {row['total']:.2f}")

    content = "\n".join(lines)

    report, _ = DailyReport.objects.update_or_create(
        user=user,
        date=target_date,
        defaults={"content": content},
    )
    return report

