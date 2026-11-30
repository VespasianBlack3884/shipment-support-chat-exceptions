"""Shipment support workflow for a logistics chat widget."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str, base_url="https://api.infrai.cc/v1") -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=body,
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                status = error.code
                try:
                    envelope = json.loads(error.read().decode("utf-8"))
                except ValueError:
                    raise InfraiError("HTTP_ERROR", {"status": status}, status) from error
            except urllib.error.URLError as error:
                if attempt == 2:
                    raise RuntimeError(f"transport error: {error.reason}") from error
                time.sleep(2**attempt)
                continue

            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error", {}).get("code", "REQUEST_REJECTED"), envelope.get("error"), status)
            return envelope
            
        raise RuntimeError("request did not complete")

    def create_channel(self, channel: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/channel/create", {"channel": channel, "type": "support", "vendor": "logistics"})

    def issue_token(self, client_id: str, channels: list[str]) -> dict[str, Any]:
        return self.request("POST", "/realtime/token/issue", {"client_id": client_id, "channels": channels, "capabilities": ["subscribe", "publish"], "ttl_seconds": 3600})

    def publish(self, channel: str, event: str, data: dict[str, Any], account_id: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/publish", {"channel": channel, "event": event, "data": data, "account_id": account_id})

    def send_transcript(self, recipient: str, subject: str, body: str) -> dict[str, Any]:
        return self.request("POST", "/email/send", {"to": recipient, "subject": subject, "body": body})


@dataclass(frozen=True)
class ShipmentEvent:
    shipment_id: str
    kind: str
    location: str
    occurred_at: str


@dataclass(frozen=True)
class SupportDecision:
    needs_agent: bool
    reason: str


def decide_support(event: ShipmentEvent) -> SupportDecision:
    exception_kinds = {"delivery_exception", "damaged", "missing_proof"}
    if event.kind in exception_kinds:
        return SupportDecision(True, f"{event.kind} needs review for {event.shipment_id}")
    return SupportDecision(False, "shipment is progressing normally")


def start_support(event: ShipmentEvent, account_id: str, client: InfraiClient) -> SupportDecision:
    decision = decide_support(event)
    client.create_channel(event.shipment_id)
    client.publish(event.shipment_id, "shipment.event", {"shipment_id": event.shipment_id, "kind": event.kind, "location": event.location, "occurred_at": event.occurred_at}, account_id)
    return decision


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    event = ShipmentEvent("SHP-2048", "delivery_exception", "Shenzhen", "2026-10-25T09:30:00Z")
    client = InfraiClient(key)
    client.issue_token(f"shipment-widget-{event.shipment_id}", [event.shipment_id])
    decision = start_support(event, "logistics-demo", client)
    print(json.dumps({"shipment_id": event.shipment_id, "needs_agent": decision.needs_agent, "reason": decision.reason}))
    transcript = "Shipment SHP-2048 entered delivery_exception at Shenzhen. Agent review requested."
    if os.environ.get("TRANSCRIPT_TO"):
        result = client.send_transcript(os.environ["TRANSCRIPT_TO"], "Shipment support transcript", transcript)
        print(json.dumps({"message_id": result["data"]["message_id"]}))


if __name__ == "__main__":
    main()
