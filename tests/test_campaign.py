from src.property_campaign import (
    InspectionReminder,
    MaintenanceRequest,
    PropertyCampaign,
    TenantDocument,
    send_inspection_reminder,
)


class RecordingGateway:
    def __init__(self):
        self.calls = []

    def send(self, payload, request_id):
        self.calls.append((payload, request_id))
        return {"ok": True, "data": {"message_id": "msg-1"}}

    def events(self, message_id):
        return {"ok": True, "data": []}


def test_reminder_contains_open_work_and_missing_document():
    campaign = PropertyCampaign(
        "tenant@example.com",
        "Maple Court 2B",
        (MaintenanceRequest("MR-104", "leaking kitchen tap", True),),
        (TenantDocument("proof of insurance", False),),
        (InspectionReminder("2026-11-02", True),),
    )
    gateway = RecordingGateway()

    result = send_inspection_reminder(campaign, gateway)

    assert result["data"]["message_id"] == "msg-1"
    assert gateway.calls[0][0]["to"] == "tenant@example.com"
    assert "leaking kitchen tap" in gateway.calls[0][0]["body"]
    assert "proof of insurance" in gateway.calls[0][0]["body"]
    assert "2026-11-02" not in gateway.calls[0][0]["body"]


def test_completed_campaign_does_not_send():
    campaign = PropertyCampaign("tenant@example.com", "Maple Court 2B", (), (), ())
    gateway = RecordingGateway()

    assert send_inspection_reminder(campaign, gateway) is None
    assert gateway.calls == []

