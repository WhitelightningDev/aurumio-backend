from __future__ import annotations

import logging
from typing import Any

from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings


log = logging.getLogger(__name__)


@retry(wait=wait_exponential(min=0.1, max=2), stop=stop_after_attempt(3))
async def send_email(to: str, subject: str, body: str) -> None:
    settings = get_settings()
    if settings.EMAIL_PROVIDER == "console":
        log.info("EMAIL to=%s subject=%s body=%s", to, subject, body)
        return
    # Placeholder for real provider
    log.info("EMAIL(stub) to=%s subject=%s", to, subject)


async def send_whatsapp(to: str, body: str) -> None:
    log.info("WHATSAPP(stub) to=%s body=%s", to, body)


async def send_sms(to: str, body: str) -> None:
    log.info("SMS(stub) to=%s body=%s", to, body)

