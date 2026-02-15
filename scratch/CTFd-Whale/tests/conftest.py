import pytest
import sys
import os
from unittest.mock import MagicMock

# Add the plugin directory to path so we can import modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

@pytest.fixture
def mock_app():
    app = MagicMock()
    app.config = {'REDIS_URL': 'redis://localhost:6379'}
    return app

@pytest.fixture
def mock_docker_client(mocker):
    client = MagicMock()
    mocker.patch('docker.DockerClient', return_value=client)
    return client

@pytest.fixture
def mock_db_utils(mocker):
    return mocker.patch('CTFd-Whale.db_utils.DBUtils')
