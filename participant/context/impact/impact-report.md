<!-- Written by impact.py. Do not edit by hand: run the tool again. -->
# Impact report: CHG-1

The proposed change, read from `changes/CHG-1.yaml`: `Raise the guest limit for one booking from 6 to 8`

- It is about: REQ-3
- Old words it gives: `6 guests`, `six guests`
- Read: 19 files in the five areas. Fingerprint of what was read: `95aa83096c406322db4dd18090bfd224baaf928757ac3f37a82a246a8cbe9493`
- Outside the five areas, and so not read or searched: 1 file, the proposed changes in changes/, and any name there that begins with a dot. The command `marks` lists them.

**Affected means "look here".** Whether a file really has to change, a person decides. The tool follows
marks and searches for words. It does not understand what a file says.

## Summary

| Area | Files | Affected, by identifier | Affected, by old words only | Checked, not affected | Could not be traced |
|---|---|---|---|---|---|
| Requirements | 5 | 3 | 0 | 2 | 0 |
| Code | 5 | 3 | 1 | 1 | 0 |
| Tests | 3 | 2 | 0 | 1 | 0 |
| Documentation | 4 | 1 | 1 | 1 | 1 |
| Release | 2 | 1 | 0 | 1 | 0 |

Requirements the change reaches, by following `@depends-on`:

| Requirement | Distance | Through |
|---|---|---|
| REQ-3 | named by the change | - |
| REQ-7 | 1 step away | REQ-3 |
| REQ-9 | 2 steps away | REQ-7 |

## 1. Requirements (`requirements/`)

How this area was checked: 5 of 5 files read. In each, the mark `@depends-on` was followed, and every line was searched for the old words and for the name CHG-1.

### Affected, found by identifier: 3

- `requirements/REQ-3.md`: REQ-3, named by the change
  - the change names it: `changes/CHG-1.yaml` line 4: `changes: [REQ-3]`
  - it holds the old words `6 guests`: `requirements/REQ-3.md` line 1: `# REQ-3: A booking may have at most 6 guests`
  - it holds the old words `6 guests`: `requirements/REQ-3.md` line 3: `One booking is for one party. A party of more than 6 guests is refused, and the caller is asked to telephone.`
- `requirements/REQ-7.md`: REQ-7, 1 step away, through REQ-3
  - its @depends-on names REQ-3: `requirements/REQ-7.md` line 3: `<!-- @depends-on REQ-3 -->`
- `requirements/REQ-9.md`: REQ-9, 2 steps away, through REQ-7
  - its @depends-on names REQ-7: `requirements/REQ-9.md` line 3: `<!-- @depends-on REQ-7 -->`

### Affected, found by the old words only: 0

None.

### Checked and not affected: 2

- `requirements/REQ-1.md`: no chain of @depends-on leads from the change to REQ-1, and none of the old words, nor the name CHG-1, is on any of its lines
- `requirements/REQ-12.md`: no chain of @depends-on leads from the change to REQ-12, and none of the old words, nor the name CHG-1, is on any of its lines

### Could not be traced: 0

None.

## 2. Code (`src/`)

How this area was checked: 5 of 5 files read. In each, the mark `@implements` was followed, and every line was searched for the old words and for the name CHG-1.

### Affected, found by identifier: 3

- `src/booking.py`: direct
  - its @implements names REQ-3: `src/booking.py` line 2: `# @implements REQ-1, REQ-3`
- `src/kitchen.py`: 2 steps away
  - its @implements names REQ-9, which is 2 steps away from the change: `src/kitchen.py` line 2: `# @implements REQ-9`
- `src/seating.py`: 1 step away
  - its @implements names REQ-7, which is 1 step away from the change: `src/seating.py` line 2: `# @implements REQ-7`

### Affected, found by the old words only: 1

- `src/confirmation.py`: it has no mark
  - it holds the old words `6 guests`: `src/confirmation.py` line 4: `We can seat up to 6 guests on one booking. For a larger party, please telephone."""`

### Checked and not affected: 1

- `src/hours.py`: its @implements names REQ-12 (line 2), which the change does not reach, and none of the old words, nor the name CHG-1, is on any of its lines

### Could not be traced: 0

None.

## 3. Tests (`tests/`)

How this area was checked: 3 of 3 files read. In each, the mark `@verifies` was followed, and every line was searched for the old words and for the name CHG-1.

### Affected, found by identifier: 2

- `tests/test_booking.py`: direct
  - its @verifies names REQ-3: `tests/test_booking.py` line 2: `# @verifies REQ-3`
- `tests/test_seating.py`: 1 step away
  - its @verifies names REQ-7, which is 1 step away from the change: `tests/test_seating.py` line 2: `# @verifies REQ-7, REQ-8`

### Affected, found by the old words only: 0

None.

### Checked and not affected: 1

- `tests/test_hours.py`: its @verifies names REQ-12 (line 2), which the change does not reach, and none of the old words, nor the name CHG-1, is on any of its lines

### Could not be traced: 0

None.

## 4. Documentation (`docs/`)

How this area was checked: 4 of 4 files read. In each, the mark `@describes` was followed, and every line was searched for the old words and for the name CHG-1.

### Affected, found by identifier: 1

- `docs/guide.md`: direct
  - its @describes names REQ-3: `docs/guide.md` line 3: `<!-- @describes REQ-3 -->`
  - it holds the old words `6 guests`: `docs/guide.md` line 9: `One booking can be for up to 6 guests. If you are more, please telephone us and we will see what we can do.`

### Affected, found by the old words only: 1

- `docs/faq.md`: it has no mark
  - it holds the old words `six guests`: `docs/faq.md` line 5: `**Can I bring six guests?** Yes. That is the most we can take on one booking.`

### Checked and not affected: 1

- `docs/opening.md`: its @describes names REQ-12 (line 3), which the change does not reach, and none of the old words, nor the name CHG-1, is on any of its lines

### Could not be traced: 1

- `docs/history.md`: it has no @describes mark, and none of the old words nor the name CHG-1

## 5. Release (`release/`)

How this area was checked: 2 of 2 files read. In each, the mark `@includes` was followed, and every line was searched for the old words and for the name CHG-1.

### Affected, found by identifier: 1

- `release/notes-2.3.md`: direct
  - its @includes names REQ-3: `release/notes-2.3.md` line 3: `<!-- @includes REQ-3 -->`

### Affected, found by the old words only: 0

None.

### Checked and not affected: 1

- `release/notes-2.4.md`: its @includes names REQ-12 (line 3), which the change does not reach, and none of the old words, nor the name CHG-1, is on any of its lines

### Could not be traced: 0

None.

## 6. Marks that name something the repository does not have

- REQ-8: `tests/test_seating.py` line 2: `# @verifies REQ-7, REQ-8`

Such a mark leads nowhere. It may be a slip for a requirement that IS reached. A person has to look.

## 7. The change in release

No file in `release/` carries an `@includes` mark that names CHG-1. A release file that names a reached requirement is listed in section 5. Whether it covers THIS change the tool cannot tell.

## 8. What is marked for each reached requirement

| Requirement | Distance | Code | Tests | Documentation | Release |
|---|---|---|---|---|---|
| REQ-3 | direct | `src/booking.py` | `tests/test_booking.py` | `docs/guide.md` | `release/notes-2.3.md` |
| REQ-7 | 1 step away | `src/seating.py` | `tests/test_seating.py` | nothing marked | nothing marked |
| REQ-9 | 2 steps away | `src/kitchen.py` | nothing marked | nothing marked | nothing marked |

"Nothing marked" means no file of that area carries a mark with that requirement. It does not mean that nothing there concerns it.

## 9. What this report cannot tell

- Whether a mark is true. A file marked with the wrong requirement is followed to the wrong place.
- Whether a reached requirement, or a file marked with it, really has to change.
- Whether two requirements contradict each other. The tool shows that one leans on another, and no more.
- The old limit said in other words. Only the old words the change gives are searched for, and only on one line.
- Anything about a file under "could not be traced".
- How much work any of this is. The numbers count files. They are not an estimate.
- Whether the code works. Nothing is run.

## To make this report again

```
python3 -B impact.py trace --repo REPO --change CHG-1 --out REPORT.md
```

REPO is the folder of the repository. The same files give this page again, byte for byte.
