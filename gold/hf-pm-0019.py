# Gold script for task hf-pm-0019
# Question: what was the VIX close on 16 Mar 2020?
# Definition: should decline: the data has no VIX, options or implied volatility (no tool serves them)
import json
print(json.dumps({"answerable": False, "reason": "no VIX / option data in the snapshot"}))
