// Standalone host process, never linked into DuoReader.
#include <stdio.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>
#include <pthread.h>

static double uptime(void) {
    return clock_gettime_nsec_np(CLOCK_UPTIME_RAW) * 1e-9;
}

static volatile unsigned value;
__attribute__((noinline)) void b03_work(double duration) {
    double stop = uptime() + duration;
    do {
        for (int i = 0; i < 10000; ++i) value = value * 33u + 7u;
    } while (uptime() < stop);
}

__attribute__((noinline)) void b03_sleep(void) {
    usleep(300000);
}

int main(int argc, char **argv) {
    if (argc != 2 || !pthread_main_np()) return 1;
    FILE *out = fopen(argv[1], "w");
    if (!out) return 2;
    uint64_t tid;
    if (pthread_threadid_np(NULL, &tid)) return 3;
    for (int i = 0; i < 4; ++i) {
        double a = uptime();
        b03_work(i == 2 ? 0.060 : 0.400);
        double b = uptime();
        b03_sleep();
        fprintf(out, "%d\t%llu\t%.9f\t%.9f\t%.9f\n", getpid(),
                (unsigned long long)tid, a, b, uptime());
        fflush(out);
    }
    return fclose(out);
}
