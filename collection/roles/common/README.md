# Role: common

Baseline configuration for all storage nodes. Installs essential packages, configures timezone, NTP, basic kernel tuning and security updates.

## Variables
* **`common_timezone`** – system timezone (default `Europe/Amsterdam`).
* **`common_packages`** – list of baseline packages to install.
* **`common_sysctl`** – dictionary of sysctl parameters. Written to
  `/etc/sysctl.d/80-xinas-common.conf`; the role never writes to the shared
  `/etc/sysctl.conf` and strips the keys older versions left there — but only
  once both `perf_tuning` drop-ins (`/etc/sysctl.d/90-perf-net.conf`,
  `90-perf-vm.conf`) exist, so a host still on the legacy layout keeps its
  perf keys until `perf_tuning` has written them again. The task
  writes the file with `reload: false`; the `Reload sysctl` handler
  (`sysctl -e --system`) applies it, so a re-run never drops `perf_tuning`'s
  live values. See
  [docs/Installer/spec.md](../../../docs/Installer/spec.md) §3.1.
* **`chrony_service_name`** – name of the chrony service to manage (default `chrony`).
* **`chrony_package_name`** – name of the chrony package to install (default `chrony`).
* **`xinas_hostname`** – hostname to set. Defaults to `xiNAS-HWKEY`.
* **`xinas_require_avx`** – fail the play before the first `apt` call when
  the CPU does not report the `avx` flag, which xiRAID's kernel-module
  package refuses to install without (default `true`). Skipped
  automatically when `xiraid_skip_install` is true. See
  [docs/Installer/spec.md](../../../docs/Installer/spec.md) §3.1.
* **`xinas_cpuinfo_path`** – file the AVX preflight reads the `flags` line
  from (default `/proc/cpuinfo`; override only to exercise the check
  against a fixture).
* **`common_unattended_reboot`** – let unattended-upgrades reboot the node
  on its own when an update leaves `/var/run/reboot-required` (default
  `false`). A reboot drops every NFS client, so updates install but the
  reboot waits for the operator unless this is turned on. See
  [docs/Installer/spec.md](../../../docs/Installer/spec.md) §3.1.
* **`common_unattended_reboot_time`** – 24-hour `HH:MM` at which that
  reboot happens; a time already past that day means the next day
  (default `""`, meaning immediately). Quote it in YAML
  (`"22:00"`): unquoted, `10:00`–`23:59` load as integers. While
  `common_unattended_reboot` is on, anything non-empty that is not a quoted
  `HH:MM` string fails the play; while it is off the value is ignored.

Every task in the role carries the `common` tag, so `--tags common` (and
a `Requires-Rebuild: common` trailer) re-runs the whole role.

The role also carries the **existing-install preflight**, which takes no
variable of its own: when `xiraid_skip_install` is true it verifies that
`xicli` is actually on `PATH` and fails the play before the first `apt` call
when it is not. The flag skips the whole `xiraid_classic` role, so nothing
later in the run would install one, and the failure names the operator overlay
(`playbooks/group_vars/all/20-local.yml`) the sticky flag usually comes from.
See [docs/Installer/spec.md](../../../docs/Installer/spec.md) §3.1.

The role also **holds the kernel**, again with no variable of its own: it
reads the installed packages and sets `hold` on every installed kernel
image metapackage — `linux-image-generic`, `linux-image-virtual`, an HWE
variant, whichever the host carries — never on a fixed name, so a cloud
image with the virtual flavour does not fail the play. A host with none of
them (a custom kernel) gets a warning and no hold. The exact package
pattern is in [docs/Installer/spec.md](../../../docs/Installer/spec.md)
§3.1 *Kernel held*; the uninstaller does not release the hold.

## Example
```yaml
- hosts: storage_nodes
  roles:
    - role: common
```
