# Deploying on one server with HTTPS

Caddy gets and renews the certificate by itself. Only ports 80 and 443 are open; the database, API and web containers are not published.

## You need

- A Linux server with Docker and the Compose plugin. RAM is untested: the embedding model, Tesseract and Postgres share it, so start with 4 GB and watch `docker stats`.
- A domain whose **A record points at the server's IP** (Caddy cannot get a certificate before that works).
- Firewall: allow 22, 80 and 443 only.

## First time

    git clone https://github.com/Chandan-yad/ai-university-assistant && cd ai-university-assistant
    cp .env.example .env

Edit `.env`:

- `POSTGRES_PASSWORD` and `JWT_SECRET` (`python3 -c "import secrets; print(secrets.token_urlsafe(48))"`)
- `DOMAIN=study.example.com` and `COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml` (uncomment both)
- `ADMIN_EMAIL` and `ADMIN_PASSWORD` (the first admin)
- `ANTHROPIC_API_KEY`, and `ALLOWED_EMAIL_DOMAIN=kiet.edu` if only college emails may register
- `SENTRY_DSN` if you use Sentry

Then:

    docker compose up -d --build
    # the catalog (AKTU CSE semester 3, check your scheme, see README) is added by the api container on every start
    # the first admin (ADMIN_EMAIL / ADMIN_PASSWORD in .env) and sample notes and papers for every subject are added too

Log in from the **Admin** tab with `ADMIN_EMAIL` and `ADMIN_PASSWORD` (set both in `.env` before the first start; use a long password). In *Admin dashboard > People* create the faculty accounts and tick their subjects. Faculty log in from the **Faculty** tab; students sign up themselves. Check `https://<domain>/api/health`.
Set `LOAD_SAMPLE_MATERIAL=false` once you have real notes (an admin can delete the sample files from each subject page; they come back on restart while it is `true`).

## Backups

    crontab -e   ->   0 3 * * *  cd /path/to/ai-university-assistant && scripts/backup.sh

Backups stay on the same server, so also copy `./backups` elsewhere (another machine, S3, `rclone`). Run `scripts/restore-check.sh` now and then.

## Updating

    git pull && docker compose up -d --build

Migrations run when the API starts. Look at `docker compose logs -f api worker` if something fails.

## Not covered

No monitoring or alerts beyond Sentry, no zero-downtime deploys (a rebuild takes the site down for a few seconds), and one server only: the worker and the database are not separated.
