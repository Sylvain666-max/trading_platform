from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.utils import timezone

from apps.analytics.services import generate_daily_report

User = get_user_model()


@shared_task
def send_daily_reports():
    """
    Tâche planifiée pour envoyer les rapports quotidiens à 18h (heure serveur).
    À connecter avec un beat scheduler Celery.
    """
    today = timezone.now().date()
    for user in User.objects.all():
        report = generate_daily_report(user, today)
        if not report.sent:
            send_mail(
                subject=f"Rapport quotidien {today}",
                message=report.content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            report.sent = True
            report.save()

