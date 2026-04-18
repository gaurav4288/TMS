from datetime import datetime, time
from django.utils import timezone
from tender.models import Tender
from notification.utils import notify


def is_office_hours(now):
    """Return True only between 10:00 and 21:00."""
    return time(10, 0) <= now.time() <= time(21, 0)


def check_deadlines():
    now = timezone.now()

    if not is_office_hours(now):
        print("⏭️ Cron skipped — outside office hours")
        return

    print("🔥 Running deadline cron inside office hours")

    tenders = Tender.objects.all()

    for tender in tenders:
        for stage_key, stage_info in tender.stage_data.items():

            deadline = stage_info.get("deadline")
            completed = stage_info.get("completed")

            if not deadline:
                continue

            if completed:
                continue

            if isinstance(deadline, str):
                try:
                    deadline = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
                except (ValueError, AttributeError):
                    continue

            if now > deadline:
                print(
                    f"⚠ Deadline PASSED for stage '{stage_key}' in tender {tender.id}"
                )

                subject = f"Deadline Passed for {tender.title} ({stage_key})"
                description = (
                    f"The stage '{stage_key}' for tender '{tender.title}' "
                    f"has missed its deadline ({deadline}). "
                    f"Please take immediate action."
                )

                groups = tender.form_metadata[stage_key]["groups"]

                notify(
                    groups=groups,
                    subject=subject,
                    description=description,
                    category="Deadline Missed",
                    priority="High",
                    should_send_email=True,
                    email_subject=subject,
                    email_body=description,
                    concerned_model=tender.get_custom_model_name(),
                    row_id_of_concerned_model=tender.id,
                )
