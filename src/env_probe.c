#define _QNX_SOURCE
#include <devctl.h>
#include <secpol/secpol.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/clientinfo.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>
#include <sys/syspage.h>
#include <sys/utsname.h>
#include <unistd.h>

int main(void) {
    struct utsname uts;
    if (uname(&uts) != 0) {
        perror("uname");
        return 1;
    }

    uint64_t t0 = ClockCycles();
    secpol_file_t *pol = secpol_open(NULL, 0);
    bool has_default_policy = (pol != NULL);
    if (pol != NULL) {
        secpol_close(pol);
    }

    struct _client_info *cinfo = NULL;
    int ci_rc = ConnectClientInfoExt(-1, &cinfo, _NTO_CLIENTINFO_GETGROUPS);
    uid_t euid = geteuid();
    pid_t pid = getpid();
    if (ci_rc == 0 && cinfo != NULL) {
        euid = cinfo->cred.euid;
        pid = cinfo->pid;
        ClientInfoExtFree(&cinfo);
    }
    uint64_t t1 = ClockCycles();
    uint64_t cps = SYSPAGE_ENTRY(qtime)->cycles_per_sec;

    printf("ENV_PROBE_OK sysname=%s release=%s machine=%s pid=%d euid=%u "
           "cycles_per_sec=%llu probe_cycles=%llu default_secpol=%s\n",
           uts.sysname, uts.release, uts.machine, (int)pid, (unsigned)euid,
           (unsigned long long)cps, (unsigned long long)(t1 - t0),
           has_default_policy ? "present" : "absent");
    return 0;
}
