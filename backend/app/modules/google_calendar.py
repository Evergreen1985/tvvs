"""Google Calendar integration — service account (default) or OAuth2."""

from __future__ import annotations
from datetime import datetime, timedelta
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/calendar']
REDIRECT_URI = "http://localhost"
_FLOW_STATE = Path("/tmp/google_flow_state.json")


def _get_service():
    """Return an authorised Google Calendar service object or raise RuntimeError."""
    from app.config import settings

    creds_file = settings.GOOGLE_CREDENTIALS_FILE
    if not creds_file or not Path(creds_file).exists():
        raise RuntimeError("GOOGLE_CREDENTIALS_FILE not set or file missing")

    if settings.GOOGLE_USE_SERVICE_ACCOUNT:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        creds = service_account.Credentials.from_service_account_file(
            creds_file,
            scopes=SCOPES,
            subject=settings.DEMO_ORGANIZER_EMAIL or None,
        )
        return build('calendar', 'v3', credentials=creds)

    return _oauth2_service(creds_file)


def _oauth2_service(creds_file: str):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from app.config import settings

    token_file = settings.GOOGLE_TOKEN_FILE or "/app/uploads/google_token.json"
    creds = None

    if Path(token_file).exists():
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            Path(token_file).write_text(creds.to_json())
        else:
            raise RuntimeError("NOT_AUTHORIZED")

    return build('calendar', 'v3', credentials=creds)


def _oauth2_auth_url(creds_file: str) -> str:
    from google_auth_oauthlib.flow import Flow
    flow = Flow.from_client_secrets_file(
        creds_file, scopes=SCOPES, redirect_uri=REDIRECT_URI
    )
    url, state = flow.authorization_url(access_type='offline', prompt='consent')
    # Save PKCE code_verifier so exchange_auth_code can use the same one
    _FLOW_STATE.write_text(json.dumps({
        'state': state,
        'code_verifier': getattr(flow, 'code_verifier', None),
    }))
    return url


def check_auth_status() -> dict:
    try:
        _get_service()
        return {"connected": True}
    except RuntimeError as e:
        from app.config import settings
        msg = str(e)
        if msg == "NOT_AUTHORIZED" and settings.GOOGLE_CREDENTIALS_FILE:
            return {
                "connected": False,
                "needs_auth": True,
                "auth_url": _oauth2_auth_url(settings.GOOGLE_CREDENTIALS_FILE),
            }
        return {"connected": False, "reason": msg}
    except Exception as e:
        return {"connected": False, "reason": str(e)}


def exchange_auth_code(code: str) -> dict:
    from google_auth_oauthlib.flow import Flow
    from app.config import settings

    creds_file = settings.GOOGLE_CREDENTIALS_FILE
    token_file = settings.GOOGLE_TOKEN_FILE or "/app/uploads/google_token.json"

    flow = Flow.from_client_secrets_file(
        creds_file, scopes=SCOPES, redirect_uri=REDIRECT_URI
    )

    # Restore PKCE code_verifier saved when the auth URL was generated
    if _FLOW_STATE.exists():
        try:
            saved = json.loads(_FLOW_STATE.read_text())
            if saved.get('code_verifier'):
                flow.code_verifier = saved['code_verifier']
        except Exception:
            pass

    flow.fetch_token(code=code)
    Path(token_file).write_text(flow.credentials.to_json())
    _FLOW_STATE.unlink(missing_ok=True)
    return {"connected": True, "message": "Google Calendar connected successfully"}


def schedule_demo_meeting(
    title: str,
    description: str,
    attendee_email: str,
    start_dt: datetime,
    duration_minutes: int = 60,
) -> dict:
    from app.config import settings

    try:
        service = _get_service()
    except RuntimeError as e:
        msg = str(e)
        if msg == "NOT_AUTHORIZED" and settings.GOOGLE_CREDENTIALS_FILE:
            return {"error": "not_authorized", "auth_url": _oauth2_auth_url(settings.GOOGLE_CREDENTIALS_FILE)}
        return {"error": "config_error", "message": msg}
    except Exception as e:
        return {"error": "init_error", "message": str(e)}

    end_dt = start_dt + timedelta(minutes=duration_minutes)
    calendar_id = settings.DEMO_ORGANIZER_EMAIL or "primary"

    event = {
        "summary": title,
        "description": description,
        "start": {"dateTime": start_dt.isoformat() + "Z", "timeZone": "UTC"},
        "end": {"dateTime": end_dt.isoformat() + "Z", "timeZone": "UTC"},
        "attendees": [{"email": attendee_email}],
        "conferenceData": {
            "createRequest": {
                "requestId": f"tvvs-{int(start_dt.timestamp())}",
                "conferenceSolutionKey": {"type": "hangoutsMeet"},
            }
        },
        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "email", "minutes": 60},
                {"method": "popup", "minutes": 15},
            ],
        },
    }

    try:
        result = service.events().insert(
            calendarId=calendar_id,
            body=event,
            conferenceDataVersion=1,
            sendUpdates="all",
        ).execute()

        return {
            "event_id": result["id"],
            "meet_link": result.get("hangoutLink", ""),
            "html_link": result.get("htmlLink", ""),
        }
    except Exception as e:
        return {"error": "api_error", "message": str(e)}
