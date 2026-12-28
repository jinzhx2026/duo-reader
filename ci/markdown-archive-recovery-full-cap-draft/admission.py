"""Pure proposed no-clamp budget admission; never launches any command."""
import math
GLOBAL=600
FETCH_CAP=90
SOURCE_CAP=60
DIRECT_REAP=5
HOST_LIMIT=360
SOURCE_WRAPPER_ALLOWANCE=10  # proposed, not measured
HOST_CAPS=(('XCODE_VERSION',30),('SDK_PATH',30),('SDK_VERSION',30),
           ('SWIFT_VERSION',30),('COMPILE',120),('ARCH',20),('FIXTURE',30))
HOST_NOMINAL=sum(cap for _,cap in HOST_CAPS)
HOST_PLANNED_OVERHEAD=HOST_LIMIT-HOST_NOMINAL-DIRECT_REAP
SOURCE_ADMISSION=SOURCE_CAP+DIRECT_REAP+HOST_LIMIT+SOURCE_WRAPPER_ALLOWANCE
FETCH_ADMISSION=FETCH_CAP+DIRECT_REAP+SOURCE_ADMISSION
def need(ok):
    if not ok:raise ValueError('fixed reserve blocked')
def interval(remaining,minimum):
    need(type(remaining) in (int,float) and math.isfinite(remaining) and minimum<=remaining<=GLOBAL)
def prefetch(remaining):
    # Retain the original 588..600 admission, also explicit downstream reserve.
    interval(remaining,max(588,FETCH_ADMISSION));return FETCH_CAP
def source_entry(remaining):
    interval(remaining,SOURCE_ADMISSION);return SOURCE_CAP
def host_entry(remaining):
    interval(remaining,HOST_LIMIT);return HOST_LIMIT
def next_host_cap(index,label,remaining):
    need(type(index) is int and 0<=index<len(HOST_CAPS))
    expect,cap=HOST_CAPS[index];need(label==expect)
    # One abnormal stop/reap maximum, because failure immediately blocks all
    # later commands. Check again before every command; overhead may consume
    # reserves and then reject. Never clamp a nominal cap.
    interval(remaining,sum(c for _,c in HOST_CAPS[index:])+DIRECT_REAP)
    return cap
def final_check(remaining):
    # After the last source verification, not before. No success beyond deadline.
    interval(remaining,0)
def report():
    return dict(globalSeconds=GLOBAL,fetchCap=FETCH_CAP,sourceCap=SOURCE_CAP,
                hostLimit=HOST_LIMIT,hostCaps=HOST_CAPS,hostNominal=HOST_NOMINAL,
                directReap=DIRECT_REAP,plannedHostOverhead=HOST_PLANNED_OVERHEAD,
                plannedSourceWrapperOverhead=SOURCE_WRAPPER_ALLOWANCE,
                sourceAdmission=SOURCE_ADMISSION,fetchAdmission=FETCH_ADMISSION,
                unallocatedBeforeSource=GLOBAL-FETCH_CAP-DIRECT_REAP-SOURCE_ADMISSION,
                wholeJobBoundProven=False,actualTimingCauseProven=False)
