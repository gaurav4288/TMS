from datetime import datetime
from typing import List

from django.contrib.auth.models import Group
from django.shortcuts import get_object_or_404

from internal_services.helper.common_utils import get_user_email
from internal_services.helper.mail import send_email
from internal_services.models import UserNotifications, User


class NotificationMessageClass:
    def __init__(self, subject, body):
        self.subject = subject
        self.body = body

    def get_subject(self, **kwargs) -> str:
        return self.subject.format(**kwargs)

    def get_body(self, **kwargs) -> str:
        return self.body.format(**kwargs)


def handleNotificationModel(
    recipient: User,
    subject: str,
    description: str,
    category: str,
    priority: str,
    send_timestamp: datetime,
    concerned_model: str,
    row_id_of_concerned_model: int,
) -> bool:
    try:
        notification_user = get_object_or_404(User, username=recipient)
        notification = UserNotifications.objects.create(
            user=notification_user,
            subject=subject,
            description=description,
            category=category,
            priority=priority,
            mail_send_timing={"timestamps": [send_timestamp]} if send_timestamp else {},
            concerned_model=concerned_model,
            row_id_of_concerned_model=row_id_of_concerned_model,
        )
        notification.save()
        return True
    except Exception as e:
        print(e)
        return False


def handleEmailFunctionality(
    recipient: User, email_body: str, email_subject: str
) -> datetime:
    recipient_email = get_user_email(recipient)
    send_timestamp = None
    email_result = None
    if email_subject and email_body and recipient_email:
        email_result = send_email(email_subject, email_body, [recipient_email])
    if email_result and email_result.get("success"):
        send_timestamp = email_result["send_timestamp"]
    else:
        send_timestamp = None
    return send_timestamp


def notify(
    subject: str,
    description: str,
    category: str,
    users: List[User] = [],
    groups: List[str] = [],
    priority: str = "Normal",
    concerned_model: str = None,
    row_id_of_concerned_model: int = None,
    should_send_email: bool = False,
    email_subject: str = None,
    email_body: str = None,
):
    try:
        all_users = User.objects.filter(is_active=True)
        users = [user for user in users if user.is_active]

        for group_name in groups:
            group = get_object_or_404(Group, name=group_name)
            group_users = all_users.filter(groups=group)
            users += group_users
        users = list(set(users))

        for user in users:
            send_timestamp = None
            if should_send_email:
                send_timestamp = handleEmailFunctionality(
                    user, email_body, email_subject
                )

            handleNotificationModel(
                user,
                subject,
                description,
                category,
                priority,
                send_timestamp,
                concerned_model,
                row_id_of_concerned_model,
            )
        return True
    except Exception as e:
        print(f"Error: {e}")
        raise e
