import random
import datetime
import numpy as np


class AbstractMultimeter:
    def query(self, cmd: str) -> str:
        raise NotImplementedError("query() must be implemented")


class FakeMultimeter(AbstractMultimeter):
    def __init__(self, role: str):
        self.role = role
        self.start_time = datetime.datetime.now()

    def query(self, cmd: str) -> str:
        t = (datetime.datetime.now() - self.start_time).total_seconds()
        cmd = cmd.strip().upper()

        if cmd == "*IDN?":
            return "FAKE_MULTIMETER"

        if "CURR:DC" in cmd:
            return str(0.100 + random.uniform(-0.003, 0.003))

        if "CURR:AC" in cmd:
            return str(0.100 + 0.025 * np.sin(t * 3) + random.uniform(-0.003, 0.003))

        if "VOLT:DC" in cmd:
            return str(1.000 + random.uniform(-0.01, 0.01))

        if "VOLT:AC" in cmd:
            return str(1.000 + 0.15 * np.sin(t * 2) + random.uniform(-0.01, 0.01))

        if "RES" in cmd:
            return str(10 + 2 * np.sin(t) + random.uniform(-0.2, 0.2))

        return "0"