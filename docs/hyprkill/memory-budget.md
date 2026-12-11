# Memory budget

The acceptance metric is `MemTotal - MemAvailable`. One GiB is 1,024 MiB.
The primary limit is 2,048 MiB, and the secondary decimal limit is
2,000,000,000 bytes. Both refer to system memory during the same test.
Record the median, nearest-rank 95th percentile and highest observed
sample separately. Preserve the boot ID, profile, scope and sample interval.

The proposed 2,048 MiB component allocation remains a hypothesis. This
snapshot illustrates why the uncontrolled live session cannot validate it.

| Component | Proposed allowance | Observed live reference |
| --- | ---: | --- |
| Kernel and unattributed memory | 250 MiB | Slab alone 488.4 MiB, of which 218.6 MiB reclaimable. Other counters overlap |
| Fedora services | 200 MiB | Includes unreadable PIDs, ineligible for a complete PSS sum |
| Hyprland | 100 MiB | Approximately 115 MiB visible PSS in the initial process sample |
| Waybar | 30 MiB | Approximately 34 MiB visible PSS |
| Notifications | 25 MiB | Approximately 44 MiB visible PSS |
| Wallpaper | 25 MiB | Process PSS is separate from texture and driver allocations |
| Portals, audio and session | 100 MiB | Several overlapping cgroups and services, with partial PSS visibility |
| Kitty and shell | 35 MiB | Approximately 56 MiB visible PSS for the existing Kitty process, before shell attribution |
| Brave, five local pages | 850 MiB | Uncontrolled Brave session approximately 1,535 MiB across 19 sampled processes |
| Codex ready in Kitty | 180 MiB | Concurrent Codex trees approximately 655 MiB, including 9 sampled processes |
| Margin | 253 MiB | Available once a controlled session is measured |

In the same full audit snapshot, the two observed app groups alone were
about 2,190 MiB PSS. This identifies a limiting workload on the present
session. It does not establish a lower bound for one Codex session and
five predefined Brave tabs.

PSS divides proportionally shared pages. RSS includes all resident
mappings per process, so summing it double-counts shared mappings. USS here
uses Private_Clean + Private_Dirty + Private_Hugetlb. SwapPss, zram original
bytes, compressed bytes and physically allocated bytes are separate.
Cgroup `memory.current` includes descendants and can overlap parent
groups. The difference between system used memory and summed visible PSS
also reflects unobservable processes, kernel allocations, availability
heuristics and accounting differences. It is not a GPU or kernel estimate.
