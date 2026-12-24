# Asterwell | Hospital management and operational reporting
[Live demonstration](https://asterwell.pandeyabhi941.workers.dev/?v=2)

Fictional records only. No clinical use. The Worker issues an anonymous cookie for seven days. Reset starts another dataset, it does not delete prior rows. No user authentication, role separation, real payments or clinical approvals. Task lists are simple trackers. There is no patient-facing portal. Records use whole INR, fixed quarter-hour appointments and IST. Collections are attributed to the visit date.

## Demo walkthrough
Register a patient, book a free slot, open the visit, check in, add charges, record a partial payment, print the invoice and inspect Analytics. Workspace exports a JSON snapshot. The browser uses plain HTML, CSS and JS with a Cloudflare Worker API and D1.

## Deploy your own demo
Run python prepare.py to regenerate seed.json. With Node and Wrangler installed and authenticated, create a fresh D1 database, update the database ID and Worker name in wrangler.toml, then run these commands for that fresh database.
    
    npx wrangler d1 execute asterwell-demo --remote --file schema.sql
    npx wrangler deploy

## MySQL 8 reporting
Use a new empty MySQL 8.0.16+ database with utf8mb4. Set MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE and optionally MYSQL_HOST in your environment. Load schema.sql first. Use either the bundled seed or a Workspace export instead of seed.json. The importer rolls back malformed or duplicate batches. Use a clean database for each snapshot.

    pip install -r requirements.txt
    mysql -u "$MYSQL_USER" -p "$MYSQL_DATABASE" < schema.sql
    python prepare.py seed.json
    mysql -u "$MYSQL_USER" -p "$MYSQL_DATABASE" < reports.sql

The ledger aggregates each child table before joining by workspace and visit. This preserves a single row per appointment and avoids inflating charges when multiple payments exist. ROW_NUMBER tracks visit order. LAG and DENSE_RANK supply repeat visit and department reports.

## Checks
python test_sql.py runs a local SQLite regression for multiple charges and payments. python test_live.py uses the local server with a fresh cookie and writes synthetic records.

## Python web edition
Run Docker Compose from this folder with a fresh local password in MYSQL_PASSWORD (shell environment or a private .env file). Run `docker compose up --build` and browse http://127.0.0.1:8000. The database initializes schema.sql once on an empty volume. The localhost service is for synthetic data only. The Python API and the Cloudflare Worker use separate databases. Publishing commits does not automatically update Cloudflare.

With Python 3.12 and the requirements installed, run `sh check.sh` for isolated API tests against SQLite. Run `python test_live.py` against the local Compose stack or set ASTERWELL_URL to the deployed URL without a trailing slash to test that environment. Tests create demo data.
