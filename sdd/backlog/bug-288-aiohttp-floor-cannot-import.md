# BUG-288 — `[azure]`'s `aiohttp` floor names a release no supported interpreter can import
<!-- doc: repo-only -->

Moved verbatim from [`BACKLOG.md` § 5](../BACKLOG.md#no-release-surprises) by the ADR-0040 § 5
conversion, links re-based to this directory. The index entry holds the current
diagnosis; this file is evidence and advisory prescription
([§ Item authority](../BACKLOG.md#how-this-file-works)).

`azure = [..., "aiohttp>=3.0"]`. `aiohttp==3.0.0` builds and installs from
sdist on the oldest supported interpreter and then raises
`ImportError: cannot import name 'Mapping' from 'collections'` — the 3.3
collections-ABC move, which predates every Python this package supports. The
floor therefore admits a range whose bottom cannot run anywhere.
**Measured** by resolving `[azure]` at `--resolution lowest-direct` on the
oldest supported interpreter and importing. The same shape as BUG-284's
tenacity floor: a bound copied from a plausible source and never exercised.
**Where the number came from**, per the comment above the declaration: it is
`azure-core`'s own `aiohttp>=3.0; extra == "aio"`. Inheriting an upstream's
floor inherits the interpreters it was written for, and azure-core's has not
moved since. The fix is to declare the oldest `aiohttp` that imports on the
oldest interpreter we support, then delete the row from
`infra/drift-locks/KNOWN-FINDINGS.md`.
**Not** a finding about `[azure]`'s declared *set*: the extra installs alone
and the declaration is complete — BUG-286 fixed that half.

## Re-measured, 2026-09-28

Holds. `pyproject.toml` still declares `"aiohttp>=3.0"` in `azure` with the
azure-core comment above it, and azure-core 1.41.0's metadata still reads
`aiohttp>=3.0; extra == "aio"` (`importlib.metadata.requires('azure-core')`).
Not named above: both conda recipes also pin `aiohttp >=3.0`
(`rg -n aiohttp packaging/conda-forge/`), so a fix touches them too. The
`aiohttp==3.0.0` import failure needs a floor install and was not re-run.
Found by the ADR-0040 § 5 conversion.

**RFC-0017 D3 placement (BK-394, 2026-10-15).** RFC-0017 § Impact assigned this item's re-homing to BK-394, at D3 step 1. Placement: independent of the kernel; due no later than step 4, which replaces the Azure classes.

*Frozen 2026-10-25: [RFC-0025](../rfcs/rfc-0025-freeze-kernel-line.md) froze RFC-0017's D3 steps on `frozen/kernel-driver`, so the placement above no longer applies; the item stands as framed, with no step to land by.*

## Floor-lane run, 2026-12-28

The scheduled drift-guard run 52349143107 failed the `[azure]` floor leg at
`import-extra` with a different exception from the one recorded above. Its
excerpt in the rolling issue, for `aiohttp==3.0.0` on CPython 3.11.18, ends
(paths shortened):

```
  File ".../site-packages/aiohttp/helpers.py", line 23, in <module>
    import async_timeout
  File ".../site-packages/async_timeout/__init__.py", line 7, in <module>
    class timeout:
  File ".../site-packages/async_timeout/__init__.py", line 39, in timeout
    @asyncio.coroutine
     ^^^^^^^^^^^^^^^^^
AttributeError: module 'asyncio' has no attribute 'coroutine'. Did you mean: 'coroutines'?
```

So the failure the lane reports is raised from `async_timeout`, a transitive,
and is not the `collections` import quoted above. Not read: which
`async_timeout` release the leg installed (the issue lists only the extra's
direct floors), and whether the `Mapping` failure still follows once that one
is past. The `[azure]` row in `infra/drift-locks/KNOWN-FINDINGS.md` still
quotes the `Mapping` text, and its `Review by` of 2026-12-31 has passed.
Recorded by the ID-182 refresh that acted on this run.
