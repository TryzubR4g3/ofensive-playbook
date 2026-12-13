cd /opt/backups

cat > shell.sh << 'EOF'
#!/bin/sh
/bin/sh
EOF

chmod +x shell.sh

touch -- "--checkpoint=1"
touch -- "--checkpoint-action=exec=sh shell.sh"

sudo -u michael /opt/backups/backup.sh
