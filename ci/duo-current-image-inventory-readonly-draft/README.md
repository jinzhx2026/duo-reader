# Dormant current-image, read-only Duo inventory
Exact official xcode-27 arm64 job only. Selected installed Xcode path without
changing the global default. Four read-only commands only, exact version/SDK,
current runtime inventory and global device type inventory. No provisioning,
device creation, boot, cleanup of simulator, app, network in observer, artifact,
credentials or raw output. Coarse statuses are not native readiness or
fold/physical acceptance. Unsupported or inconsistent inputs stop closed.
Each command has a 25s read budget, 1 MiB bound per stream and bounded 2s
direct-child reaping. No numeric group signals, independent 5m outer budget.
Use Linux source-only python3 -B -m unittest -q in this directory. The isolated
CLI should report unsupported here without starting commands; any future
Mac observation must be a separately authorized exact workflow child.
