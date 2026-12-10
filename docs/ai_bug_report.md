# AI classification bug report

**Status:** corrective action implemented; re-verification on the main model pending (see section 8).
**Found:** 11/12/2026, during the live evaluation in task T4 (`tests/ai_eval.py`, results in `docs/ai_eval_results.md`, case **E20**).
**Model:** `gemini-3.5-flash` via `google-genai` 3.9.0, temperature 0, JSON schema output, thinking budget 0.

This is a genuine result from a real API call. The output below is copied unedited from the evaluation run.

## 1. Complaint text submitted

> The AC is leaking water onto my study table.

## 2. AI's actual output

| Field | AI output |
|---|---|
| Category | **Plumbing** |
| Priority | Medium |
| Technician type | **Plumber** |
| AI status | Completed (valid JSON, all values in the allowed lists) |

## 3. Correct classification

| Field | Expected |
|---|---|
| Category | **Electrical** |
| Priority | Medium |
| Technician type | **Electrician** |

An air conditioner dripping water is a fault in the AC unit itself: a blocked condensate drain, a frozen coil, a low refrigerant charge or poor installation. Hostel maintenance would send an electrician or AC technician, not a plumber. Medium priority was correct: the AC is still working but degraded (spec 4.2: "fan/AC not working" is Medium).

## 4. Why the AI got it wrong

- **Surface keyword bias:** "leaking water" is strongly associated with plumbing, and the model weighted those words above the subject of the sentence, "the AC".
- **No rule in the prompt covered it:** the original instructions mapped Electrical to Electrician and Plumbing to Plumber, but never said which category an *appliance that involves water* belongs to. The model had to guess at a boundary the prompt didn't define.
- **No list entry fits exactly:** there's no "HVAC/AC technician" type, so the model had to choose between two imperfect matches.

The same model classified the very similar E14 ("The geyser is not heating water") correctly as Electrical, which shows the error comes from the word "leaking", not from the appliance.

## 5. Business risk

- **Wrong tradesperson dispatched:** if the warden accepted the suggestion as-is, a plumber would be phoned and sent. That means a wasted visit, a delay for the student, and possibly a second call-out.
- **Hidden electrical risk:** water dripping near an electrical unit and onto a desk, where laptops and chargers usually sit, can become a shock or short-circuit hazard. Routing it to a plumber delays the person qualified to assess that.
- **Trust:** visible misroutes make wardens second-guess every AI suggestion, which reduces the time saved.

Severity: **moderate**. The priority was right, so the complaint was neither ignored nor over-escalated; only the routing was wrong.

## 6. How the guardrails handled it

| Guardrail | Effect in this case |
|---|---|
| Response validation (allowed lists) | **Didn't trigger:** "Plumbing" and "Plumber" are valid values. Validation stops malformed or invented values, not plausible-but-wrong ones. |
| Independent safety-keyword check | **Didn't trigger:** the text contains no safety keywords. |
| Separation of AI suggestion and approved values | **Contained it.** The suggestion is stored only in `ai_suggested_*`. The complaint stayed "Not yet classified", and the admin table shows it as "— (AI: Plumbing)". |
| Admin review (human in the loop) | **The real safeguard.** Nothing happens until the admin accepts or overrides. The admin can pick Electrical / Electrician from the dropdowns, and the database rejects any value outside the allowed lists. |
| No automatic allocation | Technicians are only ever recorded by the admin, so a wrong suggestion can't dispatch anyone by itself. |

## 7. Corrective action taken

1. **Prompt rule added** (`services/ai_service.py`, `SYSTEM_INSTRUCTION`):
   > A fault in an electrical appliance or fitting itself (air conditioner, geyser/water heater, fan, light, socket) is Electrical -> Electrician even when water is involved, e.g. an AC dripping water. Leaks from pipes, taps, tanks, cisterns or drains are Plumbing -> Plumber.
2. **Regression test:** `tests/test_ai_service.py::test_prompt_routes_appliance_faults_to_electrical` fails if the rule is removed.
3. **Cheaper re-checks:** `tests/ai_eval.py` gained `--only` and `--main-only`, so a targeted re-check costs 5 requests instead of 20.
4. **Unchanged by design:** admin review stays mandatory. A prompt change lowers the error rate but can't remove it.

## 8. Verification

| Run | Model | E20 result | Neighbouring cases (E03, E04, E14, E17) |
|---|---|---|---|
| T4 evaluation, before the fix | gemini-3.5-flash | ❌ Plumbing / Medium / Plumber | all correct |
| After the fix, 11/12/2026 | gemini-3.5-flash-lite | ✅ Electrical / Medium / Electrician | ✅ all correct: real leaks stay Plumbing |
| After the fix, on the main model | gemini-3.5-flash | **Pending:** the free-tier daily quota (20 requests per model) was used up during testing (HTTP 429) | — |

To complete the verification once the quota resets, run:

```bash
python -m tests.ai_eval --only E03,E04,E14,E17,E20 --main-only
```

**Caveat:** flash-lite also classified E20 correctly *before* the fix (in a T4 probe), so the flash-lite row shows the new rule causes no regressions. It doesn't prove the fix on `gemini-3.5-flash`. Only the pending main-model run can confirm that.

## 9. Other real observations (handled by guardrails)

- **Malformed output:** during model selection in T4, `gemini-3.5-flash` called *without* the "thinking off" setting returned prose ("Here is the JSON requested:") instead of JSON. FixFlow always sends that setting, and if a reply still isn't JSON, `validate_response` marks it `Error` and the complaint falls back to manual classification.
- **Retired model:** the originally planned `gemini-2.5-flash` returned HTTP 404 for this key, so all 20 complaints in the first evaluation were stored as `Unavailable`. No submission failed, which confirms that "AI failure never blocks a complaint" works in practice.
