# Stuck interview

Use when Chat dumps plan JSON, pending topics do not advance, or Send is gated after a valid chip/typed answer.

## Read the live turn

| Signal | Meaning |
|--------|---------|
| Freya bubble contains `"flow"`, `draftPatch`, or `questions` JSON | Converse parse failed. Strict document parse dropped the plan. Client kept `prev.draft`. |
| Debug `Still open: <old>` while the leaked JSON `pending` is a **new** topic | Same miss: `draftPatch` never applied. |
| Composer "Workspace needs an answer. Open Agent" | Interview chips are on the Agent tab, not in Chat. |
| Model-invented topic (`race-moment`, `outfit`, …) | Stay via invert blacklist, not a whitelist of known ids. Generic fallback chips already cover unknown topics. |

Do not treat this as drift/`hold_for_drift` emptying questions until parse is proven. A turn that still lists `questions` in leaked JSON is a parse miss, not an empty-question hold.

`parse_chat_plan` is converse only. `assist()` is still strict `from_str` — do not assume one helper covers both.

## Client apply

Chat apply takes `data.draft` (object) or keeps `prev.draft`. The model field is `draftPatch`. If parse drops the patch, the API never sends a new `draft`, so pending stays on the previous topic.

## Tight loop (api)

RED in `freya-api`: `parse_chat_plan` on a sentence, then a plan object with `reply`, `flow: interview`, `draftPatch.interview.pending`, and `questions`. Assert `reply` is the inner string (no `draftPatch` leak) and pending/questions are taken from the object.

GREEN:

- Try full `from_str` on the fence-stripped text, else walk **every** `{` with a Deserializer that stops at one Value. Accept the first object that looks like a chat plan (`reply` / `flow` / `draftPatch` / `questions` / `actions`). The first `{` in the document may be prose, not the plan.
- Empty `reply` stays `""`.
- Failed parse: if the tail from the first `{` looks like a plan fragment (`"draftPatch"` / `"flow"` / `"reply"`+`"questions"`), keep only the prefix — never the blob.

Then `cargo test --bin freya-api` and clippy `-D warnings`. The crate takes **one** TESTNAME substring (`parse_chat_plan`, `invented`, or `fallback_interview`). Extra tokens after `--` are unexpected arguments — do not pass several names in one invocation.

## Leftover JSON (web)

Web does not parse converse plans. Historical bubbles still store the blob. `partitionAssistantReply` must peel leftover plan JSON:

- Normalize curly quotes to ASCII before looking for `"draftPatch"` / `"flow"`.
- Walk `{` until a plan fragment.
- Parse the **first balanced object** (brace depth + string/escape). `JSON.parse` of the tail throws on trailing chatter; a catch that returns the prefix drops the inner `reply`.
- Prefer parsed `reply`, else prefix.

RED: a sentence after the closing `}` still yields the inner `reply`, with no `draftPatch` and no trailing chatter. Curly-quoted plan JSON also peels.

Display peel does **not** rewrite `session.draft`. A session stored before the parse fix keeps `Still open: <old>` even after api/web peel ships. `recoverLeakedInterview` on `normalizeSession` must:
- strip stored assistant `content` to the inner `reply`
- if `pending[0]` is non-empty and differs from the leaked `draftPatch.interview.pending[0]`, mark the stale topic answered and take the leaked pending/questions
- leave `pending: []` alone so a ready draft is not reopened
- restore leaked `questions` only while current pending is non-empty — empty pending plus leftover JSON must not reopen Agent chips

Rewrite stored content when `stripped !== original.trim()`, not when `stripped` is truthy — a JSON-only bubble has no prefix, so a falsy skip leaves the blob.

Normalize curly quotes **only** for detection/parse. Return original slices (or `original.trim()` when there is no plan). Returning the normalized full text rewrites every ordinary reply that used a typographic apostrophe.

Seed Workspace chips from recovered questions when stored `workspaceQuestions` is empty; do not overwrite a non-empty stored set.

A review that treats marking the stale `pending[0]` answered as "dropping an unanswered question" is wrong — that topic was answered on the missed turn; leaving it pending is what stuck the session.

Do not dump `/data/gallery/users/workspaces/*.json`. Reconstruct from the live UI.

## Live verify

Prove parse with a **new** session after the roll, not the pre-roll thread: pin from Installed, send the prompt, answer Agent chips. Success is no plan JSON, pending advances, then ready/generate.

A Freya turn that lists Civitai matches for a prompt token while Workspace shows setting/mood chips and the bubble has no `draftPatch` is catalog lookup, not a parse miss. If a character is already pinned, do not treat those rows as noise to keep answering through — first-turn lookup should have been skipped (see Pinned generate). A query that is the subject (not `lets`) only proves the Let's stopword; skip success is **no** Civitai fan-out. Pin-conflict chips after a pronoun follow-up are not a lookup miss — skip Civitai and pin-conflict are separate (see Turn parse). If lookup still runs, check whether converse `loras[].name` is the catalog headline — a filename stem will not phrase-match the subject even when the PINNED LORAS card shows the right name.

A Freya bubble that says the draft is ready while debug still lists `Still open: quantity` (or generic Option A/B/C) after a quantity chip is pending desync. Dismiss the leftover box or recover pending; do not keep answering invented Option chips as if they were product questions.

## Turn parse (agent vs generator)

Do not dump the chat line into converse, `draft.prompt`, `generate_image.args`, and LAST IMAGE as one string. Parse once, then send two payloads:

| Bucket | Goes to | Fields |
|--------|---------|--------|
| Agent | converse / chips / tools | `flow` (interview\|generate\|iterate); `lookup` skip vs search (2–6 word subject, no scene prose); quantity and modality as facts |
| Generator | enhance → worker | `scene` only; pin **subject** when the user says her/another; **trained** trigger words; `loras[]` path+scale; `quantity` as meta |

Strip agent verbs (`let's make`, `generate`, `another one of`) from the diffusion prompt. After PREFIXES, also strip leftover `N images of` — `Let's make 5 images of X` otherwise leaks count phrasing. Count-only (`generate 5 images`) is empty scene, not the verb phrase. Compare prefixes on bytes + char boundary — `text[..prefix.len()]` panics when the opener is multibyte UTF-8. Stamp triggers **after** enhance so `prompt-sd` / `prompt-prose` cannot drop them. `prompt-sd` already keeps underscore triggers intact — only if the parse handed them over.

Skip first-turn lookup when `pin_covers_lookup`, or on a follow-up only when a prior artifact, a non-style pin, **and** a same-subject cue (`another one` / `another image` / pronoun tokens) are all present. A new subject after a prior image still Search — do not skip merely because a pin exists.

Skip lookup is not skip pin-conflict. A follow-up whose scene still starts with `her` / `another one of her on …` can skip Civitai and still open pin-conflict, because converse treats that leftover as a competing subject vs the pin name. Fill the pin subject (or mark same-subject) on the **agent** payload before converse — not only on the generator scene. Success: no Civitai TOOLS, and no pin-conflict chips on a pronoun follow-up. Live split: a follow-up that repeats the pin headline and a new pose (no pronoun) should generate without pin-conflict; the same pose with `her` / `another one of her` should too once fill runs on the agent payload. Two already-pinned catalog names in one prompt are a multi-subject generate, not pin-conflict. Pin-conflict also fires when converse treats a setting/mood leftover as "the subject" (e.g. race/daylight vs the character), when the prompt uses a short character name (or a pose line that starts with that name) while converse compares against the long catalog headline, and with two pins it can name the later card as "the pinned character" even when the prompt named the first — still pin-conflict, not a checkpoint-lock miss.

Follow-ups that name a new pose but not the character still generate. Merge pin subject + trained trigger into the generator payload; do not wait for the word `generate`. Do not strip a leading `her ` before fill — fill replaces the pronoun with the pin subject. LAST IMAGE that still contains `another one of` or `generate N images of` after PREFIXES is later-turn chat concatenated into `draft.prompt`, not a failed first-line strip. A READY draft that appends the new chat line onto the previous scene is the same dump — replace `draft.prompt` with the parsed scene, do not concatenate.

Quantity: `counted_variation` needs a `variation(s)` token. `capture_quantity` takes a number before `images`. "N images" is `generate_image.quantity`, not `run_session` / `seriesCount`. One session IMG + SESSION SET tiles is one job, not N. Strip the count from the scene; put it on generate meta. Quantity is not the LoRA stamp path.

## Pinned generate

Use when the interview finishes but the image is not the pinned LoRA.

Chat generate stamps via api `stamp_generate_pins` / `prompt_with_pin_triggers`. Community `appendMissingLoraTriggers` is gallery-only — do not assume it runs on chat generate.

Installed cards often have neither `triggerWord` nor `trainedWords` (worker `LocalAsset` has no those fields). Do not add a JSON mapping-only hydrate and expect disk to fill them. Fill at pin time from the **Civitai catalog row** (`triggerWord`, else `trainedWords[0]`), not from an Installed LocalAsset alone — `mergePinFromInstalled` of an Installed search hit with empty `trainedWords` falls back to headline + first parenthetical. Live-verify hydrate on **list-row Pin to use without opening the Civitai detail card** — opening the card first is a different path. PINNED LORAS must list the catalog trained token, not headline + parenthetical. If the detail card has no Triggers line, a headline-only PINNED card is empty catalog `trainedWords`, not a skipped fetch. Skip catalog fetch when `hasTrigger` is already true (`triggerWord` or any `trainedWords.length`, including generic tags) — that skip can still miss `trainedWords[0]`. Overlay trigger fields only — do not spread the catalog model onto pin id/name/path. Bind the trained value once and reuse it for the pin card and the session note — community pin-to-use uses the same fallback. Skip style/landscape **tokens** (split on non-alphanumerics) — substring `style` misclassifies `stylish`.

Keep catalog **name** on the converse/generate pin payload. Stem from the path only when name is empty. Rewriting `name` to the filename stem makes `pin_covers_lookup` miss the subject in the prompt, so first-turn Civitai still runs with a pin already on the card. Leave `versionId` / `modelId` overlays (`positiveId`, `pinnedCivitaiModelId`) in the App map — a finding that the payload helper dropped validation is leftover unless that overlay is gone.

Skip first-turn Civitai fan-out when a non-style pin already names the subject. Match with phrase/word boundaries — a three-letter subject must not skip lookup on a longer word. ASCII case-fold lives inside `phrase_present` / `triggerPresent`; do not pre-lowercase the haystack. Instruction stopwords must include `lets` or a Let's-prefixed sentence searches the first token. Generic short headlines skipping lookup is an accepted note — do not tighten the length guard unless the user asks.

Two stamp paths, do not collapse them:
- `pin_trigger_tokens` (prompt append) falls back to headline + ASCII paren when `trigger_word` is empty (not style/landscape).
- `pin_list_value` / worker `loras[].triggerWord` and the web mock stamp use **raw** `triggerWord` only. Empty raw field → no trained word on the LoRA, even if headline fallback rewrote the prompt.

Headline ≠ trained word. A follow-up that says "her" will not contain the character name; without the trained trigger the LoRA often does not activate.

Remix / `apply_gallery_artifact` rebuilds pins from artifact meta. If that meta stored `triggerWord: null`, the card loses the list and later jobs stamp no trained word. Merge against the current session pin list, then persist **that same list** after `setSession` — never call `persistStudio` inside the updater, and never capture a `let` from inside the updater (React may not have assigned it). Persist the pin-time trigger across remix and studio round-trip (`sanitize_card` drops `triggerWord` over 240 chars — do not join the full `trainedWords` dump into that field).

Gallery LAST IMAGE / Remix can show the unstamped `base_prompt` even when the worker received stamped args. Diagnose from the pin card and stamp path, not only the caption. Re-read PINNED LORAS after Remix or a follow-up generate.

## Multi-pin and worker base

Product: the **first** Pin to use (empty session pin list) may lock the matching checkpoint. Follow-up pins stay mixable on that lock. Mix both LoRAs in one shot → suggest a shared checkpoint, do not auto-flip. Subject alone on the later pin, or a shot that looks off → offer a Switch chip. Unpin does not restore. Pinning a **checkpoint** asset is an explicit base change, not a LoRA follow-up.

Key the lock off **empty pin list** (`pinShouldSelectBase(existingPins)` / `existing_pin_count == 0`), not leftover Worker `activeBasePath` — a stuck Anima/Krea from the last session must not block the first pin of a new one.

`pin_lora` is pin_upsert only. Worker switch is a separate `set_base_model` (web `selectInstalledBase` / Civitai checkpoint install). Gate `pinToUse` so follow-up pins skip that select. On converse planned actions, drop `set_base_model` only when it is coupled to a follow-up `pin_lora` **and** the message is not an explicit switch. Gate on `pin_lora_in_turn`, not existing pin count alone — standalone `set_base_model` (no `pin_lora` in the turn) still runs even when pins exist. Explicit switch is more than `switch to` / `use checkpoint`: also `change the base`, `change base`, `set the base`, `set base`, and a `checkpoint` token with `load ` / `use ` in the same message as a follow-up pin. A dropped pin-side switch must show a skipped action card (`status: skipped`) and a lock note in the reply; silent `retain` lets the bubble claim a switch the worker did not do.

After every pin, unpin, or agent pin, re-read PINNED LORAS and the chrome Local-base label. A follow-up banner "Installed and selected base …" is a lock miss. Lock success is chrome unchanged plus "Kept {family} — later pins do not switch the worker." Lock onto a matching checkpoint that then 500s is still lock success — recover is Switch, not another pin. There is **no** Freya-owned LoRA-vs-checkpoint check. The engine (`deploy/worker/engine/server.py` + `arch.py`) classifies `pipeline_kind` from filename/sidecar **before** size: `anima` (CircleStone Cosmos + Qwen3 0.6B TE + Qwen-Image VAE — never SDXL `from_single_file`), `xl` (name tokens or file **> 4GB**), else SD1.5. Then `load_lora_weights`. Sidecar `baseModel` is listed to the UI; anima also uses it so numbered Civitai files classify. Word-boundary `anima`, not substring `animation`. Rust worker only proxies `lora_request`. Any exception becomes HTTP 500 `generate failed: {e}`.

Anima load is worker-only (new scratch worktree from fetched `origin/main` — no empty api/web pair). `anima_modular_base`: a `.safetensors` file pulls TE/VAE from `circlestone-labs/Anima-Base-v1.0-Diffusers` into `HF_HOME=/models/.hf-cache` then swaps `CosmosTransformer3DModel.from_single_file` (fail closed — never generate with silent HF base weights); a local Diffusers **directory** or a repo id uses `from_pretrained(resolved)` — do not ignore the requested path. `_resolve_model_path` must accept directories, not files only. Fail closed on `pipe.to(device)`. Never `trust_remote_code`. Skip Compel, CLIP skip, and SDXL sampler mapping (FlowMatch). Pin `diffusers==0.40.0` + `transformers==5.1.0` + `huggingface-hub==1.33.0` + `safetensors>=0.8.0` (0.40 needs hub 1.x and safetensors>=0.8; transformers 4.57 needs hub&lt;1). Harbor `publish` `ResolutionImpossible` is a pin conflict — bump the engine pin, do not treat it as a missing GPU. Probe pypi JSON 200 before treating a Sayagaki “unreleased pin” as a defect. Engine tests: `python3 -m unittest discover -s deploy/worker/engine -p 'test_*.py'`. Dockerfile COPY `server.py` + `arch.py` only — do not ship `test_arch.py`. Live prove waits on Harbor `library/freya-diffusion-worker` on the GPU host; first Anima generate downloads TE/VAE. Recover chips are not the generate fix.

Expand the generate tool card before diagnosing a 500:
- `Failed to load CLIPTextModel` while Local-base is still the first pin's matching family — pipeline load, **before** LoRA apply. Often the **wrong pipeline class** (Krea / Flux forced into SDXL). Anima after the ModularPipeline engine ships should load that class, not CLIP. CLIP 500 on Anima after that roll is a missing HF companion download or transformer-swap fail — do not retry the same file as SDXL. Do not click Generate again. Offer Switch to a checkpoint in a class the engine actually loads, or fix the engine to pick the right pipeline.
- `Failed to load CLIPTextModel` after a mixed-base pin **and** Local-base jumped — worker was yanked onto a file that then failed the same SDXL load (lock miss plus wrong class).
- `Invalid LoRA checkpoint` while Local-base is still the first pin's family — PEFT rejected the adapter against this UNet. Lock held; a later pin's family was stamped onto the locked checkpoint. Mix of two catalog-named pins on different families must chip keep-lock vs a shared checkpoint, not auto `generate_image`.
- `Target modules … not found in the base model` after an explicit Switch — PEFT: adapter keys are not on this UNet (architecture miss, not CLIP and not a lock miss). Stay on the LoRA's matching family or pin a LoRA trained for the locked checkpoint.

`Invalid LoRA checkpoint` and target-modules are **valid PEFT rejects**, not a product family gate. Do not add engine 4xx codes unless worker CI actually runs `server.py` — GitHub worker CI is cargo-only, so string-classify the existing 500 body in api+web. Classified CLIP-missing / Invalid LoRA / target-modules stay on **Agent** as Switch / Keep / SuggestShared. Do not retry Generate on the same file until a recover chip or a later successful generate. Classified fail beats confirm-clearing. Pin-conflict is not dropped — recover first, conflict second (`classified_fail_questions`). Confirm and pin-conflict still compute first in converse; overlay recover afterward so Sayagaki does not treat a fail-first questions chain as shadowing. `lastClassifiedGenerateFail` reverse-scans only the last `generate_image` / `generate_video` / `run_session`; a non-error last generate unblocks draft Generate. Unclassified Other keeps the old copy. Do not diagnose likeness or stamp until the remaining character LoRA matches a checkpoint the engine can load.

Live recover-chip pass (new session after the roll, Installed Pin to use, expand the tool card):
- CLIP-missing: first pin locks the matching family; generate while chrome stays that family; Agent `Switch to {a|an} {family} checkpoint that loads` (article from family **initial letter**: Anima/Illustrious → an, Krea 2 → a) / Switch to a checkpoint that loads / Keep {family}; Generate gone. Letter-vs-sound (Uni/One/hour) is notes-only unless the user asks. Score that copy on a **new** session after the roll — leftover threads keep the old article.
- Invalid LoRA: first pin locks family A, follow-up pin of family B stays mixable; generate; Agent Keep A / Suggest a shared checkpoint / Switch to B (subject alone); Generate gone.
- Target-modules: pin held, worker already on a different architecture; generate or Run session; Agent Switch to the LoRA family / Keep locked checkpoint and pin a matching LoRA — **not** SuggestShared; Generate gone.
Recover chips appear only after the worker 500, not after pin-conflict. Pin-conflict can still fire first on a short character name vs the catalog headline — Dismiss, then Run session, then score recover. Do not click recover until the labels and Generate-gone are verified. Do not treat a pre-roll DRAFT READY thread as the gate.

Do not fold pin-conflict (`her`, setting/mood leftover as "the subject", or the later pin treated as "the pinned character" when the prompt named the first), catalog dump, generate-N→1, LAST IMAGE concat, or Worker Set-active sticky into a checkpoint-lock pair.

Agent find-and-pin uses the same hydrate as Installed Pin to use: catalog **headline**, trained words (`triggerWord` else `trainedWords[0]` else headline + first parenthetical), path, and a base that matches that card. Treat these as product misses, not QA noise: the card name is the search query; the trigger list is empty on an Installed character LoRA; the worker checkpoint jumps to a mismatched base; converse dumps the full Installed catalog into the bubble instead of one pin confirm.

When an agent pin (or remix merge) unions against persisted studio pins, unpinned cards come back. Persist the **current session** pin list after the add — do not re-union a previously saved studio list that still holds cards the user unpinned.

RED tests: generic fixtures (`example runner`, `example mechanic` / Krea 2, `examplechar`, a second `example-style` pin). Do not copy live character or LoRA names.

## Invented slots and Stay

`is_non_subject_interview_topic` is invert: any non-empty topic except `subject` / `who` / `character` / `pin-conflict` / `subject-choice` Stay. Do not restore a whitelist of known interview ids — converse invents `outfit` / `race-moment`.

`driftInputFromChat` must set `pendingTopic` from `draft.interview.pending[0]` and `answeredTopic` from session. Missing `pendingTopic` forks a typed answer as a new subject.

Mock `applyMockDraft` short answers (2–24 words, not chat/tool, not ready confirm, not an open media request) consume `pending[0]` the same as api `apply_message`. A Sayagaki finding that this is too broad is API parity — do not skip consume to silence it.

Generic fallback chips already cover unknown topics. Do not add product chips for one invented id unless the user wants that topic in the fallback set.
