# DHB Stays PMS (Google Sheets + Apps Script)

Property-management system for short-stay units: reservations, guests, units, prices,
cleaning, maintenance and an audit log, all inside one Google Spreadsheet.

| File | What it holds |
|---|---|
| `00_Core.gs` | Global `DHB` config, date/number/phone helpers, country codes, sheet helpers, audit log |
| `01_Setup_V2.gs` | `DHB_SETUP_V2(mode)`: creates and formats all 16 sheets, validations, named ranges |

## Install

1. Open the spreadsheet → **Extensions → Apps Script**.
2. Create two script files with the same names and paste each file in.
3. Run `DHB_SETUP_V2()` once (safe mode only creates/formats; it never deletes data).
4. Optional: run `DHB_CORE_SELF_TEST()` and check **Executions** for the log.

`DHB_SETUP_V2("soft_reset")` clears operational data. `DHB_SETUP_V2("hard_reset")` clears almost
everything except Users, Settings, CountryCodes and README. **Back up first.**

## Status

- Syntax-checked; every called function is defined.
- Not yet run against a live spreadsheet. Owner agent: `apps-script-engineer`.

## Personal data

Guest names, phone numbers and IDs live only in the spreadsheet. Never export them into this
repository (`output/` and `*.csv` exports are git-ignored).
