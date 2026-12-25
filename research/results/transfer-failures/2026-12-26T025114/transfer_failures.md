# Transfer failures: Exclusivity, Cap On Liability, Insurance

CUAD-trained classifier on the InContract contracts whose adjudicated labels have the type; model, thresholds and finding rule as in transfer_eval.py, nothing tuned. Scores are the classifier's probability for the type. A miss came close if its best score is at most 0.1 below the threshold.

| Type | Threshold | top_k | Contracts with label | Found | Missed | Missed, close (best in contract) | Missed, close (best on a labelled clause) | Missed with a passage over the threshold elsewhere |
|---|---|---|---|---|---|---|---|---|
| Exclusivity | 0.8 | 2 | 6 | 1 | 5 | 1 | 1 | 0 |
| Cap On Liability | 0.9 | 2 | 14 | 10 | 4 | 1 | 1 | 0 |
| Insurance | 0.9 | 1 | 11 | 5 | 6 | 3 | 4 | 2 |

## Exclusivity (threshold 0.8, top_k 2)

| Contract | Labelled clauses | Found | Best score in contract (passage) | Best score on a labelled clause (passage) | Passages over threshold |
|---|---|---|---|---|---|
| IN-EMP-001 | IN-EMP-001-P104 (16504-16759) | no | 0.261 (19086-19225) | 0.025 (16504-16759) | 0 |
| IN-JV-002 | IN-JV-002-P163 (30780-30927); IN-JV-002-P191 (35819-36067); IN-JV-002-P192 (36069-36198); IN-JV-002-P193 (36200-36699); IN-JV-002-P194 (36701-36813) | yes | 0.969 (35819-36067) | 0.969 (35819-36067) | 2 |
| IN-SERV-004 | IN-SERV-004-P011 (1926-2172) | no | 0.233 (2376-2767) | 0.052 (1926-2172) | 0 |
| IN-SERV-005 | IN-SERV-005-P125 (30358-30575) | no | 0.738 (30358-30575) | 0.738 (30358-30575) | 0 |
| IN-SHA-001 | IN-SHA-001-P121 (20816-21231); IN-SHA-001-P123 (21508-22145); IN-SHA-001-P254 (46872-47177); IN-SHA-001-P257 (48332-48562) | no | 0.531 (16491-16627) | 0.228 (48332-48562) | 0 |
| IN-SUP-001 | IN-SUP-001-P185 (36243-36406); IN-SUP-001-P186 (36408-36542) | no | 0.464 (10327-10595) | 0.424 (36243-36406) | 0 |

## Cap On Liability (threshold 0.9, top_k 2)

| Contract | Labelled clauses | Found | Best score in contract (passage) | Best score on a labelled clause (passage) | Passages over threshold |
|---|---|---|---|---|---|
| IN-DEB-002 | IN-DEB-002-P308 (59215-59557) | yes | 0.999 (59215-59557) | 0.999 (59215-59557) | 1 |
| IN-DEB-003 | IN-DEB-003-P339 (63200-63540) | yes | 0.999 (63200-63540) | 0.999 (63200-63540) | 1 |
| IN-GOV-001 | IN-GOV-001-P039 (9477-9813); IN-GOV-001-P056 (13117-13455) | no | 0.466 (16156-16426) | 0.140 (13117-13455) | 0 |
| IN-LEASE-001 | IN-LEASE-001-P154 (30119-30473) | yes | 1.000 (30119-30473) | 1.000 (30119-30473) | 1 |
| IN-LEASE-002 | IN-LEASE-002-P244 (42408-42761) | yes | 1.000 (42408-42761) | 1.000 (42408-42761) | 1 |
| IN-LEASE-009 | IN-LEASE-009-P142 (29897-30428) | yes | 0.999 (29897-30428) | 0.999 (29897-30428) | 1 |
| IN-LEASE-011 | IN-LEASE-011-P090 (17553-17664) | no | 0.801 (17553-17664) | 0.801 (17553-17664) | 0 |
| IN-LEASE-014 | IN-LEASE-014-P070 (16747-17440); IN-LEASE-014-P071 (17442-17778) | no | 0.589 (13397-13577) | 0.171 (17442-17778) | 0 |
| IN-LIC-001 | IN-LIC-001-P043 (9974-10241); IN-LIC-001-P048 (10599-10754); IN-LIC-001-P049 (10755-10910) | yes | 1.000 (9974-10241) | 1.000 (9974-10241) | 3 |
| IN-LOAN-007 | IN-LOAN-007-P333 (76593-76953) | no | 0.254 (44860-44938) | 0.248 (76593-76953) | 0 |
| IN-SERV-001 | IN-SERV-001-P165 (28450-28758) | yes | 0.950 (28450-28758) | 0.950 (28450-28758) | 1 |
| IN-SERV-002 | IN-SERV-002-P247 (37541-38018); IN-SERV-002-P248 (38020-38181); IN-SERV-002-P249 (38183-38890); IN-SERV-002-P256 (39756-40372) | yes | 1.000 (38183-38890) | 1.000 (38183-38890) | 5 |
| IN-SUP-001 | IN-SUP-001-P249 (52349-52767) | yes | 1.000 (52349-52767) | 1.000 (52349-52767) | 1 |
| IN-SUP-002 | IN-SUP-002-P039 (5439-5736); IN-SUP-002-P040 (5737-5859); IN-SUP-002-P051 (9128-9479) | yes | 0.999 (9128-9479) | 0.999 (9128-9479) | 1 |

## Insurance (threshold 0.9, top_k 1)

| Contract | Labelled clauses | Found | Best score in contract (passage) | Best score on a labelled clause (passage) | Passages over threshold |
|---|---|---|---|---|---|
| IN-DEB-001 | IN-DEB-001-P052 (7333-7471) | no | 0.481 (7333-7471) | 0.481 (7333-7471) | 0 |
| IN-EMP-001 | IN-EMP-001-P033 (3751-4049); IN-EMP-001-P034 (4051-4310) | no | 0.979 (3666-3750) | 0.803 (4051-4310) | 1 |
| IN-GOV-003 | IN-GOV-003-P051 (13102-13356); IN-GOV-003-P052 (13357-13563); IN-GOV-003-P054 (13660-13937) | no | 0.995 (25806-25882) | 0.679 (13102-13356) | 3 |
| IN-LEASE-001 | IN-LEASE-001-P119 (22185-22702); IN-LEASE-001-P120 (22703-22914); IN-LEASE-001-P121 (22915-23175); IN-LEASE-001-P122 (23177-23335) | yes | 0.998 (22915-23175) | 0.998 (22915-23175) | 2 |
| IN-LEASE-002 | IN-LEASE-002-P209 (34469-34986); IN-LEASE-002-P210 (34987-35198); IN-LEASE-002-P211 (35199-35473); IN-LEASE-002-P212 (35474-35614) | yes | 0.999 (35199-35473) | 0.999 (35199-35473) | 2 |
| IN-LEASE-009 | IN-LEASE-009-P096 (19990-20311) | no | 0.889 (19990-20311) | 0.889 (19990-20311) | 0 |
| IN-LEASE-011 | IN-LEASE-011-P097 (19591-19811); IN-LEASE-011-P098 (19813-20035) | no | 0.860 (19591-19811) | 0.860 (19591-19811) | 0 |
| IN-LEASE-013 | IN-LEASE-013-P047 (11315-11536); IN-LEASE-013-P048 (11537-11715) | yes | 0.999 (11315-11536) | 0.999 (11315-11536) | 1 |
| IN-LEASE-015 | IN-LEASE-015-P090 (18500-18703) | no | 0.871 (18500-18703) | 0.871 (18500-18703) | 0 |
| IN-LEASE-016 | IN-LEASE-016-P074 (18407-18861); IN-LEASE-016-P105 (26928-27182) | yes | 0.954 (26928-27182) | 0.954 (26928-27182) | 1 |
| IN-LOAN-007 | IN-LOAN-007-P158 (37308-37465); IN-LOAN-007-P159 (37466-37655); IN-LOAN-007-P160 (37656-37866) | yes | 0.978 (37308-37465) | 0.978 (37308-37465) | 2 |
