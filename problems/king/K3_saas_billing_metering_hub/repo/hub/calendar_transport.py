import json
import os
import subprocess


def perform(frame):
    payload = json.dumps(frame, separators=(',',':'))
    process = subprocess.run([os.environ['BILLING_REGISTER']], input='calendar\n'+payload+'\n',
                             capture_output=True,text=True,encoding='ascii',timeout=2,check=True)
    return json.loads(process.stdout)
