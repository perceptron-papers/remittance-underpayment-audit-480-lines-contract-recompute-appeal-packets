# Remittance underpayment audit: 480 lines, contract recompute, appeal packets

Recomputes clinic remittance lines against contracted fee schedules in a Floo sandbox and writes per-payer appeal packets after a human approval wait.

The code behind the Perceptron Papers paper [Remittance underpayment audit: 480 lines, contract recompute, appeal packets](https://perceptronpapers.com/posts/remittance-underpayment-audit-480-lines-contract-recompute-appeal-packets), published here automatically when an editor approved the submission. What is in this repo is the validated tree from the submitted archive, not the raw archive: the exact files the desk's validation extracted, scanned and hashed.

- Article: https://perceptronpapers.com/posts/remittance-underpayment-audit-480-lines-contract-recompute-appeal-packets
- Runs on: Floo sandbox (small, keep-warm 0), Python 3 stdlib
- Perceptron submission 7e9697b9-ec5e-4332-95a7-95173addc377 (marker line: repo publishing checks for it, do not remove)

## Validation

Archive code.zip, sha256 d83614d687924bd5..., validated 2026-12-20T17:55:17.093Z. 4 files in the validated tree.

- extract: passed. 4 files extracted under the size and path guards; 0 entries excluded.
- secret scan: passed. No known secret patterns or secret-bearing filenames in the extracted files.
- structure: passed. No package.json at the archive root.
- build smoke: skipped. Submitted code is never executed in the web service. Install, build and run checks belong to a sandbox runner, which is not wired in yet.

## Run it

See the files at the root of this repo and the paper for how the code runs.
