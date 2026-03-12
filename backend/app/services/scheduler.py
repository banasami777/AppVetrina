import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import get_settings
from app.services.jobs.expire_no_show import expire_no_show_requests
from app.services.jobs.expire_requests import expire_pending_requests
from app.services.jobs.send_reminders import send_pickup_reminders
from app.services.jobs.update_metrics import refresh_shop_metrics


logger = logging.getLogger(__name__)
settings = get_settings()
scheduler = AsyncIOScheduler(timezone="Europe/Rome")


def configure_scheduler() -> None:
    if scheduler.get_jobs():
        return

    scheduler.add_job(
        expire_pending_requests,
        trigger=IntervalTrigger(minutes=5),
        id="expire_pending_requests",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        expire_no_show_requests,
        trigger=IntervalTrigger(minutes=15),
        id="expire_no_show_requests",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        send_pickup_reminders,
        trigger=IntervalTrigger(hours=1),
        id="send_pickup_reminders",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        refresh_shop_metrics,
        trigger=IntervalTrigger(minutes=30),
        id="refresh_shop_metrics",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )


def start_scheduler() -> None:
    if settings.app_env == "test":
        logger.info("Scheduler disabled in test environment")
        return
    configure_scheduler()
    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started with %s jobs", len(scheduler.get_jobs()))


async def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
