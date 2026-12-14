from datetime import datetime, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import RateLimit

WINDOW = timedelta(minutes=10)


@transaction.atomic
def rate_limited(request, action, limit):
    """Keep short-lived counters shared by all workers, separate from questions."""
    address = request.META["REMOTE_ADDR"]
    if not settings.DEBUG:
        address = request.headers.get("X-Real-IP", address)

    now = timezone.now()
    RateLimit.objects.filter(expires_at__lte=now).delete()
    # Rotate the pseudonym at the window boundary, even for a returning visitor.
    window = int(now.timestamp() // WINDOW.total_seconds())
    expires_at = datetime.fromtimestamp((window + 1) * WINDOW.total_seconds(), tz=now.tzinfo)
    key = salted_hmac(f"askme.{action}.{window}", address, algorithm="sha256").hexdigest()
    counter, _ = RateLimit.objects.get_or_create(key=key, defaults={"expires_at": expires_at})
    if counter.count >= limit:
        return True
    counter.count += 1
    counter.save(update_fields=["count"])
    return False
