#include <unistd.h>
void main()
{
    setuid(0);   // runs as root
    setgid(0);
    system("ps"); // called without an absolute path — vulnerable!
}
