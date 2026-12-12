# Sample repository: a made-up restaurant's booking system

Written by an AI assistant (Claude) at the participant's direction. Everything here is made up: the restaurant,
the requirements, the code, the tests, the pages and the release notes. It exists to be traced, not to be run.

| Folder | Area | The mark its files carry |
|---|---|---|
| `requirements/` | requirements | `@depends-on` and the requirements this one leans on |
| `src/` | code | `@implements` and the requirements it carries out |
| `tests/` | tests | `@verifies` and the requirements it checks |
| `docs/` | documentation | `@describes` and the requirements it explains |
| `release/` | release | `@includes` and the changes or requirements a release carries |
| `changes/` | a proposed change | no mark: the file itself says what it changes |

A requirement's identifier is the name of its file: `requirements/REQ-3.md` is REQ-3. A mark is written in a
comment, as an `@` word followed by identifiers, for example `@implements REQ-1, REQ-3`.

Some files here carry no mark, and one mark names a requirement that does not exist. That is deliberate. They are
not listed here: finding them is the trace's job.
