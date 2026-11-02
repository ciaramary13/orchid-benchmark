# Harness checks (J2, J3), 2026-10-31

Run with `python -m harness.harness_checks`. Each check is one agent run with the pilot's agent, tools and system prompt.

## J2 one-tool on `openai-api/orchid/orchid01`: **PASS**

- ✅ calls get_fx_rate without an error
- ✅ the stored rate 0.93422997 (EUR per USD) reaches the agent
- ✅ the answer uses it: 1.0704 USD per EUR
- Tool calls: `get_fx_rate(currency=EUR, as_of=2023-01-03, rate_type=spot, start_date=2022-12-30, end_date=2022-12-30)`
- Messages 5, errors 0, truncated 0
- Answer: The tool returns the rate as **EUR per 1 USD** (0.93422997 on 2022-12-30). Converting to **US dollars per euro**:  1 / 0.93422997 ≈ **1.0704 USD per EUR**  So the EUR/USD spot rate on 30 Dec 2022 was approximately **$1.0704 per euro**.  On 30 Dec 2022, the EUR/USD spot rate was approximately 1.0704 US dollars per euro. The tool (get_fx_rate, source: Datastream mid rate) returned 0.93422997 EUR per 1 USD for that date; inverting gives 1 / 0.93422997 ≈ 1.0704 USD per EUR.

## J3 two-call on `openai-api/orchid/orchid01`: **PASS**

- ✅ call 1 is search_company, and it returns id 012141
- ✅ call 2 is get_fundamentals with the id from call 1
- ✅ the answer still uses call 1 (id 012141) after call 2 arrived
- ✅ and uses call 2: revenue $245,122m
- Tool calls: `search_company(as_of=2024-12-31, query=Microsoft)`; `get_fundamentals(id=012141, as_of=2024-12-31, period=annual, fiscal_years=[2024], items=['sale'])`
- Messages 7, errors 0, truncated 0
- Answer: I have both pieces of information needed.  Microsoft Corp (MICROSOFT CORP): - Company id: 012141 (from search_company) - Revenue (Compustat 'sale') for fiscal year 2024 (period ending 2024-06-30): $245,122 million USD (from get_fundamentals)

