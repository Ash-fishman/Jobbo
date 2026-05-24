# pytest-asyncio configuration handled in pytest.ini (asyncio_mode = auto)
import sys

def pytest_runtest_setup(item):
    # Clear config module cache so each test gets a fresh load
    if "config" in sys.modules:
        del sys.modules["config"]
