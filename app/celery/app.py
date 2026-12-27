from celery import Celery

from app.core.config import settings

# Kept free of task imports, so code that only sends tasks by name does not import them.
celery = Celery(
    "tasks",
    broker=settings.celery_broker_url,
    include=["app.celery.tasks"],
)

# Fail fast when Redis is down: the outbox relay retries the send.
celery.conf.broker_transport_options = {
    "socket_connect_timeout": 1,
    # Must stay above the 1 second a worker waits for new tasks in one BRPOP call.
    "socket_timeout": 3,
    "max_retries": 0,
}
celery.conf.task_publish_retry = False

OUTBOX_POLL_SECONDS = 5.0
RECHECK_SECONDS = 600.0
celery.conf.beat_schedule = {
    "publish-outbox-events": {
        "task": "outbox.publish_pending",
        "schedule": OUTBOX_POLL_SECONDS,
        # A run that waited longer than one interval is replaced by the next one.
        "options": {"expires": OUTBOX_POLL_SECONDS},
    },
    "recheck-unchecked-content": {
        "task": "moderation.recheck_unchecked",
        "schedule": RECHECK_SECONDS,
        "options": {"expires": RECHECK_SECONDS},
    },
    "delete-old-outbox-events": {
        "task": "outbox.delete_old_published",
        "schedule": 3600.0,
    },
}
