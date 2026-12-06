# backups/

Timestamped running-config backups, one file per device:
`backups/<hostname>_<YYYY-MM-DD_HHMMSS>.cfg`

Real backups are **gitignored** (see `.gitignore`) — they can contain
sensitive data and must never be committed. Only the sample file
`sample-core-01_2026-12-02.cfg` is committed, as an example of the format.
It is sample data, not a real device config.
