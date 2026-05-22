import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from typing import Optional

from app.config import settings
from app.auth import get_current_user
from app.models.db_models import User

router = APIRouter(prefix="/api/email", tags=["Email"])


class SendEmailRequest(BaseModel):
    to_email: str
    to_name: Optional[str] = None
    subject: str
    body: str
    lead_id: Optional[str] = None


class SendEmailResponse(BaseModel):
    success: bool
    message: str
    mode: str  # "sent" | "mock"


@router.post("/send", response_model=SendEmailResponse)
def send_email(
    req: SendEmailRequest,
    current_user: User = Depends(get_current_user),
):
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD or not settings.SMTP_FROM_EMAIL:
        # No SMTP configured — return mock success so UI still works during dev
        return SendEmailResponse(
            success=True,
            message=f"[Dev mode] Email to {req.to_email} logged but not sent. Add SMTP credentials to .env to enable live sending.",
            mode="mock",
        )

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = req.subject
        msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        msg["To"] = f"{req.to_name} <{req.to_email}>" if req.to_name else req.to_email
        msg["Reply-To"] = settings.SMTP_FROM_EMAIL

        # Plain-text part
        msg.attach(MIMEText(req.body, "plain"))

        # HTML part — wrap body in a minimal branded template
        html_body = _to_html(req.body)
        msg.attach(MIMEText(html_body, "html"))

        context = ssl.create_default_context()
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.ehlo()
            server.starttls(context=context)
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM_EMAIL, req.to_email, msg.as_string())

        return SendEmailResponse(
            success=True,
            message=f"Email sent to {req.to_email}",
            mode="sent",
        )

    except smtplib.SMTPAuthenticationError:
        raise HTTPException(
            status_code=401,
            detail="SMTP authentication failed. Check SMTP_USER and SMTP_PASSWORD in .env",
        )
    except smtplib.SMTPRecipientsRefused:
        raise HTTPException(status_code=400, detail=f"Recipient refused: {req.to_email}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Email send failed: {str(e)}")


@router.get("/config")
def get_email_config(current_user: User = Depends(get_current_user)):
    """Returns whether SMTP is configured (never exposes credentials)."""
    configured = bool(settings.SMTP_USER and settings.SMTP_PASSWORD and settings.SMTP_FROM_EMAIL)
    return {
        "configured": configured,
        "from_email": settings.SMTP_FROM_EMAIL if configured else None,
        "smtp_host": settings.SMTP_HOST if configured else None,
        "mode": "live" if configured else "mock",
    }


def _to_html(plain_body: str) -> str:
    paragraphs = plain_body.strip().split("\n\n")
    ps = "".join(
        f"<p style='margin:0 0 14px 0;line-height:1.6'>{p.replace(chr(10), '<br>')}</p>"
        for p in paragraphs
    )
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:Arial,sans-serif;font-size:14px;color:#1a1a1a;background:#ffffff;margin:0;padding:0">
  <table width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;margin:32px auto">
    <tr>
      <td style="padding:24px;background:#0f172a;border-radius:8px 8px 0 0">
        <span style="color:#6366f1;font-weight:bold;font-size:13px;letter-spacing:2px">TVVS</span>
        <span style="color:#94a3b8;font-size:12px;margin-left:8px">Traffic Vehicle Validation System</span>
      </td>
    </tr>
    <tr>
      <td style="padding:28px 24px;background:#ffffff;border:1px solid #e2e8f0;border-top:none;border-radius:0 0 8px 8px">
        {ps}
      </td>
    </tr>
    <tr>
      <td style="padding:16px 0;text-align:center;color:#94a3b8;font-size:11px">
        Sent via TVVS Outreach &middot; Traffic Vehicle Validation System
      </td>
    </tr>
  </table>
</body>
</html>"""
