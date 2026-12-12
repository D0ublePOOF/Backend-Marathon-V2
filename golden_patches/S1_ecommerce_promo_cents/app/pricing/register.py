import subprocess
from app.pricing.build import executable
from app.pricing.input_guard import checked_int


def discount_for(amount, percent):
    reply = subprocess.run([str(executable()), str(amount), str(percent)],
                           capture_output=True, text=True, check=True, timeout=2)
    return checked_int(reply.stdout.strip())
