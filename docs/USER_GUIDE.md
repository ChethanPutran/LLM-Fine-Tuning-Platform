# User guide

## Settings

**Settings** (admins) shows the configuration in effect, read from `backend/.env`. Most values are changed by editing
that file and restarting the API. A few can be changed on the screen: enter a value within the range shown next to it
and press **Save**. A value out of range is refused, with the reason under the field.

| Setting | Variable | Takes effect |
|---|---|---|
| Parallel steps | `PIPELINE_WORKERS` | At once (the local worker pool is resized) |
| Upload limit (MB) | `MAX_UPLOAD_MB` | From the next upload |
| Scraper rate ceiling (requests/s) | `SCRAPER_MAX_REQUESTS_PER_SECOND` | From the next run; shared workers after they restart |

Saved values are kept in `var/config/runtime_settings.json` and override `backend/.env`; delete that file (and restart)
to go back to the `.env` values. Every change is recorded in the audit log.
