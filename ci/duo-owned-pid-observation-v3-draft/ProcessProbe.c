// Host-only read-only diagnostic for the one positive PID returned by simctl.
// No process listing, signal, attach, debugger, log, or unrelated path output.
#define _DARWIN_C_SOURCE 1
#include <libproc.h>
#include <sys/proc_info.h>
#include <sys/proc.h>
#include <sys/types.h>
#include <unistd.h>
#include <errno.h>
#include <inttypes.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int path_check(int pid,const char *expected,int *err) {
    char path[PROC_PIDPATHINFO_MAXSIZE]={0};
    errno=0;
    int ret=proc_pidpath(pid,path,(uint32_t)sizeof(path));
    *err=errno;
    if(ret<=0) return 0;
    if((size_t)ret>=sizeof(path) || path[ret]!=0 || strlen(path)!=(size_t)ret) return -1;
    return strcmp(path,expected)==0 ? 1 : -1;
}
static void unavailable(int pid,const char *state,int err) {
    // State and errno are fixed; never emit actual unmatched executable path.
    printf("{\"pid\":%d,\"status\":\"%s\",\"errno\":%d}\n",pid,state,err);
}
static const char *state_name(uint32_t s) {
#if defined(SZOMB) && defined(SRUN) && defined(SSLEEP) && defined(SSTOP) && defined(SIDL)
    if(s==SZOMB) return "zombie";
    if(s==SRUN || s==SSLEEP || s==SSTOP || s==SIDL) return "non-zombie";
#endif
    (void)s;
    return "unknown";
}
int main(int argc,char **argv) {
    if(argc!=3) return 2;
    char *end=NULL;errno=0;long p=strtol(argv[1],&end,10);
    if(errno||!end||*end||p<=0||p>INT_MAX) return 2;
    int pid=(int)p;
    const char *expected=argv[2], *suffix="/DuoBootCapabilityProbe.app/DuoBootCapabilityProbe";
    size_t n=strlen(expected), k=strlen(suffix);
    if(expected[0]!='/'||n<=k||n>=PROC_PIDPATHINFO_MAXSIZE||strcmp(expected+n-k,suffix)||strchr(expected,'\n')||strchr(expected,'\r')) return 2;
    int er=0, z=path_check(pid,expected,&er);
    if(z!=1) {
        unavailable(pid,z<0?"identity-mismatch-redacted":er==ESRCH?"pid-not-observed":"path-unavailable",z<0?0:er);
        return 0;
    }
    struct proc_taskallinfo a={0},b={0};
    errno=0;
    if(proc_pidinfo(pid,PROC_PIDTASKALLINFO,0,&a,(int)sizeof(a))!=(int)sizeof(a)) {
        unavailable(pid,"task-unavailable",errno);return 0;
    }
    if(path_check(pid,expected,&er)!=1) {unavailable(pid,"identity-race-redacted",0);return 0;}
    errno=0;
    if(proc_pidinfo(pid,PROC_PIDTASKALLINFO,0,&b,(int)sizeof(b))!=(int)sizeof(b)) {
        unavailable(pid,"task-unavailable",errno);return 0;
    }
    if(path_check(pid,expected,&er)!=1) {unavailable(pid,"identity-race-redacted",0);return 0;}
    if(a.pbsd.pbi_pid!=(uint32_t)pid || b.pbsd.pbi_pid!=(uint32_t)pid ||
       a.pbsd.pbi_uid!=getuid() || b.pbsd.pbi_uid!=getuid() ||
       a.pbsd.pbi_start_tvsec==0 || a.pbsd.pbi_start_tvusec>=1000000 ||
       a.pbsd.pbi_start_tvsec!=b.pbsd.pbi_start_tvsec || a.pbsd.pbi_start_tvusec!=b.pbsd.pbi_start_tvusec ||
       a.ptinfo.pti_total_user>b.ptinfo.pti_total_user || a.ptinfo.pti_total_system>b.ptinfo.pti_total_system) {
        unavailable(pid,"identity-race-redacted",0);return 0;
    }
    printf("{\"pid\":%d,\"status\":\"matched\",\"pathBracketMatched\":true,\"effectiveUIDMatchesHost\":true,"
           "\"startSec\":%" PRIu64 ",\"startUsec\":%" PRIu64 ",\"bsdStatus\":%" PRIu32 ",\"processState\":\"%s\","
           "\"userCPU\":%" PRIu64 ",\"systemCPU\":%" PRIu64 "}\n",
           pid,(uint64_t)b.pbsd.pbi_start_tvsec,(uint64_t)b.pbsd.pbi_start_tvusec,
           (uint32_t)b.pbsd.pbi_status,state_name(b.pbsd.pbi_status),
           (uint64_t)b.ptinfo.pti_total_user,(uint64_t)b.ptinfo.pti_total_system);
    return 0;
}
