# Deviations from the frozen plan (append-only)

Any change to a manifest, minimum sample size, metric, grader, budget accounting, split, or gate threshold.
A gate fed by a deviation can only be reported as AMENDED-<verdict>. Format:
`## D<n> · <UTC> · <what changed> · <why> · <affected runs/gates> · <who checked (subagent id)>`


## D01 · 2026-11-27T15:08:32+00:00 · G0 duplicate comparison · proposed pending R1

The registered comparison exceeded its cutoff in both LLM cells. The complete original gate receipt is results/local_runs/resolution_law_20261128/analysis/gates/G0_unadjudicated.json (SHA-256 4eac3ab14ad31d097c2328c3ab1071c9a3228a3e9638472b9777dfd925da0d57). Its allowed truth table supplies no clean verdict for this outcome.

The plan describes this check as a test for sibling RNG reuse. Conditioning on a common prefix changes the probability distribution of the string: independent suffixes can concentrate on the same continuation. The exact independent-draw witness is in analysis/diagnostics/duplicate_toy.json. The original base suffix supplies another independent draw from the same conditional kernel at each active stopping point. Under independent sampling its cross-collision expectation equals the within-sibling collision expectation at that prefix.

The same-prefix diagnostic source (SHA-256 b81d422f0a3916095dfdbec5fdc11ad7e0f84c4139d5a65b9e59f33080814878) was ledgered after L1 generation began and before any G0 bank was sealed or inspected. Applying it for admission is a post-data amendment. The proposal uses all eligible prefixes, the original keys, complete banks, paired problem bootstrap and original numerical tolerance. The upper endpoint of the two-sided interval for excess over the independent original suffix must meet that tolerance in every LLM cell. The original fresh comparison and its misses remain in every gate decision receipt.

Only an AMENDED G0 disposition could follow. The measured curves, frozen samplers, sample sizes, outcome graders, baseline arms, costs, prediction freeze and blind gate thresholds are intact. Later results must disclose that execution proceeded conditional on this amendment if R1 agrees. Independent reviewer: R1 /root/auditor. The original preregistration is unchanged.

## D02 · 2026-11-27T15:19:27+00:00 · completion checker support for audited amendments

The original checker refused every AMENDED label even though section 0 and the frozen amendment rule require that label. The isolated before-fix reproduction is analysis/bootstrap/amended_checker_before.json. The actual signed G0 would otherwise be rejected for reporting its original failures. Original checker SHA-256 08b34abf1f3f67b58532708a6b7bebb70b5cc6b4011f4fd516df77a241a75c12. Revised checker SHA-256 cd07b4e2ed30e4d556a9a1bc8724d923b41e4316226a05b6dffe228bb6c83081.

The label maps only to an already allowed base verdict. The checker additionally requires named deviation entries, matching label and amendment IDs in the main evidence and independent auditor file, R1 agreement for the exact main evidence hash, and preserved original evidence matching its recorded hash. Relabeling amended state as a clean pass fails. The preregistration digest, thresholds, sample sizes, all other completion requirements and numerical outcomes are unchanged. The positive and negative controls are in tests/test_amended_checker.py. R1 rechecks this tool revision.

### D02 reviewer correction · 2026-11-27T15:21:35+00:00

R1 demonstrated that dropping the amendment field from state as well as changing its label would leave an amended auditor and evidence receipt on the clean path. The checker now also inspects explicit amendment markers in both linked artifacts. The extended negative control passes. Final tool SHA-256 d56342413ec2c1e2dd643374ae8aa7bbb67e55427a1851609f5b40f2264b6ce9.

## D03 · 2026-11-27T16:23:23+00:00 · guarded launcher refusal and owned termination bookkeeping

The original GPU launcher renamed FAILED before disk, memory and busy-process checks. A refused retry could therefore lose its failure marker and reuse the preceding attempt number. The CPU-only isolated reproduction is analysis/bootstrap/launcher_retry_before.json. During the failed first Q3 calibration, the synchronous signal handler also reentered Popen.wait/poll, escalated after its own child had exited, and raised before writing a terminal receipt. The previously recorded FAILED reconciliation preserves the unknown child exit status for that historical attempt.

The launcher now reads retry state before preflight, acquires the ordinary global GPU lock, rechecks immutable and attempt state, and only then rolls the failure receipt forward. It preserves old stranded failure markers and refuses an unaccounted start. The signal handler records the request; the existing watcher terminates only the owned child group outside the main wait handler. The three-attempt cap, free-resource checks, busy check, lock, timeout, child exit and expected-row seal checks remain.

Original launcher SHA-256 c2fb1ccf9ccdaac6643f4f46ba74d9869ae6c42e9601161b3d2b09f4f7846bc0. Revised launcher SHA-256 fbbd7cc31c901012af64f0b899226e8e273b3da387fd1b3c9ef94e0812fb3e62. The original bytes are archived under archives/protocol/. The already-running D1 dev bank started with the original launcher. Isolated CPU-only positive and failure controls are in tests/test_launcher_admission.py and analysis/bootstrap/launcher_retry_after.json. This changes scheduling hygiene. Scientific criteria, samples and budget units are unaffected. R1 rechecks the tool revision.

### D03 reviewer correction · 2026-11-27T16:29:56+00:00

Independent isolated CPU checks found that a launcher could observe an empty lock during owner publication and discard it as stale, that child creation failure could leave a start without a terminal receipt, and that a real admitted child exiting 75 collided with the wrapper refusal status. The exact cases are preserved in analysis/bootstrap/launcher_additional_before.json and launcher_publication_before.json. The revised launcher atomically publishes a populated owner record, serializes ownership changes with a short directory flock, preserves unreadable or live ownership, records a failed child start, and distinguishes an admitted child exit from refusal. The Python child status is retained verbatim in its receipt. Final tested SHA-256 44a496893424a1ec939087725195acdb894520cc097986b067e15d7d28af3e26. CPU-only controls: analysis/bootstrap/launcher_admission_final.json.

### D03 owned group completion · 2026-11-27T16:37:42+00:00

R1 reproduced a live owned descendant outlasting the direct child’s failure receipt, and an orphaned start being displaced before its first heartbeat. The launcher now retains ownership through cleanup of the entire admitted process group. Each new start, direct-child identity and heartbeat bind the current wrapper PID and attempt. An unfinished dead wrapper without a fresh identity refuses a contender until reconciled. The original and retry cases and a bounded TERM-resistant descendant are covered by tests/test_launcher_groups.py, with result in analysis/bootstrap/launcher_owned_groups.json. Current launcher SHA-256 6662531feb5d655209624e2f07d8458655420354dc2f5c08bb3c2dd58edf9362. The preceding revision is archived by hash.

## D04 · terminal checker distinguishes unopened gates · 2026-11-28T04:02:17+00:00

The authorized K3 state leaves G2 and G3 verdicts null. The checker attempted .startswith on those nulls and raised AttributeError on the real signed G1 branch. The original error, command and state are in analysis/bootstrap/terminal_checker_before.json. The exact pre-repair bytes are archived under archives/protocol/d56342413ec2c1e2dd643374ae8aa7bbb67e55427a1851609f5b40f2264b6ce9/check_done.py.

The terminal selector now treats a null or absent verdict as unopened. It applies the existing KILL predicate to actual verdict strings and keeps the existing independent-gate, report, fallback and common integrity checks. The new checker SHA-256 is 9a94acee2bc1b3174e9cface749998231992c758a2ebd67da41c54b25dcf5089. The former D02 amendment checks and the new positive and rejection controls passed. Their receipt is analysis/bootstrap/terminal_checker_controls.json. This repairs the completion checker only. The scientific gates, data, sampling and section 7 branch are unchanged. R1 independently verifies the repair with the final sign-off.
