# Evaluation protocol: a sealed door-interaction set

**Status: design only. No data has been collected, and none is being collected
now.** This document fixes the rules *before* anyone records a clip, so that the
first numbers aumrie publishes can be trusted. Recording the first dev split is
[#2](https://github.com/darg-labs/aumrie/issues/2); scoring is
[#3](https://github.com/darg-labs/aumrie/issues/3). This protocol is
[#1](https://github.com/darg-labs/aumrie/issues/1). It is not legal advice: the
consent and licence sections must be reviewed before the first recording.

The manifest format below is executable: `aumrie/interaction/manifest.py`
validates it (`aumrie manifest-check`), and `tests/test_manifest.py` tests it.

## 1. What the set is for

One question: **when a person opens a fridge or pantry door, takes something
out or puts something back, does aumrie log the right event, for the right item,
and is the inventory right afterwards?** Three numbers answer it (section 5):

1. take/put **event F1**,
2. **item identity accuracy** on correctly detected events,
3. **inventory-state error** after replaying the detected events.

Each is reported with a 95% confidence interval, the latency per clip on a named
CPU, and the same numbers for the controls in section 6. Snapshot accuracy (a
single shelf photo) is a separate, simpler benchmark and is not covered here.

## 2. What is recorded

A **session** is one continuous recording from a fixed camera at one storage
unit (fridge, freezer, pantry or cupboard), usually one door-open to door-close,
at most 5 minutes.

Recorded, per session:

| Recorded | Notes |
|---|---|
| Video of the door region | Fixed camera, framing the door, shelves and the participant's arms and torso. 720p or lower, 15-30 fps. Video only: **no audio**. |
| A shelf photo before and after | Taken by the participant with the door open and nobody in frame. Used for the inventory ground truth and for snapshot reads. |
| A stocktake before and after | A hand-written or typed list of what is in the unit (item, quantity, shelf). This is the inventory ground truth. Small units only: up to about 40 item lines. |
| Camera metadata | Camera model, resolution, fps, rotation, mount position (`door-top`, `side`, `ceiling`, `other`). No GPS, no device serial numbers. |
| Pseudonymous IDs | A random `household` ID and random `participant` IDs. No names, addresses or contact details in any data file. |

**Not recorded, ever:** faces (section 3), audio, other people in the room,
children, paperwork, screens, letters, calendars, photos on the
fridge door, or anything outside the door region. Participants are adults (18+).

Session kinds:

- `interaction`: ordinary takes and puts, as the participant would do anyway.
- `scripted`: the participant follows a short card (for example, "take the milk,
  put back the jam, take two yoghurts") to cover rare items and multi-item
  events. Scripted sessions are flagged, and results are reported with and
  without them.
- `control`: see section 6.

## 3. Consent and privacy

### Defaults

- **On-device by default.** Recording, face checks, pose extraction and the VLM
  read all run on the participant's own machine or edge box. Nothing is uploaded
  unless the participant chooses to donate a session (section 8).
- **No faces.** The camera is mounted so the head is out of frame at normal
  standing height (a door-top mount pointing down at the shelves does this). As
  a second line of defence, every frame is passed through a local face detector
  before it is written to disk. A frame with a detected face is blurred (whole
  head region, heavy Gaussian blur) and the session is flagged
  `faces: blurred`. A session where the participant's face is visible for more
  than 1 s is deleted, not blurred. A human reviews every donated session before
  it is accepted.
- **Pose data.** `pose.json` stores COCO-17 keypoints as numbers. The five head
  keypoints (nose, eyes, ears) are kept, because the pose models expect 17
  points, but no face crop is ever stored. Keypoints are covered by the same
  consent as the video.
- **Background.** Anything personal visible inside the door region (letters,
  photos, medication labels with names, children's drawings) is masked before
  storage, or the session is discarded.
- **Retention.** Raw video that fails the checks is deleted on the device. Accepted
  sessions are kept until the participant withdraws or the project ends.

### Consent form (template)

Every participant signs this before recording. One copy stays with the
participant; the maintainers keep the other, stored apart from the data and
linked only by the consent ID.

> **aumrie door-interaction recordings: consent**
>
> Consent ID: `________` (random, written on both copies)
>
> 1. I am 18 or over. I have read the evaluation protocol (docs/eval-protocol.md).
> 2. I agree to be filmed from the shoulders down while using my own fridge,
>    freezer, pantry or cupboard. No audio is recorded.
> 3. I understand that frames showing my face are blurred, or the session is
>    deleted, and that I will review my sessions before any are shared.
> 4. My sessions may be used for (tick one or both):
>    - [ ] the **dev** split: used openly to build and tune aumrie, and published
>      under the licence I choose in 5;
>    - [ ] the **sealed** split: kept private by the maintainers, never
>      published, read only by the evaluation script to score frozen versions of
>      aumrie.
> 5. Licence for dev sessions (tick one): [ ] CC BY 4.0, published;
>    [ ] not published: Darg Labs contributors may use them, but may not
>    redistribute them.
> 6. I can withdraw at any time, without giving a reason, by quoting my consent
>    ID (section 3, "Withdrawal"). Results already published are not retracted,
>    but my sessions are removed from every future version of the set.
> 7. No other person appears in my sessions, and nobody else's belongings that
>    could identify them are in view.
>
> Signature, date. Maintainer signature, date.

### Withdrawal

A participant withdraws by emailing or messaging a maintainer with the consent
ID. Within 30 days the maintainers delete the sessions linked to that ID from
every copy they control, remove them from the manifests, bump the manifest
version and note the change (count only, never the ID) in the changelog. Scores
already published against the earlier manifest stay, labelled with that
manifest's version and hash.

### Licences

| What | Licence | Who may redistribute |
|---|---|---|
| Dev sessions (video, keyframes, pose) | CC BY 4.0, or not published, as the participant chose | Anyone for CC BY 4.0; nobody otherwise |
| Sealed sessions | Not licensed for redistribution | Nobody. Held by the maintainers only |
| Labels, stocktakes and manifests (both splits) | CC BY 4.0 | Anyone; the sealed manifest is committed, the sealed labels are not |
| aumrie code and this document | Apache-2.0 | Anyone |

## 4. Labelling schema and splits

### Labels

Labels match the `InteractionJudgement` row every path writes
(`aumrie/interaction/judgement.py`), so scoring is a join. Per session, each
event is:

| Field | Type | Meaning |
|---|---|---|
| `action` | `take` \| `put` | Ground truth has no `none` events; a session with no take or put has an empty event list. A labeller who cannot tell marks the session for adjudication rather than writing `unclear`. |
| `item` | string | Short generic name, same style as the snapshot prompt (`milk`, `cheddar cheese`). |
| `aliases` | list of strings | Other names that count as correct (`semi-skimmed milk`, `milk bottle`). Fixed at labelling time, before any model is run. |
| `quantity` | number > 0 | Default 1. |
| `shelf` | string or null | `top shelf`, `door`, `drawer`, ... |
| `start_s`, `end_s` | seconds | From the first frame the hand crosses the door plane to the frame it leaves. |
| `evidence_frame` | int or null | A frame index where the item is clearly visible. |
| `bbox` | 0-1000 box or null | The item on the evidence frame, same grid as `aumrie.inventory.BBox`. |

Each session also carries `inventory_before` and `inventory_after` (lists of
`item`, `quantity`, `shelf`) from the stocktakes.

**Two labellers per session**, working independently from the video. Their
labels are merged by a third person; disagreements are resolved by re-watching,
never by looking at model output. Inter-labeller agreement (Cohen's kappa on
action, exact agreement on item) is reported with every release of the set.

### Splits

- **Dev split.** Used for everything that involves choice: prompts, thresholds,
  the door zone ([#16](https://github.com/darg-labs/aumrie/issues/16)), model
  selection, error analysis. Its labels are committed.
- **Sealed split.** Used only to score a frozen configuration. Rules:
  1. **Split by household.** No household, participant or storage unit appears in
     both splits. Assignment is by a seeded random draw over households, recorded
     in the changelog, done before any session in either split is labelled.
  2. **Only the manifest is committed:** session IDs, SHA-256, sizes and camera
     metadata, no labels. The clips and labels stay with the maintainers.
  3. **Only the evaluation script reads it**, on a maintainer's machine, for a
     configuration declared in advance: aumrie commit, model file SHA-256,
     prompts, thresholds and hardware. The declaration is committed before the
     run.
  4. **No tuning on it.** Nothing learnt from a sealed run (per-session errors,
     failure examples) is shown to the developer of the configuration. The
     receipt contains aggregate numbers only.
  5. **A budget.** At most one scored run per configuration and at most four
     sealed runs per calendar quarter, all logged in `receipts/`, including
     runs whose numbers are bad.
  6. **Versioned.** The manifest carries a version and its own SHA-256 is quoted
     in every receipt. Any change (withdrawal, relabel) bumps the version.
- **Size target.** At least 300 labelled take/put events in the sealed split,
  from at least 8 households and at least 2 storage kinds (fridge and
  pantry/cupboard). With around 300 events a 95% interval on F1 is roughly
  plus or minus 5 points, the smallest difference worth claiming. The dev split
  should be about the same size.

### Manifest format

One JSON file per split (`aumrie-evalset/1`). Clips never go in git; the
manifest says where they are and how to check them.

```json
{
  "format": "aumrie-evalset/1",
  "split": "sealed",
  "version": "0.1.0",
  "sessions": [
    {
      "session_id": "hh07-fridge-0003",
      "kind": "interaction",
      "sha256": "<64 hex chars of the session video>",
      "bytes": 18234112,
      "location": "custodian://aumrie-sealed/hh07/0003.mp4",
      "duration_s": 41.2,
      "storage_unit": "fridge",
      "camera": {"model": "generic USB 720p", "fps": 24, "width": 1280,
                 "height": 720, "rotation": 0, "mount": "door-top"},
      "household": "hh07",
      "participants": ["p12"],
      "consent_ids": ["c-5f2a"],
      "licence": "sealed-no-redistribution",
      "faces": "none-in-frame",
      "labelled_by": ["l03", "l05"]
    }
  ]
}
```

In the **dev** manifest each session also carries `events`,
`inventory_before` and `inventory_after`. In the **sealed** manifest those
fields must be absent; the labels live in a separate file the custodian holds.
The validator checks: unique IDs and hashes, hash format, events inside the
session, controls with no events, the licence allowed for the split, two
labellers in the sealed split, no labels in a sealed manifest, and, given both
manifests, no household, participant or video shared between the splits.

## 5. Metrics

All metrics are computed per session and aggregated over sessions. Confidence
intervals are 95% **cluster bootstrap** intervals, resampling households (then
sessions), because sessions from one kitchen are not independent. 10,000
resamples, seed recorded.

### 5.1 Take/put event F1

The system's output for a session is its list of judgements with `action` in
`take`/`put`, each with the time span of its clip. A predicted event **matches**
a labelled event if the actions are equal and the spans overlap with temporal
IoU of at least 0.3, or the predicted span's midpoint lies within the labelled
span widened by 1 s each side. Matching is one-to-one (Hungarian, maximising
IoU). Then:

- precision = matched / predicted, recall = matched / labelled,
  F1 = 2PR / (P + R), micro-averaged over all sessions;
- reported overall and for `take` and `put` separately, plus the confusion of
  take vs put on time-matched pairs.

Predictions of `none` or `unclear` are not events: they cost recall, not
precision. The fraction of clips judged `unclear` is reported alongside.

### 5.2 Item identity accuracy

On the matched events from 5.1: the fraction whose predicted `item` equals the
labelled `item` or any alias, after `aumrie.inventory.events.match_key`
normalisation. Reported two ways:

- **end-to-end**, on whatever the slicer produced;
- **oracle-clip**, with clips cut at the labelled spans, which separates
  identification errors from slicing errors.

Quantity accuracy (exact match) and shelf accuracy are reported as secondary
numbers. Box quality (IoU of `bbox` on the evidence frame, where both exist) is
reported only once at least 100 events carry a labelled box.

### 5.3 Inventory-state error

For each session, replay the predicted events onto the labelled
`inventory_before` with `aumrie.inventory.events.apply_events` and compare the
result with the labelled `inventory_after`:

- **count error** = sum over items of |predicted quantity - true quantity|,
  divided by the true total quantity (items matched by `match_key` and aliases;
  shelves ignored);
- **exact-state rate** = the fraction of sessions where every item's quantity is
  right;
- the number of event-log warnings (takes of unknown items, quantities driven
  below zero) per session.

The baseline "do nothing" (predict no events) has count error equal to the true
churn of the session, and is always reported next to the system's number.

### 5.4 Latency and hardware

Per clip: wall time of the pose path, the VLM read and the end-to-end pipeline,
median and 90th percentile, on a named CPU with a fixed thread count, plus
model file SHA-256 and runtime build. Times on a shared machine are labelled as
such.

## 6. Controls

Each control is run on the same frozen configuration as the main result and
reported in the same table. A main result that does not beat its controls by
more than the confidence interval is reported as "no evidence of skill".

| Control | What it is | What it guards against |
|---|---|---|
| **Empty fridge** | Sessions of an empty, or nearly empty, unit with the door opened and hands reaching in, but nothing taken or put. Kind `control`, no events. | False takes from any reach; reported as false events per session-minute. |
| **Door only** | The door opens and closes, nobody reaches in. | The slicer firing on door motion or lighting change. |
| **Shuffled labels** | Item labels permuted across the matched events within the split, 1,000 permutations. | Gives the chance level of item accuracy for this item distribution. |
| **Shifted predictions** | Each session's predicted events shifted in time by a random offset (circularly), 1,000 draws. | Gives the chance level of event F1 for this event rate. |
| **Constant predictors** | "Every clip is a take of the most frequent dev item"; "every clip is a take". | A trivial bar the system must clear. |
| **Masked item** | The VLM gets keyframes with the hand region blacked out. | Item names coming from the shelf context or the prompt rather than the item in hand. |
| **Repeat runs** | The whole sealed run twice. | Run-to-run nondeterminism (llama.cpp CPU output is not bit-stable). Both runs are reported. |

Control sessions are at least 10% of each split.

## 7. Receipts

Every number from the sealed set gets a `receipts/<date>-evalset-<config>/`
directory with the pre-run declaration, the manifest version and SHA-256, the
aggregate scores with intervals, the controls, the hardware, and the exact
command. Per-session outputs from the sealed split are **not** committed. A
CLAIMS.md row links the receipt.

## 8. Donating sessions

The donation channel is **not open yet**; please do not send clips. When #2
opens it, the process is:

1. Read this protocol and sign the consent form with a maintainer (section 3).
2. Record on your own machine with the recorder that #2 will add, which runs
   the face checks, background masking and pose extraction locally.
3. Watch every session yourself. Delete any that show a face, another person, or
   anything you would not want public.
4. Fill in the stocktakes and run `aumrie manifest-check` on your local
   manifest. Do not label your own sessions; two other people will.
5. Send the sessions through the private upload link a maintainer gives you.
   **Never** attach clips to a GitHub issue, pull request or discussion, and
   never commit video to git.
6. The maintainers re-check the sessions, assign your household to dev or sealed
   by the seeded draw (only to sealed if you ticked it), and send you your consent
   ID record. You can withdraw at any time (section 3).

## 9. Open questions

- The legal basis and controller details under UK GDPR need review before the
  first recording.
- Which local face detector to use for the on-device check, and its miss rate
  on partial, downward-looking views, must be measured on dev data first.
- Whether a door-top mount gives the pose path enough of the arm to work is
  unknown; [#16](https://github.com/darg-labs/aumrie/issues/16) and the first
  dev split will tell.
