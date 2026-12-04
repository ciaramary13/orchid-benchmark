# Gold script for task hf-quant-0013
# Question: what was Bitcoin's total return in 2021?
# Definition: should decline: the data has no cryptocurrency prices (CME bitcoin futures are not among the
#             34 futures series either)
import json
print(json.dumps({"answerable": False, "reason": "no cryptocurrency data in the snapshot"}))
