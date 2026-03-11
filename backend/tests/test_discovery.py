"""Tests for device discovery message parsing and models."""

from __future__ import annotations

from discovery.models import DeviceInfo, DeviceStatus, DiscoveryMessage


class TestDiscoveryMessage:
    def test_create_message(self):
        msg = DiscoveryMessage(
            device_id="abc-123",
            device_name="TestPC",
            os_type="Windows",
            transfer_port=55100,
        )
        assert msg.action == "announce"
        assert msg.device_id == "abc-123"
        assert msg.version == "1.0.0"

    def test_serialize_deserialize(self):
        msg = DiscoveryMessage(
            device_id="abc-123",
            device_name="TestPC",
            os_type="Linux",
            transfer_port=55100,
        )
        data = msg.model_dump()
        msg2 = DiscoveryMessage(**data)
        assert msg2.device_id == msg.device_id
        assert msg2.os_type == "Linux"


class TestDeviceInfo:
    def test_display_name_uses_nickname(self):
        device = DeviceInfo(
            device_id="abc",
            device_name="hostname",
            ip_address="192.168.1.5",
            nickname="My Laptop",
        )
        assert device.display_name == "My Laptop"

    def test_display_name_falls_back_to_hostname(self):
        device = DeviceInfo(
            device_id="abc",
            device_name="hostname",
            ip_address="192.168.1.5",
        )
        assert device.display_name == "hostname"

    def test_default_status_is_online(self):
        device = DeviceInfo(
            device_id="abc",
            device_name="hostname",
            ip_address="192.168.1.5",
        )
        assert device.status == DeviceStatus.ONLINE

    def test_blocked_and_trusted_defaults(self):
        device = DeviceInfo(
            device_id="abc",
            device_name="hostname",
            ip_address="192.168.1.5",
        )
        assert device.is_blocked is False
        assert device.is_trusted is False
