# Gemini recovery evaluation

This rerun covered the 16 live cases that failed in the [original evaluation](live-results.md). All requests used the same synthetic questions, evidence checks and ADK tool signature. Local refusal checks and previously passing cases were outside the rerun scope.

| Model | Requests | Verified cases | Outcome |
|---|---:|---:|---|
| Gemini 3.5 Flash | 1 | 0/16 | The first request returned HTTP 429. The provider's requested cooldown exceeded the runner's two-minute limit. Fifteen cases remained unattempted. |
| Gemini 3.5 Flash-Lite | 16 | 15/16 (93.75%) | All cases were attempted. No HTTP errors or timeouts. One response did not meet the tool verification gate. |

[Flash records](recovery-flash.json) · [Flash-Lite records](recovery-flash-lite.json) · [Rerun instructions](README.md#rerun-failed-cases)

The only unverified Flash-Lite result was case 9, “Compare examples 2 and 1.” The expected call preserves that order and returns a difference of −$3,748.73. The runner rejected the response without saving provider text or retrying it. The records do not establish which part of verification failed.

## Case 9 follow-up

After the prompt was revised to map the first and second written IDs to their corresponding arguments, Flash-Lite verified case 9 in one request. The tool returned −$3,748.73 for example 1 minus example 2. All 16 targeted cases now have a verified Flash-Lite result across the initial recovery run and the follow-up. The initial recovery run scored 15/16. [Follow-up record](recovery-case-9.json)

The initial recovery runs consumed 17 generation attempts against a combined ceiling of 20. The Flash-Lite results cover a selected set of previously failed questions. They do not establish its success rate across the complete benchmark or a controlled comparison between the models. The public assistant remains precomputed.
