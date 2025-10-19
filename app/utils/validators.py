from __future__ import annotations

import re


_SA_PHONE = re.compile(r"^(?:\+27|0)[1-9][0-9]{8}$")


def is_sa_phone(phone: str) -> bool:
    return bool(_SA_PHONE.match(phone))

