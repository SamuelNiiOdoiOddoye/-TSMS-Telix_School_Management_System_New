from uuid import uuid4

import pytest

from telix.platform.deployment import DeploymentProfile


def test_deployment_profile_validates_operational_limits():
    profile = DeploymentProfile.from_dict(
        {
            "tenant": {"school_id": str(uuid4()), "school_slug": "school"},
            "data_directory": "data",
            "offline_hours": 24,
            "backup_directory": "backups",
            "network_mode": "LAN",
        }
    )
    assert profile.network_mode == "lan"
    with pytest.raises(ValueError):
        DeploymentProfile.from_dict(
            {
                "tenant": {"school_id": str(uuid4()), "school_slug": "school"},
                "data_directory": "data",
                "offline_hours": 200,
                "backup_directory": "backups",
            }
        )


def test_deployment_profile_round_trips_to_installation_artifact(tmp_path):
    profile = DeploymentProfile.from_dict(
        {
            "tenant": {"school_id": str(uuid4()), "school_slug": "school"},
            "data_directory": str(tmp_path / "data"),
            "offline_hours": 48,
            "backup_directory": str(tmp_path / "backups"),
            "network_mode": "lan",
        }
    )
    path = tmp_path / "profiles" / "school.json"
    profile.save(path)
    assert DeploymentProfile.load(path) == profile
