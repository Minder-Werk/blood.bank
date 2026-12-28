# blood.bank

A name registry for [blood.work](https://github.com/Minder-Werk/blood.work) and functions written in Blood. Search by Dutch wordplay, English meaning or candidate symbol.

```sh
python3 bank.py bloedgang
python3 bank.py --ready heartbeat
python3 bank.py --scope fabric
python3 bank.py --build names.sqlite
python3 test_bank.py
```

Python 3.9+ with SQLite 3.24+ is sufficient. The [seed](bank.sql) also works directly with SQLite on a fresh database. The database is local. The CLI refuses to overwrite an existing file.

| Dutch cue | Function candidate | Proposed operation |
| --- | --- | --- |
| bloedgang | `blood_rush` | Prioritize a burst of work |
| gemiste hartslag | `blood_pulse_gap` | Measure time since the last heartbeat |
| bloedgroep | `blood_type_match` | Compare declared types |
| bloedlijn | `blood_line_break` | Detect a missing parent revision |
| bloedbank | `blood_bank_withdraw` | Claim a stored sample |

## Reading the bank

The **fabric** view contains the project, registry and 14 shortlisted names. The **functions** view has 1,187 candidates. Of those, 642 have proposed uses including 540 generated verb and object pairs. The other 545 are vocabulary for further design. Dutch cues include invented compounds. Candidate names carry no implementation or release commitment.

BloodCell and BloodValue are function candidates. BloodLeech and BloodFeud are undecided. Model names are separate. New function suggestions stay out of the fabric shortlist.

## Naming and allocation

Use lowercase dotted repository names such as `blood.bank` and `blood.work`. Use lowercase snake_case for a function, with a verb when the operation needs one. A dot separates path components. The registry path is independent of compiler import resolution.

```sql
PRAGMA foreign_keys = ON;
SELECT symbol, purpose FROM available WHERE purpose LIKE '%heartbeat%';
INSERT INTO bindings VALUES ('blood_pulse_gap','blood.trace.blood_pulse_gap');
```

Enable foreign keys on every connection. A binding reserves one symbol in that database. Check shared assignments into the seed and update the tests to make them persistent across builds. Never commit your local database. A local allocation does not reserve anything in another checkout.
