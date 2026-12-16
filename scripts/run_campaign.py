import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.property_campaign import (
    InfraiEmailClient,
    InspectionReminder,
    MaintenanceRequest,
    PropertyCampaign,
    TenantDocument,
    pending_items,
    send_inspection_reminder,
)


campaign = PropertyCampaign(
    tenant_email=os.environ["TENANT_EMAIL"],
    property_name="Maple Court 2B",
    maintenance=(MaintenanceRequest("MR-104", "leaking kitchen tap", True),),
    documents=(TenantDocument("proof of insurance", False),),
    inspections=(InspectionReminder("2026-11-02", False),),
)
client = InfraiEmailClient()
result = send_inspection_reminder(campaign, client)
if result is None:
    print(json.dumps({"sent": False, "pending": []}))
else:
    message_id = result["data"]["message_id"]
    events = client.events(message_id)
    print(json.dumps({"sent": True, "message_id": message_id, "pending": pending_items(campaign), "events": events["data"]}))
