# CampusPulse analytics: findings

> **All data here is synthetic.** It comes from `scripts/generate_synthetic_campus_data.py`, not from real users.
> I built the generator with known patterns on purpose (for example, civil repairs are slow and critical
> complaints have only 4 hours). The point is to check that my analysis finds those patterns. So these
> results test the method. They are not facts about a real campus. The planted patterns are listed in
> `data/GROUND_TRUTH.md`.

## The question

Which complaints go past their deadline, and can we tell early which ones will?

## What I did

1. **Made the data.** 5 made-up colleges, **50,000 complaints** over one year (2024-01-01 to 2024-12-31).
   - More complaints at 10:00 and 19:00, fewer on Sundays, more at the start of each semester (January and August).
   - Each department has its own typical repair time (civil about 48h, electrical 18h, plumbing 12h, housekeeping 8h, IT 6h).
   - Deadlines depend on priority: Critical 4h, High 24h, Medium 48h, Low 72h.
2. **Cleaned it.** The generator also adds mistakes on purpose. The analysis counts them and handles each one:
   - 339 rows where "resolved" came before "created": repair time left blank
   - 781 rows with no location: kept as "Unassigned Location"
   - 983 rows with no priority: kept as an "Unassigned" group (48h deadline, same as Medium)
   - 501 rows pointing to a coordinator who doesn't exist: counted and kept
3. **Loaded it into a small warehouse** (`data/campus_pulse_warehouse.db`, SQLite): 7 dimension tables
   (date, time, location, department, coordinator, category, priority) and 4 fact tables (complaints,
   status changes, deadline events, daily coordinator workload). The SQL queries are in `sql/`.
4. **Trained a model** to guess, when a complaint is created, whether it will miss its deadline.
   - Trained on Jan to Sep 2024 (37,274 rows), tested on Oct to Dec 2024 (12,726 rows).
   - It only uses what is known at the moment the complaint is created.

## What I found

### 1. The analysis finds the slow department I planted

- Civil Infrastructure & Carpentry misses its deadline most often: **67.52%**.
- IT & Wi-Fi misses least often: **18.75%**.
- Overall, **27.8%** of complaints miss their deadline.

### 2. Most complaints are quick, a few take very long

- Median time to fix: **11.3 hours**
- Average: **18.9 hours**
- Slowest 10% take more than **36.7 hours**

The average is well above the median because a small number of slow jobs pull it up.

### 3. Where complaints stop moving

| Stage | Complaints |
|---|---|
| Raised | 50,000 |
| Work started | 49,160 |
| Fixed | 44,000 |
| Closed | 37,414 (74.83%) |

The biggest drop is between "fixed" and "closed": the complaint waits for the student to confirm,
or for the 48-hour auto-close.

### 4. Late complaints can be guessed early

- Random forest on the Oct to Dec test data: ROC-AUC **0.7987**, PR-AUC **0.7332**, Brier score **0.1306**.
- A plain logistic regression scores almost the same (ROC-AUC 0.7983), so the simple model is enough.
- What matters most:
  1. Critical priority (50.89%). A 4-hour deadline is very hard to meet for physical repairs.
  2. Civil department (13.84%)
  3. Medium priority (7.53%)

## What I would suggest (if real data showed the same)

1. Give critical physical repairs (burst pipes, broken geysers) a realistic deadline, or an on-call team.
2. Give civil work more time, with check-ins along the way.
3. Look at the busiest locations (`sql/outputs/04_location_and_temporal_hotspots.csv`) before each
   semester starts and do maintenance there first.

## Limits

- The data is made up, so the results show that the method works, not how a real campus behaves.
- Real repairs also get delayed by parts, contractors and weather. The generator doesn't model any of that.
- "Closed" assumes every complaint auto-closes after 48 hours if the student does nothing.
