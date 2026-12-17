from apps.config import settings
from apps.razorpay_client import RazorpayClient


def test_demo_mode_returns_local_link(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_key_id", "")
    monkeypatch.setattr(settings, "razorpay_key_secret", "")
    link = RazorpayClient().create_payment_link(12499, "RVR-TEST", "Plan")
    assert link["demo"] is True
    assert link["short_url"].endswith("/demo-pay/RVR-TEST")


def test_live_mode_sends_customer_details(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_key_id", "rzp_test_x")
    monkeypatch.setattr(settings, "razorpay_key_secret", "secret")
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"id": "plink_1"}

    def fake_post(url, **kwargs):
        captured["url"], captured["json"] = url, kwargs["json"]
        return FakeResponse()

    monkeypatch.setattr("apps.razorpay_client.requests.post", fake_post)
    RazorpayClient().create_payment_link(5000, "RVR-1", "Plan", "a@example.com", "+919900000001")
    assert captured["url"].endswith("/v1/payment_links")
    assert captured["json"]["amount"] == 5000
    assert captured["json"]["customer"] == {"email": "a@example.com", "contact": "+919900000001"}
