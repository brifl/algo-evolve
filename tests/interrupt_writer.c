// Linux fault injection for the test process only. Stop at the directory rename
// after the replacement chunks and manifest have been flushed.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <signal.h>
#include <string.h>

int rename(const char* from, const char* to) {
    static int (*real_rename)(const char*, const char*);
    if (!real_rename)
        real_rename = dlsym(RTLD_NEXT, "rename");
    const char* last = strrchr(from, '/');
    if (last && strcmp(last, "/.staging") == 0)
        raise(SIGSTOP);
    return real_rename(from, to);
}
