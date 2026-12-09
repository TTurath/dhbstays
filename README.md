# STRAK Agency 🤖

**An AI software & project-management agency that runs on Claude Code** — 16 specialist
agents, 6 workflows, open-source skills, and GitHub automation. First client project:
**DHB Stays** (property-management system for short stays).

<div dir="rtl">

## بالعربي

**STRAK** وكالة برمجة وإدارة مشاريع بالذكاء الاصطناعي، شغّالة على Claude Code:

- **16 وكيل متخصص**: مدير مشاريع، مهندس معماري، مطوّر باك إند وفرونت إند، Google Apps Script، قواعد بيانات، DevOps، اختبار جودة، مراجعة كود، أمان، تصميم UX، تسويق، تحليل بيانات، خدمة عملاء، وباحث.
- **6 أوامر عمل**: `/kickoff` لبدء مشروع، `/plan-sprint` لتخطيط الأسبوع، `/swarm` لتشغيل كذا وكيل بالتوازي، `/ship` لفتح PR، `/standup` للتقرير، `/client-update` لتحديث العميل.
- **على GitHub**: اكتب `@claude` في أي Issue أو أضف الملصق `agency`، والوكالة تشتغل وترد عليك. وكل يوم أحد الساعة 8:17 صباحاً بتوقيت القاهرة بتنزل تقرير أسبوعي.
- **أمان**: ممنوع رفع أسرار أو بيانات شخصية للضيوف، وممنوع الدمج في `main` بدون موافقتك.

### البداية
1. `bash scripts/setup.sh` (بيثبّت Claude Code والإضافات).
2. شغّل `claude` في الفولدر ووافق على الثقة في المجلد.
3. جرّب: `/kickoff موقع حجز لـ DHB Stays`

</div>

## Quick start

```bash
git clone https://github.com/TTurath/dhbstays && cd dhbstays
bash scripts/setup.sh        # installs Claude Code, checks gh/node, installs plugins
claude                       # log in, trust the folder
```

Then inside Claude Code:

```text
/kickoff a direct-booking website for DHB Stays
/plan-sprint dhb-stays
/swarm sprint
/standup 7 days
```

## What's inside

| | |
|---|---|
| **Agents** (`.claude/agents/`) | project-manager · product-strategist · software-architect · backend-engineer · frontend-engineer · apps-script-engineer · database-engineer · devops-engineer · qa-engineer · code-reviewer · security-auditor · ux-designer · content-marketer · data-analyst · client-success · researcher |
| **Workflows** (`.claude/skills/`) | kickoff · plan-sprint · swarm · ship · standup · client-update |
| **Plugins** | 13 open-source plugins from Anthropic's marketplaces — see [docs/PLUGINS.md](docs/PLUGINS.md) |
| **Projects** (`projects/`) | One folder per client: brief, plan, status, updates |
| **Products** (`products/`) | [DHB Stays PMS](products/dhb-stays-pms/) — Google Sheets + Apps Script |
| **Automation** (`.github/workflows/`) | `@claude` on issues/PRs · weekly standup · validation CI |

How it fits together, and how it compares with ruflo: [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md).

## GitHub automation setup (one time)

1. On your machine: `claude setup-token` → copy the token.
2. Repo **Settings → Secrets and variables → Actions → New repository secret**:
   name `CLAUDE_CODE_OAUTH_TOKEN`, paste the token.
3. Install the Claude GitHub app on this repo: https://github.com/apps/claude
4. Open an issue with the **New project request** form and add the `agency` label.

This uses your Claude subscription — no separate API billing.

## Use it for your own agency

Fork it, change `agency.json` (name, departments), edit the agents in `.claude/agents/`,
and run `node scripts/validate.mjs`. Contributions welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
