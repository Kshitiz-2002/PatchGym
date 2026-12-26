# Status

Last updated 26 December 2026.

## What works

- All 20 tasks pass `validate_tasks`.
- All three systems complete a full run of 180 episodes with the fake provider, with real
  containers and real scoring.
- The cheating and isolation tests pass.
- A finished run is recognised, and an interrupted run continues with what is missing.
- The task review page, the report and the episode replays.

## What has not been done

- **No real model call has been made.** The Gemini provider is only tested against simulated
  answers. The first pilot may show problems with the live API.
- **No task has been reviewed by a human.** All 20 are marked `needs human check`.
- The numbers behind `patchgym estimate` are assumptions until the pilot has measured them.
- The result of the GitHub Actions run has not been seen, because the repository is private. The
  lint, type and unit test job was rehearsed in a Linux container with the same commands.

## Test output

`sh check.sh` on Windows, Python 3.11:

```
All checks passed!
46 files already formatted
Success: no issues found in 42 source files
75 passed, 21 deselected in 0.91s
```

`pytest -m docker`:

```
21 passed, 75 deselected in 43.87s
```

`validate_tasks`:

```
ok   easy   blog_slugs
ok   easy   expense_import
ok   easy   parking_garage
ok   easy   playlist_move
ok   easy   recipe_scaling
ok   easy   release_picker
ok   easy   sensor_report
ok   medium event_bus
ok   medium library_loans
ok   medium mail_templates
ok   medium session_cache
ok   medium statement_pages
ok   medium stock_reservation
ok   medium url_router
ok   hard   access_rights
ok   hard   invoice_discount
ok   hard   job_retries
ok   hard   note_sync
ok   hard   query_planner
ok   hard   spreadsheet_recalc
20 of 20 tasks valid, 3 runs each, 62s
```

`patchgym run full` with the fake provider, a second time after it had finished:

```
180 of 180 episodes exist, 0 to play
Run complete
```

The success rates of that run are made up by scripts, so they are not repeated here.
