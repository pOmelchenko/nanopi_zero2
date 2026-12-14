# Armbian Ubuntu Minimal с microSD на eMMC

[№7](https://github.com/pOmelchenko/nanopi_zero2/issues/7) · [Маршруты](README.md) · [Матрица](../../reference/os-matrix.md)

## Resolute Minimal · 26.11.0-trunk.137

- [Installation and device setup](../../guides/armbian-ubuntu.md)
- [2026-12-14 · Image verification, SD, eMMC and test results](../../reference/validation/armbian-ubuntu-2026-12-14.md)
- [Shared procedure](README.md) · [Hardware checks](checks.md)

Use the verified archive linked in the guide. Record the filename, both
digests and the signature verification. If the catalog changes, record the
new candidate before testing. Compare the installer, loader, kernel, DTB
and Python packages to the recorded release before reusing its steps.

## Remaining verification

Replay the published guide independently from the stock archive on a
fixture approved for replacement. Link the exact guide revision, record
both baselines and compare the deviations. Reapplying overlays verifies
the peripheral setup only. Direct USB-C installation belongs to
[#31](https://github.com/pOmelchenko/nanopi_zero2/issues/31).
