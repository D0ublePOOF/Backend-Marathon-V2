import os
import subprocess


class Register:
    def call(self, frame):
        reply = subprocess.run([os.environ["BILLING_REGISTER"]], input=frame,
                               capture_output=True, text=True, check=True, timeout=2)
        return int(reply.stdout.strip())

    def close(self):
        pass
