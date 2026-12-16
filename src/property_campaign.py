"""Property-management email workflow with typed inputs and event lookup."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol


class InfraiError(Exception):
    def __init__(self, code: str, detail: object, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


@dataclass(frozen=True)
class MaintenanceRequest:
    request_id: str
    summary: str
    open: bool


@dataclass(frozen=True)
class TenantDocument:
    name: str
    received: bool


@dataclass(frozen=True)
class InspectionReminder:
    due_date: str
    completed: bool


@dataclass(frozen=True)
class PropertyCampaign:
    tenant_email: str
    property_name: str
    maintenance: tuple[MaintenanceRequest, ...]
    documents: tuple[TenantDocument, ...]
    inspections: tuple[InspectionReminder, ...]


class EmailGateway(Protocol):
    def send(self, payload: dict[str, str], request_id: str) -> dict[str, Any]: ...

    def events(self, message_id: str) -> dict[str, Any]: ...


class InfraiEmailClient:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url

    def _request(self, method: str, path: str, body: object | None = None, query: dict[str, str] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(3):
            request = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    status = response.status
                    raw = response.read()
            except urllib.error.HTTPError as error:
                status = error.code
                raw = error.read()
                if status >= 500:
                    raise
            if status == 429 and attempt < 2:
                retry_after = response.headers.get("Retry-After", "1") if "response" in locals() else "1"
                time.sleep(float(retry_after) if retry_after.replace(".", "", 1).isdigit() else 2**attempt)
                continue
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def send(self, payload: dict[str, str], request_id: str) -> dict[str, Any]:
        return self._request("POST", "/v1/email/send", payload, None)

    def events(self, message_id: str) -> dict[str, Any]:
        return self._request("GET", "/v1/email/event/list", None, {"message_id": message_id})


def pending_items(campaign: PropertyCampaign) -> list[str]:
    items = [f"maintenance: {item.summary}" for item in campaign.maintenance if item.open]
    items.extend(f"document: {item.name}" for item in campaign.documents if not item.received)
    items.extend(f"inspection due: {item.due_date}" for item in campaign.inspections if not item.completed)
    return items


def send_inspection_reminder(campaign: PropertyCampaign, gateway: EmailGateway) -> dict[str, Any] | None:
    pending = pending_items(campaign)
    if not pending:
        return None
    body = "Please review these property items:\n" + "\n".join(f"- {item}" for item in pending)
    return gateway.send(
        {"to": campaign.tenant_email, "subject": f"Property update: {campaign.property_name}", "body": body},
        request_id=f"property-campaign-{campaign.property_name}",
    )

