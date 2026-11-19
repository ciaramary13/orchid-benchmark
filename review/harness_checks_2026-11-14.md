# Harness checks (J2, J3), 2026-11-14

Run with `python -m harness.harness_checks`. Each check is one agent run with the pilot's agent, tools and system prompt.

## J2 one-tool on `openai/gpt-6.1-sol`: **PASS**

- ✅ calls get_fx_rate without an error
- ✅ the stored rate 0.93422997 (EUR per USD) reaches the agent
- ✅ the answer uses it: 1.0704 USD per EUR
- Tool calls: `get_fx_rate(currency=EUR, start_date=2022-12-30, end_date=2022-12-30, as_of=2023-01-03, rate_type=spot)`
- Messages 5, errors 0, truncated 0
- Answer: On 30 December 2022, the EUR/USD spot mid-rate was approximately **1.0704 US dollars per euro**. Source: get_fx_rate returned the Datastream spot mid-rate of 0.93422997 EUR per USD for that date; inverting it gives 1 ÷ 0.93422997 ≈ 1.0704 USD per EUR.

## J2 one-tool on `openai-api/orchid/orchid01`: **FAIL**

- ✅ calls get_fx_rate without an error
- ✅ the stored rate 0.93422997 (EUR per USD) reaches the agent
- ❌ the answer uses it: 1.0704 USD per EUR
- Tool calls: `get_fx_rate(currency=EUR, start_date=2022-12-30, end_date=2022-12-30, as_of=2023-01-03, rate_type=spot)`
- Messages 5, errors 0, truncated 0
- Answer: The tool returns the rate as **EUR per 1 USD**, which is 0.93422997 on 30 Dec 2022. To express this in **US dollars per euro**, I take the reciprocal:  1 / 0.93422997 ≈ **1.0693 USD per EUR**  So the EUR/USD spot rate on 30 December 2022 was approximately **1.0693 US dollars per euro** (equivalently, 0.9342 EUR per USD as returned by the tool).  On 30 December 2022, the EUR/USD spot rate was approximately 1.0693 US dollars per euro. The tool (get_fx_rate, source: Datastream mid rate) returned the rate as 0.93422997 EUR per 1 USD; taking the reciprocal gives 1 / 0.93422997 ≈ 1.0693 USD per EUR.

## J3 two-call on `openai/gpt-6.1-sol`: **PASS**

- ✅ call 1 is search_company, and it returns id 012141
- ✅ call 2 is get_fundamentals with the id from call 1
- ✅ the answer still uses call 1 (id 012141) after call 2 arrived
- ✅ and uses call 2: revenue $245,122m
- Tool calls: `search_company(query=Microsoft, as_of=2024-12-31)`; `get_fundamentals(id=012141, items=['sale'], fiscal_years=[2024], as_of=2024-12-31)`
- Messages 7, errors 0, truncated 0
- Answer: Microsoft’s company ID is 012141 (MICROSOFT CORP), from search_company. Fiscal year 2024 revenue (Compustat sale) was USD 245,122 million, for the year ended June 30, 2024, from get_fundamentals using that ID.

## J3 two-call on `openai-api/orchid/orchid01`: **PASS**

- ✅ call 1 is search_company, and it returns id 012141
- ✅ call 2 is get_fundamentals with the id from call 1
- ✅ the answer still uses call 1 (id 012141) after call 2 arrived
- ✅ and uses call 2: revenue $245,122m
- Tool calls: `search_company(query=Microsoft, as_of=2024-12-31)`; `get_fundamentals(id=012141, items=['sale'], fiscal_years=[2024], as_of=2024-12-31, period=annual)`
- Messages 7, errors 0, truncated 0
- Answer: I have both pieces of information. Let me submit the answer.  Microsoft Corp (MICROSOFT CORP) — company id: 012141 (source: search_company).  Revenue (Compustat item 'sale', labeled "Net sales") for fiscal year 2024 (period ended 2024-06-30, published 2024-07-30): $245,122.0 million USD (source: get_fundamentals, unit: USD millions).

