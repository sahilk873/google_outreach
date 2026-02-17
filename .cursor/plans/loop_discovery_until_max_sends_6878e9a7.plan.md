---
name: Loop discovery until max sends
overview: When max_startups is set, treat it as a target for how many emails to send. If the first discovery run does not yield enough sends, re-run discovery (and process) in a loop until total sends reach max_startups or no new companies can be found.
todos: []
isProject: false
---

# Loop discovery until max sends

## Goal

If **max_startups** is set (e.g. 100), treat it as the **maximum number of emails to send** in this run. When we finish processing one discovery batch and have sent fewer than that many emails, run discovery again (filter already-emailed, process more) and repeat until either we have sent **max_startups** emails or a discovery run yields no new companies to process.

When **max_startups** is **None**, behavior stays as today: one discovery run, process all (after filtering already-emailed), no loop.

## Semantic change

- **Today:** `max_startups` caps how many companies we *take from the discovery list* (before processing). Sent count can be lower (no email, skip confirm, send fail).
- **After:** `max_startups` = **max number of emails to send** in this invocation. We may run discovery multiple times; each run’s list is filtered by already-emailed, then we process until we’ve sent that many or run out of new companies.

## Implementation

**File:** [manager.py](manager.py) — `OutreachManager.run()`

1. **When `max_startups` is None**
  Keep current flow: one call to `_discover_startups_merged(criteria)`, filter already-emailed, set `self.result.discovered = to_process`, then the existing “one company at a time” loop. No outer loop.
2. **When `max_startups` is set (e.g. 100)**
  - Introduce `**sent_so_far = 0**` and an **outer loop** (e.g. `while sent_so_far < max_startups`).
  - **Each iteration:**
    - **Reload** `emailed = _load_emailed_companies(EMAILED_COMPANIES_PATH)` (so we see companies we just added in this run).
    - **Discovery:** `raw_list = await _discover_startups_merged(criteria)`.
    - **Filter:** Build `to_process` = startups whose domain is not in `emailed`; append names of skipped ones to `self.result.skipped_already_emailed` (may see same names across runs).
    - **Cap this batch:** `batch = to_process[: max_startups - sent_so_far]` (only as many as we still “need” toward the send target).
    - **If `batch` is empty:** break (no new companies; we can’t reach the target).
    - **Extend reporting:** Append `batch` to `self.result.discovered` (so `result.discovered` is the union of all companies we attempted to process across iterations).
    - **Process batch:** Existing inner loop over `batch`: for each startup, find email → draft → (confirm) → send; on each successful send, increment `sent_so_far` and call `_save_emailed_company(...)`.
    - **After batch:** If `sent_so_far >= max_startups`, break. Otherwise continue to the next iteration (run discovery again).
3. **Docstring**
  Update the `run()` docstring to say that when `max_startups` is set it is the **max number of emails to send** and that discovery may be run repeatedly until that count is reached or no new companies are found.
4. **Result fields**
  All existing result fields keep accumulating across loop iterations: `discovered` (append each batch), `sent`, `drafts`, `skipped_no_email`, `failed_send`, `skipped_already_emailed`. No new fields.

## Edge cases

- **Discovery returns nothing new** (all already in `emailed`): `to_process` is empty → `batch` empty → break.
- **Discovery returns empty list:** same → break.
- **User skips many at confirm:** `sent_so_far` grows slowly; we may do more discovery runs until we’ve sent `max_startups` or run out of new companies.

## Summary


| Where                            | Change                                                                                                                                                                                                                                                                                                                                  |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [manager.py](manager.py) `run()` | When `max_startups` is not None, wrap current logic in a `while sent_so_far < max_startups` loop: reload emailed, discovery merged, filter, batch = to_process[:max_startups - sent_so_far], process batch and count sends; break if batch empty or sent_so_far >= max_startups. When None, keep single-run behavior. Update docstring. |


No CLI/config changes; `max_startups` is already passed through. No changes to main.py or discovery agent.