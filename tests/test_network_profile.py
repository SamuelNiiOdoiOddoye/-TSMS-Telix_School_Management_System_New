import pytest

from telix.platform.deployment import NetworkSecurityProfile


def test_vpn_profile_requires_protocol_and_certificate_authority():
    profile = NetworkSecurityProfile.from_dict(
        {
            "mode": "vpn",
            "vpn_protocol": "WireGuard",
            "certificate_authority_path": "ca.pem",
            "allowed_service_ports": [8000],
        }
    )
    assert profile.vpn_protocol == "wireguard"
    with pytest.raises(ValueError):
        NetworkSecurityProfile.from_dict({"mode": "vpn", "vpn_protocol": "wireguard"})
