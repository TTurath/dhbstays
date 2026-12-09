# Deploy: MongoDB Atlas + Heroku + app.dhbstays.net

Everything here uses GitHub Student Developer Pack offers. You do these steps in your own
browser and terminal: they need your logins, and some ask for a card (no charge within the credits).

dhbstays.net (WordPress on Hostinger) is **not touched**. Only a new `app` subdomain is added.

## 1. Database — MongoDB Atlas

1. Redeem the Atlas offer from the Student Pack page, then sign in at cloud.mongodb.com.
2. Create a cluster. Free **M0** is enough to start; pick a region close to Egypt
   (e.g. AWS Frankfurt `eu-central-1` or Bahrain `me-south-1` if offered).
3. Database Access → add user `dhb-app` with a long generated password, role *readWrite* on `dhbstays`.
4. Network Access → add `0.0.0.0/0` (Heroku has no fixed IPs; the password protects the database).
5. Connect → Drivers → copy the `mongodb+srv://...` string and put the password in it.
   Keep it secret: it goes only into Heroku config (step 2), never into git or chat.

Atlas runs a replica set, which the app needs for its booking transactions.

## 2. App — Heroku

Redeem the Heroku Student offer ($13/month credit for 24 months; a **Basic** dyno costs $7).

```bash
heroku login
heroku create dhb-stays-app --region eu
heroku buildpacks:set heroku/nodejs -a dhb-stays-app
heroku config:set -a dhb-stays-app NODE_ENV=production TRUST_PROXY=2 \
  SESSION_SECRET="$(node -e "console.log(require('crypto').randomBytes(32).toString('base64url'))")"
heroku config:set -a dhb-stays-app MONGODB_URI='mongodb+srv://dhb-app:...@.../?retryWrites=true&w=majority'
```

The app lives in a subfolder of the repo, so deploy that folder:

```bash
git subtree push --prefix products/dhb-stays-web heroku main
```

(Or connect the GitHub repo in the Heroku dashboard and use the
`heroku-buildpack-monorepo` buildpack with `APP_BASE=products/dhb-stays-web`.)

Create the first admin account:

```bash
heroku run -a dhb-stays-app "ADMIN_USERNAME=owner ADMIN_PASSWORD='choose-a-long-password' npm run create-admin"
```

Check: `https://dhb-stays-app.herokuapp.com/health` → `{"ok":true}`.

## 3. Domain — app.dhbstays.net (Cloudflare)

dhbstays.net's DNS is on Cloudflare.

```bash
heroku domains:add app.dhbstays.net -a dhb-stays-app   # prints a DNS target like xyz.herokudns.com
heroku certs:auto:enable -a dhb-stays-app
```

In Cloudflare → dhbstays.net → DNS → Add record:

| Type | Name | Target | Proxy |
|---|---|---|---|
| CNAME | `app` | the DNS target Heroku printed | Proxied (orange cloud) |

Cloudflare SSL/TLS mode must be **Full (strict)**. Then open https://app.dhbstays.net.

`TRUST_PROXY=2` matches Cloudflare + Heroku router (so the login throttle sees the real visitor IP).
If you turn the Cloudflare proxy off (grey cloud), set `TRUST_PROXY=1`.

## 4. Monitoring

See [DATADOG.md](DATADOG.md) for traces, logs, dashboards and connecting Datadog to Claude.

## Costs (monthly)

| Item | Cost | Paid by |
|---|---|---|
| Heroku Basic dyno | $7 | Student credit ($13/mo, 24 months) |
| MongoDB Atlas M0 | $0 | free tier ($50 Student credit kept for later M10) |
| Cloudflare DNS | $0 | already in use |
| Datadog | $0 | Student Pack Datadog Pro |
