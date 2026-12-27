// Only injected into dos32.c. Match its Darwin feature macros before time.h.
#define _XOPEN_SOURCE 700
#define _DARWIN_C_SOURCE
#include <time.h>

// A DOS program can poll the clock thousands of times per guest second.
// Avoid a Darwin time-zone notification query on every polling iteration.
static struct tm *dos_localtime(const time_t *value) {
    static _Thread_local struct tm result;
    static _Thread_local time_t second;
    static _Thread_local int valid;
    if (!valid || *value != second) {
        valid = localtime_r(value, &result) != NULL;
        second = *value;
    }
    return valid ? &result : NULL;
}

#define localtime dos_localtime
