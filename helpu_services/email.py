"""Transactional email adapter using Resend. Secrets stay server-side."""
from __future__ import annotations
import os
import httpx

async def send_email(to: str, subject: str, html: str) -> bool:
    key = os.getenv("RESEND_API_KEY")
    sender = os.getenv("EMAIL_FROM")
    if not key or not sender:
        return False
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
            json={"from": sender, "to": [to], "subject": subject, "html": html},
        )
        response.raise_for_status()
    return True
