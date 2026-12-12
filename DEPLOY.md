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
- `ANTHROPIC_API_KEY`, and `ALLOWED_EMAIL_DOMAIN=kiet.edu` if only college emails may register
- `SENTRY_DSN` if you use Sentry

Then:

    docker compose up -d --build
    docker compose exec api python -m app.seed                          # AKTU CSE semester 3 catalog (check your scheme, see README)
    docker compose exec api python -m app.seed teacher you@kiet.edu KCS301 KCS302 KCS303
    docker compose exec api python -m app.seed notes you@kiet.edu        # optional: sample notes until real ones are uploaded
    docker compose exec api python -m app.seed papers you@kiet.edu       # optional: sample past papers (practice questions and badges)

Register on the site first, then run the teacher command for that email. Check `https://<domain>/api/health`.

## Backups

    crontab -e   ->   0 3 * * *  cd /path/to/ai-university-assistant && scripts/backup.sh

Backups stay on the same server, so also copy `./backups` elsewhere (another machine, S3, `rclone`). Run `scripts/restore-check.sh` now and then.

## Updating

    git pull && docker compose up -d --build

Migrations run when the API starts. Look at `docker compose logs -f api worker` if something fails.

## Not covered

No monitoring or alerts beyond Sentry, no zero-downtime deploys (a rebuild takes the site down for a few seconds), and one server only: the worker and the database are not separated.
