# Harness checks (J2, J3), 2026-10-29

Run with `python -m harness.harness_checks`. Each check is one agent run with the pilot's agent, tools and system prompt.

## J2 one-tool on `anthropic/claude-sonnet-5.5`: **PASS**

- ✅ calls get_fx_rate without an error
- ✅ the stored rate 0.93422997 (EUR per USD) reaches the agent
- ✅ the answer uses it: 1.0704 USD per EUR
- Tool calls: `get_fx_rate(currency=EUR, start_date=2022-12-28, end_date=2022-12-30, as_of=2023-01-03)`
- Messages 5, errors 0, truncated 0
- Answer: USD per EUR = 1/0.93422997 ≈ 1.0704.  On 30 Dec 2022 the EUR/USD spot rate was about 1.0704 US dollars per euro. The fx tool (Datastream mid rate) quotes 0.93422997 EUR per 1 USD for that date. I inverted it: 1 / 0.93422997 ≈ 1.0704.

## J2 one-tool on `z-ai/glm-5.3`: **PASS**

- ✅ calls get_fx_rate without an error
- ✅ the stored rate 0.93422997 (EUR per USD) reaches the agent
- ✅ the answer uses it: 1.0704 USD per EUR
- Tool calls: `get_fx_rate(currency=EUR, start_date=2022-12-30, end_date=2022-12-30, as_of=2023-01-03, rate_type=spot)`
- Messages 5, errors 0, truncated 0
- Answer: The tool returned 0.93423 EUR per 1 USD (mid rate) on 2022-12-30. Inverting gives the USD-per-euro rate: 1 / 0.93423 ≈ 1.0704.  On 30 December 2022, the EUR/USD spot rate was approximately **1.0704 US dollars per euro**.  Source: get_fx_rate (Datastream mid rate) returned the rate as 0.93423 EUR per 1 USD on 2022-12-30. Inverting this figure: 1 / 0.93422997 ≈ 1.0704 USD per EUR.

## J3 two-call on `anthropic/claude-sonnet-5.5`: **PASS**

- ✅ call 1 is search_company, and it returns id 012141
- ✅ call 2 is get_fundamentals with the id from call 1
- ✅ the answer still uses call 1 (id 012141) after call 2 arrived
- ✅ and uses call 2: revenue $245,122m
- Tool calls: `search_company(query=Microsoft, as_of=2024-12-31)`; `get_fundamentals(id=012141, items=['sale'], fiscal_years=[2024], as_of=2024-12-31)`
- Messages 7, errors 0, truncated 0
- Answer: Microsoft Corp's company id from search_company is '012141' (CIK 0000789019, permno 10107). From get_fundamentals, its fiscal year 2024 revenue ('sale') was 245,122 USD millions, about $245.1 billion. The fiscal year ended 2024-06-30 and the figure was published 2024-07-30.

## J3 two-call on `z-ai/glm-5.3`: **PASS**

- ✅ call 1 is search_company, and it returns id 012141
- ✅ call 2 is get_fundamentals with the id from call 1
- ✅ the answer still uses call 1 (id 012141) after call 2 arrived
- ✅ and uses call 2: revenue $245,122m
- Tool calls: `search_company(query=Microsoft, as_of=2024-12-31)`; `get_fundamentals(id=012141, items=['sale'], fiscal_years=[2024], as_of=2024-12-31, period=annual)`
- Messages 7, errors 0, truncated 0
- Answer: I have both pieces of information. Let me submit the answer.  Microsoft's company id is **012141** (MICROSOFT CORP, found via search_company — exact name match, CIK 0000789019).  Using that id with get_fundamentals (Compustat item 'sale', annual data, fiscal year 2024), Microsoft's revenue for fiscal year 2024 (fiscal period ended June 30, 2024; published July 30, 2024) was **$245,122.0 million** (i.e., ~$245.1 billion USD).

