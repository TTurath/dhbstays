# FreeLLMAPI — free LLM tiers behind one local endpoint

[FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi) (MIT, by `tashfeenahmed`) is a small server
you run on your own machine. You add your own free-tier keys from providers such as Google AI Studio,
Groq, Cerebras, Mistral and OpenRouter in its dashboard. It then serves them all from one
OpenAI-compatible endpoint, `http://127.0.0.1:3001/v1`, and moves to the next provider when one hits
its limit. Added with the owner's OK on 2026-12-09.

## The rule first — القاعدة الأهم

**No guest or personal data goes through it.** That means no guest names, phones, national IDs,
booking details, party member data or grades. Many free tiers may use what you send to train their
models, and each provider's terms still apply. Use it for experiments, drafts of generic text,
coding help and research. For hotel work with real guest data, use Claude or the hotel's Google AI Pro.

> ممنوع تعدّي عليه أي بيانات ضيوف أو بيانات شخصية: أسماء، تليفونات، أرقام قومية، حجوزات، بيانات أعضاء الحزب أو الدرجات.
> الباقات المجانية ممكن تستخدم الكلام في تدريب الموديلات. استخدمه للتجارب والكود والبحث بس.

Also from the providers' terms and the project's README:
- One account per provider. Don't resell it and don't share your endpoint or key with anyone.
- It's for personal experiments, not production. Nothing in `products/` may depend on it.

## Install (local only)

Needs Docker (on Linux, Docker Engine 28 or later: older versions let other hosts on your network reach
ports bound to 127.0.0.1, so the script refuses them). From the repo root:

```bash
scripts/setup-freellmapi.sh          # fetch v0.16.70, write .env, build and start on 127.0.0.1:3001
scripts/setup-freellmapi.sh status   # container state + ping
scripts/setup-freellmapi.sh stop
```

What the script does, and why:
- Clones the **official** repository at a pinned tag, checks that the tag still points to the expected
  commit, and puts it into `.freellmapi/` (git-ignored, mode 700) and builds from that source. It doesn't use the project's `curl … | bash` installer or the moving `:latest` image.
  Copies of the project exist under other names on GitHub and Gitee; use only `tashfeenahmed/freellmapi`.
- Writes `.freellmapi/.env` (mode 600) with a random `ENCRYPTION_KEY`. Provider keys are encrypted with
  it (AES-256-GCM) in a Docker volume. Losing the `.env` means re-entering the provider keys.
- Forces `HOST_BIND=127.0.0.1`, so only this machine can reach it, and `WRAPPED_ENABLED=false`.
- Leaves the optional Watchtower auto-update off; it would need the Docker socket.

To upgrade, change `FREELLMAPI_TAG` and `FREELLMAPI_COMMIT` in the script after reading the release notes, then run it again.

## First run

1. Right after `up`, open <http://127.0.0.1:3001> and create the dashboard account. Until you do, any
   program on this machine could create it first. Keep the password in your password manager.
2. **Keys** page: add each provider's free key. Keys go into the dashboard only, never into this
   repository, `.env.example` or a chat.
3. Copy the unified key (starts with `freellmapi-`) and use it as the bearer token from any
   OpenAI-compatible client:

```bash
curl http://127.0.0.1:3001/v1/chat/completions \
  -H "Authorization: Bearer $FREELLMAPI_KEY" -H "Content-Type: application/json" \
  -d '{"model":"auto","messages":[{"role":"user","content":"Say hi"}]}'
```

## What leaves your machine

Checked in the v0.16.x source on 2026-12-09:
- Your prompts go to whichever provider the router picks, under that provider's terms.
- Twice a day it downloads a signed model catalog from `api.freellmapi.co`. The README says that server
  never sees prompts, replies or keys. Set `CATALOG_SYNC_DISABLED=1` in `.freellmapi/.env` to stop it,
  but then the model list goes stale.
- The "Wrapped" year video would send aggregate usage counts to `wrapped.freellmapi.co`, but only after a
  click. The script turns it off.
- The dashboard's "Check for updates" asks `api.github.com` / `github.com` for the latest release.
- Request analytics (IP, user agent, tokens) stay in the local database.
- There's an optional paid Premium plan ($19/year). The agency doesn't need it; don't buy it without the owner's OK.

## Where it fits

See `docs/AI-STACK.md`. Use FreeLLMAPI for throwaway experiments and bulk generic text, so Claude's usage
goes to the real work. It is not wired into any agent, skill or GitHub workflow.
