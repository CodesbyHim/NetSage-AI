# Responsible AI Review Log

Human review is mandatory before any network change is made.

| Case | Decision | Correction |
|---|---|---|
| CASE-004 | Edited | False duplicate-IP finding corrected to VLAN 40 subinterface / 802.1Q issue. |
| CASE-013 | Edited | Repeated 8.8.8.8 was a DNS reference, not duplicate addressing. |
| CASE-014 | Edited | Repeated 8.8.8.8 was a DNS reference, not duplicate addressing. |
| CASE-017 | Edited | Repeated 10.50.0.0 was a network-address reference, not duplicate addressing. |
| CASE-019 | Edited | Repeated 192.168.50.0 was a network-address reference, not duplicate addressing. |
| CASE-020 | Edited | 0.0.0.0/repeated upstream references were not duplicate host IPs. |

The duplicate-IP rule was subsequently restricted to avoid treating generic/repeated IP references as duplicate host/interface assignments.
