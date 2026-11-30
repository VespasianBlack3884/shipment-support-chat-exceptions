from shipment_support import ShipmentEvent, decide_support


def test_missing_proof_routes_to_agent() -> None:
    event = ShipmentEvent("SHP-7", "missing_proof", "Ningbo", "2026-10-25T10:00:00Z")
    decision = decide_support(event)
    assert decision.needs_agent is True
    assert "SHP-7" in decision.reason


def test_in_transit_stays_automated() -> None:
    event = ShipmentEvent("SHP-8", "in_transit", "Ningbo", "2026-10-25T10:00:00Z")
    assert decide_support(event).needs_agent is False
