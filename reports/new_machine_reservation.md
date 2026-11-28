# New Chameleon Cloud Reservation & Restore Runbook (`flattening_tests`)

This note documents the newly booked Chameleon Cloud bare-metal reservation and gives exact instructions for a future agent (or Patrick) to launch the machine once the lease starts, restore the backed-up disk snapshot, connect via SSH, sync recent work, and safely snapshot/clean up before expiry.

---

## 1. Reservation Summary

| Field | Value |
| :--- | :--- |
| **Cloud / Site** | `CHI@TACC` (`OS_CLOUD=tacc_chi_251524`, Project `CHI-251524` / `254ad72b67aa4ae0b7360408dc7ed8e2`) |
| **Lease Name** | `flattening_tests` |
| **Lease ID** | `69deabaa-aded-4919-a971-be202b0bf664` |
| **Reservation ID** | `c276e852-fef9-4a51-ad45-cbb710d2a0f9` |
| **Node Type** | `compute_icelake_r650` (allocated on `c15-21`) |
| **Start Time** | **2026-11-29 21:11:00 UTC** (**Sun Nov 29, 2026 — 4:11 PM EST**) |
| **End Time** | **2026-12-01 13:28:00 UTC** (**Tue Dec 1, 2026 — 8:28 AM EST**) |
| **Duration** | **40h 17m** (booked into the gap before the next reservation at `2026-12-01 13:38 UTC`) |
| **Network** | `sharednet1` (`1a03cf65-8fd6-4fce-94fd-bbaabe68a8e1`) |
| **SSH Keypair** | `mpl-testing-home` (fingerprint `16:ca:13:67:95:a6:f0:ae:fa:96:44:3a:7b:c3:e2:c8`, matches `~/.ssh/id_ed25519` on `home`) |
| **Previous Floating IP (available to reuse)** | `129.114.108.135` (ID `10af6e31-d8b6-4b7e-88dd-ab5a85c83562`, currently unattached) |

### Hardware Comparison vs. Previous `compute_icelake_r750`
The previous lease (`4d4c28b4-d71b-4cc5-a592-466615a1fb62`, expired `2026-11-28 12:34 UTC`) ran on `compute_icelake_r750` (2U Dell PowerEdge R750). This lease runs on **`compute_icelake_r650`** (1U Dell PowerEdge R650):
- **Identical core specs:** 2× Intel Xeon Platinum 8380 @ 2.30 GHz (Ice Lake-SP, 80 physical cores / 160 threads, 48 KiB L1d, 32 KiB L1i, 1.25 MiB L2/core, 60 MiB L3/socket), 256 GiB RAM, 480 GB Micron 5300 PRO SSD (`MTFDDAK480TDS`).
- **Minor differences:** 1U chassis instead of 2U (check sustained Turbo clocks under heavy all-core load if comparing directly against `reports/benchmark_machine.md`), BIOS `1.8.2`/`1.18.1` vs. `1.7.4`/`1.16.2`, and 1× 25 GbE Broadcom + 1× 40 GbE Mellanox ConnectX-6 NICs.

---

## 2. Backed-Up Snapshot Images (Glance on `CHI@TACC`)

All backups are stored as `shared` Glance images owned by project `254ad72b67aa4ae0b7360408dc7ed8e2` (created by `analysis/save_snapshot.sh` on top of `CC-Ubuntu26.04`):

| Image Name | Image ID | Created (UTC) | Size | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **`save_2026_11_26`** *(use this one)* | `0ce28866-c9b9-4f20-8c15-4fcd1754566c` | `2026-11-26 23:14:46Z` | 12.49 GiB | **Most recent full rootfs snapshot** (2 days before old lease expired) |
| `save_after_experiments` | `ed76ea74-b331-4fbf-bcf5-99e3694d82ae` | `2026-09-17 15:03:01Z` | 12.00 GiB | Older snapshot |
| `save_after_resetup` | `cebe1ae9-248d-4db4-b3c3-e49bf6f39773` | `2026-08-29 17:09:57Z` | 10.21 GiB | Earlier baseline snapshot |

> **Important:** Do **not** run `analysis/prepare_machine.sh` unmodified! It currently hardcodes `IMAGE_NAME=CC-Ubuntu26.04` (which boots a blank Ubuntu image instead of `save_2026_11_26`), does not source `chameleon_env.sh` / `env/bin/activate`, and allocates a brand-new floating IP instead of reusing `129.114.108.135`. Use the explicit commands in Section 3 below instead.

---

## 3. Step-by-Step: Boot the Machine & Restore Data

Wait until **after `2026-11-29 21:11 UTC` (4:11 PM EST)** so the lease is `ACTIVE`.

### Step 1 — Load OpenStack environment (from this workstation)
```bash
cd /home/patrick/code/mpl-opt-writeup/analysis
source ./chameleon_env.sh
source ./env/bin/activate
```
If your OIDC token has expired (OpenStack prompts for a device code), run `ccauth login` and approve the URL in a browser.

### Step 2 — Verify lease is `ACTIVE`
```bash
openstack reservation lease show 69deabaa-aded-4919-a971-be202b0bf664 -c status -f value
```
Wait until this prints `ACTIVE`. (If it prints `PENDING`, it hasn't reached `2026-11-29 21:11 UTC` yet.)

### Step 3 — Launch bare-metal server from the backup snapshot (`save_2026_11_26`)
Booting a 12.5 GiB bare-metal snapshot via Ironic typically takes **~10–15 minutes**:
```bash
openstack server create \
  --wait \
  --image 0ce28866-c9b9-4f20-8c15-4fcd1754566c \
  --flavor baremetal \
  --key-name mpl-testing-home \
  --nic net-id=1a03cf65-8fd6-4fce-94fd-bbaabe68a8e1 \
  --hint reservation=c276e852-fef9-4a51-ad45-cbb710d2a0f9 \
  flattening_tests
```
*(Use `--key-name mpl-testing-big-mpl` instead if connecting from `big-mpl`.)*

### Step 4 — Attach a Floating IP
Check if the previous floating IP `129.114.108.135` is still unattached (`Fixed IP Address` is `None`), and reuse it:
```bash
openstack floating ip list
# If 129.114.108.135 is unattached:
openstack server add floating ip flattening_tests 129.114.108.135
```
If `129.114.108.135` is already in use, allocate a fresh one instead:
```bash
RESERVED_IP=$(openstack floating ip create public -c floating_ip_address -f value)
echo "Allocated Floating IP: $RESERVED_IP"
openstack server add floating ip flattening_tests "$RESERVED_IP"
```

### Step 5 — SSH into the machine
Because the node's SSH host key is regenerated by `virt-sysprep` / cloud-init, clear any stale `known_hosts` entry for the IP first:
```bash
ssh-keygen -R 129.114.108.135
ssh -i ~/.ssh/id_ed25519 cc@129.114.108.135
```
*(Replace `129.114.108.135` with `$RESERVED_IP` if you allocated a new IP.)*

---

## 4. Post-Boot Checks & Syncing Work Since Nov 26

Once logged in as `cc@<ip>`:

1. **Verify restored repositories & compilers** (all were baked into `save_2026_11_26`):
   - `~/code/mlton` (compiler at `~/code/mlton/build/bin/mlton`)
   - `~/code/mpl` (compiler at `~/code/mpl/build/bin/mpl`)
   - `~/code/parallel-ml-bench`
   - `~/code/mpl-opt-writeup`
2. **Pull any commits made between `2026-11-26 23:14Z` and now** (e.g., check `git status` / `jj status` in each repo and `git fetch`/`pull` from `origin` or `scp`/`rsync` any unpushed local changes from `/home/patrick/code/...`):
   - `mpl-opt-writeup`: `git@github.com:pscollins/mpl-opt-writeup.git`
   - `mlton`: `git@github.com:pscollins/mlton`
   - `mpl`: `git@github.com:pscollins/mpl.git`
   - `parallel-ml-bench`: `git@github.com:pscollins/parallel-ml-bench.git`
3. **Verify hardware & OS settings** (sanity check vs. `reports/benchmark_machine.md`):
   ```bash
   lscpu | grep -E 'Model name|CPU\(s\)|Thread|Core|Socket|NUMA'
   uname -r
   cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
   cat /sys/devices/system/cpu/intel_pstate/no_turbo
   gcc --version
   ```
4. **Re-authenticate `ccauth` on the remote host (if needed for snapshotting later):**
   `analysis/save_snapshot.sh` explicitly excludes `home/cc/.cache/ccauth`, so if you plan to run `save_snapshot.sh` from the Chameleon node, run `ccauth login` on the node first (and confirm `/home/cc/.config/openstack/clouds.yaml` or `OS_CLIENT_CONFIG_FILE` points to `tacc_chi_251524`).

---

## 5. Before the Lease Expires (`2026-12-01 13:28 UTC` / `8:28 AM EST`)

> **WARNING — Hard deadline & shared-project safety:**
> 1. **Back up early:** This lease **cannot be extended** on `c15-21` because another user's reservation starts at `2026-12-01 13:38 UTC`. Push all code/results to GitHub (or `rsync` to your workstation) and/or run `save_snapshot.sh` **at least 60–90 minutes before `2026-12-01 13:28 UTC`** (i.e., by ~7:00 AM EST on Dec 1).
> 2. **Do NOT run `analysis/delete_machine.sh` blindly!** Project `CHI-251524` is shared with other lab members (e.g., `scheduler-testing` is currently active on `129.114.108.23`), and `delete_machine.sh` loops over and deletes **all** floating IPs in the project. If you tear down manually, delete **only** your server (`openstack server delete flattening_tests`) and your specific lease (`openstack reservation lease delete 69deabaa-aded-4919-a971-be202b0bf664`).

### To save a fresh snapshot before expiry (on the remote host):
```bash
cd ~/code/mpl-opt-writeup/analysis
OS_CLOUD=tacc_chi_251524 ./save_snapshot.sh --name=save_2026_12_01
```
*(Ensure `clouds.yaml` is present and `ccauth login` has been refreshed on the remote host first.)*
