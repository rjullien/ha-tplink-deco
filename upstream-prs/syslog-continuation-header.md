# Preserve Deco syslog headers across long continuation gaps

## Summary

Continuation lines can lose their Deco header when it is more than 20 lines before the new log segment. Passing only the last 20 preceding lines leaves the formatter without that header.

## Change

Pass the complete fetched prefix before the new segment to `format_rfc5424`, so continuation lines inherit the most recent Deco header. Keep the existing `restamp_old` behavior. Add a regression test with more than 20 previously forwarded continuation lines between the header and new continuation lines.

## Testing

- Unfixed `main` (`c2d031c`): `FAILED tests/test_syslog_forwarder.py::test_continuation_after_long_prefix_follows_header`
- Fixed branch merged onto current `main` (`c2d031c`): `python -m pytest --no-cov tests/` — 512 passed, 1 skipped (unfixed `main`: 511 passed, 1 skipped).
- `pre-commit run --files` on the two changed files — passed.
