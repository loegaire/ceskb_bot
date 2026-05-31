from __future__ import annotations

from ctfbot.models.notification import CTFdNotification


def notifications_to_post(
    notifications: list[CTFdNotification],
    last_notification_id: int,
    first_run_limit: int = 5,
) -> list[CTFdNotification]:
    ordered = sorted(notifications, key=lambda item: int(item.notification_id))
    if last_notification_id == 0:
        return ordered[-first_run_limit:]
    return [item for item in ordered if int(item.notification_id) > last_notification_id]
