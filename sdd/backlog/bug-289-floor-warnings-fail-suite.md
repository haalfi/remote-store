# BUG-289 — Two floors are clean for a user and red for the suite, because the suite rejects warnings
<!-- doc: repo-only -->

Moved verbatim from [`BACKLOG.md` § 5](../BACKLOG.md#no-release-surprises) by the ADR-0040 § 5
conversion, links re-based to this directory. The index entry holds the current
diagnosis; this file is evidence and advisory prescription
([§ Item authority](../BACKLOG.md#how-this-file-works)).

The floor lane runs each extra's existing pytest target, and that target
inherits this repo's `filterwarnings = error`. Two floors therefore fail on
warnings rather than on breakage, which a user at the same versions would
never see as a failure:
- **`[sftp]`, `paramiko==3.1.0`.** `paramiko/pkey.py` reads
  `algorithms.TripleDES`, which current `cryptography` answers with
  `CryptographyDeprecationWarning: TripleDES has been moved to
  cryptography.hazmat.decrepit.ciphers.algorithms.TripleDES and will be
  removed … in 48.0.0`. Collection of `tests/e2e/conftest.py` dies on it.
- **`[s3]`, `s3fs==2024.2.0`.** 1 failed, 272 passed, 16 errors, every error
  `exceptiongroup.ExceptionGroup: multiple unraisable exception warnings`
  from pytest's unraisable plugin against the old aiobotocore session
  teardown.
**Measured** by the floor lane's own fourth dry run on the oldest supported
interpreter; both are registered in `infra/drift-locks/KNOWN-FINDINGS.md` so
they read as known rather than new.
**The strictness is deliberate and is not the defect.** A floor whose
combination with current transitives emits deprecation warnings is a floor
about to break, and the lane holding it to the same bar as every other run of
those tests is what makes that visible early — which is the whole point of
watching the bottom of a range. Relaxing the warning policy for this lane
only would make the floor smoke weaker than the suite it borrows, and would
retire the signal a year before the removal lands.
**So the question this item answers is which floor to raise, not whether to
quieten the lane.** For `[sftp]`: the first paramiko that stopped reaching
the deprecated alias. For `[s3]`: the first `s3fs` whose teardown does not
leave unraisable exceptions under a current `aiobotocore`. Both need the same
install-and-run measurement per candidate release that BUG-283 through
BUG-285 used; neither number should be guessed from a changelog.
**Not** a request to change `filterwarnings`, and not the same class as
BUG-287 / BUG-288, whose floors fail at `import` with no test involved.

## Re-measured, 2026-09-28

Holds, with one bound. `pyproject.toml` declares `paramiko>=3.1` and
`s3fs>=2024.2.0` (`rg -n 'paramiko|s3fs' pyproject.toml`); `paramiko==3.1.0`
above is the version `lowest-direct` resolves. `filterwarnings` still opens with
`"error"`, and `infra/drift-locks/KNOWN-FINDINGS.md` still carries both BUG-289
rows (`rg -n 'BUG-289' infra/drift-locks/KNOWN-FINDINGS.md`). The quoted
warning is reproduced word for word by `python -W error -c "from
cryptography.hazmat.primitives.ciphers import algorithms; algorithms.TripleDES"`
on cryptography 50.0.1, where the alias still only warns: the announced 48.0.0
removal has not landed, which weakens "a year before the removal lands". The
s3fs figures (1 failed, 272 passed, 16 errors) need a floor install and were
not re-run. Found by the ADR-0040 § 5 conversion.

**RFC-0017 D3 placement (BK-394, 2026-10-15).** RFC-0017 § Impact assigned this item's re-homing to BK-394, at D3 step 1. Placement: the s3fs floor retires with the s3fs lane at step 2; the paramiko floor stays here and is re-checked at step 6.

*Frozen 2026-10-25: [RFC-0025](../rfcs/rfc-0025-freeze-kernel-line.md) froze RFC-0017's D3 steps on `frozen/kernel-driver`, so the placement above no longer applies: no lane retires at a step, so both floors stay here.*

## Floor-lane run, 2026-12-28

The scheduled drift-guard run 52349143107 reported different `[s3]` figures
from those above. Its pytest summary line in the rolling issue, for
`s3fs==2024.2.0` on CPython 3.11.18, reads `328 passed, 35 skipped, 4196
deselected, 12 errors in 53.25s`: 12 errors and no failure, against 1 failed
and 16 errors here. Each error line the excerpt shows is the same
`ExceptionGroup: multiple unraisable exception warnings`. Why the counts moved
was not investigated. The `[sftp]` leg failed on the same `TripleDES` warning
as above, at `paramiko==3.1.0`, still announcing removal in 48.0.0. Both rows in
`infra/drift-locks/KNOWN-FINDINGS.md` passed their `Review by` of 2026-12-31,
and the `[s3]` row still says 16 errors. Recorded by the ID-182 refresh that
acted on this run.
