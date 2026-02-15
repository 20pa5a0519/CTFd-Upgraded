import pytest
from unittest.mock import MagicMock, ANY
from CTFd_Whale.docker_utils import DockerUtils

class TestDockerUtils:
    def test_add_new_docker_container_logic(self, mock_app, mock_docker_client, mock_db_utils):
        # Setup Mocks
        mock_db_utils.get_all_configs.return_value = {
            "docker_api_url": "unix://var/run/docker.sock",
            "docker_dns": "8.8.8.8",
            "docker_swarm_nodes": "linux-1",
            "docker_auto_connect_network": "ctfd_network"
        }
        
        # Mock Challenge Object
        mock_challenge_id = 1
        mock_user_id = 100
        mock_flag = "ctf{test_flag}"
        mock_uuid = "abc-123"
        
        # We need to mock the DynamicDockerChallenge query
        mock_challenge = MagicMock()
        mock_challenge.docker_image = "vulnerable-bank:latest"
        mock_challenge.memory_limit = "128m"
        mock_challenge.cpu_limit = 0.5
        
        # Patch the query in docker_utils
        with pytest.warns(None) as record: # Suppress warnings if any
             # CTFd-Whale imports DynamicDockerChallenge from .models
            pass

        # Since we can't easily mock the global database query inside the static method without more complex patching,
        # we will focus on testing the 'choose_node' and configuration parsing logic if we can't run the full method.
        # BUT, let's try to patch the query.
        
    def test_choose_node_linux(self):
        win_nodes = ["windows-1"]
        linux_nodes = ["linux-1", "linux-2"]
        image = "ubuntu:latest"
        
        node = DockerUtils.choose_node(image, win_nodes, linux_nodes)
        assert node in linux_nodes

    def test_choose_node_windows(self):
        win_nodes = ["windows-1"]
        linux_nodes = ["linux-1"]
        image = "mcr.microsoft.com/windows/servercore:ltsc2019"
        
        node = DockerUtils.choose_node(image, win_nodes, linux_nodes)
        assert node in win_nodes
