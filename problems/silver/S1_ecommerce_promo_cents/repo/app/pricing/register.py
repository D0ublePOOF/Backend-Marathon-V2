import subprocess
from app.pricing.build import executable


def discount_for(amount, percent):
    reply = subprocess.run([str(executable()), str(amount), str(percent)],
                           capture_output=True, text=True, check=True, timeout=2)
    return int(reply.stdout.strip())
