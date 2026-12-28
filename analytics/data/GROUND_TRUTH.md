# CampusPulse synthetic data: what was planted

> All of this data is made up. It is used to test the analysis, not to describe a real campus.

- **Dates**: 2024-01-01 00:00:00 to 2024-12-31 23:59:59 (content hash: `03ea8966971e2a91`)
- **Complaints**: 50,000
- **Random seed**: 42

## 1. Colleges

| ID | Name | Type | Complaints | Late | Late % |
|---|---|---|---|---|---|
| `INST_1` | Apex Institute of Technology | Engineering University | 22,000 | 6,283 | 28.56% |
| `INST_2` | Metropolitan Medical College & Hospital | Medical College | 7,000 | 1,904 | 27.2% |
| `INST_3` | St. Xavier College of Arts & Sciences | Arts & Sciences College | 6,000 | 1,618 | 26.97% |
| `INST_4` | National School of Business | Business School | 4,000 | 1,074 | 26.85% |
| `INST_5` | Greenwood Fully Residential University | Residential Campus | 11,000 | 3,085 | 28.05% |
| **TOTAL** | **5 colleges** | - | **50,000** | **13,964** | **27.93%** |

## 2. Mistakes added on purpose (for the cleaning step)

| Mistake | What it looks like | Rate | Rows |
|---|---|---|---|
| Missing `location_id` | Complaint has no location | 1.5% | 781 |
| Dates in the wrong order | `resolved_at` before `created_at` | 0.8% | 339 |
| Missing priority | Complaint has no priority | 2.0% | 983 |
| Unknown coordinator | Assigned to a staff ID that doesn't exist | 1.0% | 501 |

## 3. Slow spots added on purpose

- **Civil department**: slowest repairs (typical 48h), so it misses deadlines most.
- **Slow coordinators**: `COORD_1_CIVIL_1`, `COORD_5_CIVIL_1`, and `COORD_1_PLUMB_2` are 30-35% slower than others, to check that the coordinator ranking query finds them.
- **Old hostels**: older hostels (e.g. Mandakini Hostel) get more repeat complaints.
