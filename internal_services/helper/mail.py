from datetime import datetime

import requests
from django.conf import settings

from internal_services.helper.ms_graph import generate_access_token

GRAPH_API = "https://graph.microsoft.com/v1.0"


def send_email(mailsubject: str, mailbody: str, recipients_list: list[str]) -> dict:
    try:
        APP_ID = settings.ENV("AZURE_APP_ID")
        SCOPES = ["Mail.Send", "Mail.ReadWrite"]
        access_token = generate_access_token(APP_ID, scopes=SCOPES)

        if access_token:
            headers = {"Authorization": "Bearer " + access_token["access_token"]}
            unique_recipients = {email for email in recipients_list if email}
            to_recipients = [
                {"emailAddress": {"address": email}} for email in unique_recipients
            ]

            request_body = {
                "message": {
                    "toRecipients": to_recipients,
                    "subject": mailsubject,
                    "importance": "normal",
                    "body": {"contentType": "HTML", "content": mailbody},
                }
            }

            endpoint = GRAPH_API + "/me/sendMail"
            response = requests.post(endpoint, headers=headers, json=request_body)
            if response.status_code == 202:
                send_timestamp = datetime.now().isoformat()
                return {"success": True, "send_timestamp": send_timestamp}
            else:
                return {"success": False, "error": response.reason}
        else:
            return {"success": False, "error": "access token not found"}
    except Exception as e:
        return {"success": False, "error": str(e)}
