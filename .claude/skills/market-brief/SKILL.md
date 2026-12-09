---
name: market-brief
description: Gold and Bitcoin market brief — current prices (XAU/USD, Egyptian gold 21K/24K per gram, BTC/USD) with source and time, levels, trend, the week's macro calendar and scenarios with invalidation; optionally logs a trade to the journal. Research only, never trades. Use for "how's gold/bitcoin", "brief", or journaling a trade.
argument-hint: "[gold | btc | both] [journal: details of a trade]"
---
# Market brief (research, not advice)

Request: $ARGUMENTS (default: both)

Hand this to `market-analyst`:

1. Fetch prices from at least two public sources per instrument; show value, % change 24h/7d, the
   source and the Cairo time of each. If sources disagree by more than 0.5%, say so.
2. Levels: last 20-day high/low, 50/200-day moving averages, nearest round numbers; trend on daily
   and 4h in one line each.
3. Calendar: the next 7 days of events that move gold (US CPI, FOMC, NFP, DXY, yields) and BTC (ETF
   flows, major unlocks, regulation news) with dates in Africa/Cairo.
4. Scenarios: bullish / bearish / range, each with the trigger level and the level that invalidates it.
5. If the request includes a trade, append a row to `output/trading/journal.xlsx` and show the risk
   in R and as % of account.
6. End with: «ده تحليل وبحث، مش نصيحة مالية. القرار والمخاطرة عليك.»

Never place or suggest placing orders on the owner's behalf; never ask for exchange keys.
