#!/bin/bash
# This container has no network and only read-only mounts for test inputs.
set -euo pipefail
cd /var/ossec
test -f /.dockerenv
test -d /lab
trap 'tail -n 25 logs/ossec.log || true' ERR
cp /policies/*.xml etc/rules/
sed -i 's|<logall_json>no</logall_json>|<logall_json>yes</logall_json>|' etc/ossec.conf
grep -q '<logall_json>yes' etc/ossec.conf
bin/wazuh-analysisd -t
bin/wazuh-db
bin/wazuh-analysisd
framework/python/bin/python3 -B /lab/wazuh.py
