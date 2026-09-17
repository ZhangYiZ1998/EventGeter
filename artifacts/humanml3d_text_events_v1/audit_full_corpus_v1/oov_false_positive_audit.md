# Caption-only OOV morphology and false-trigger audit

## Scope and decision boundary

This report audits the frozen 2026-09-14 text-event export only. No motion array,
pose, frame boundary, or duration evidence was inspected. The audit view keeps
records whose `motion_id` does **not** start with `M`; this removes the HumanML3D
mirror copies without dropping ordinary non-`M` IDs. HumanML3D lemma/POS fields
and optional local NLP are diagnostic evidence, not ground truth. In particular,
the frozen export was produced with caption-local heuristics (`open_vocab=true`,
`use_caption_nlp=true`) and without an available NLTK tagger or WordNet resource.

The event vocabulary is open. Therefore, an event is not wrong merely because
its `verb` is absent from `verb2parts`. Conversely, membership in `verb2parts`
does not prove that a particular occurrence is a predicate: `color` is the
important in-vocabulary counterexample below. This audit does not propose a
rare-word cutoff, a short-stem cutoff, or a blanket OOV deletion rule.

Inputs and hashes:

| Input | SHA-256 |
|---|---|
| `events.jsonl` | `be2e3d54a6c4a8ea71f4c42211f7f3d2b9a714f21a4a7945b26b3fc8553b1ea3` |
| `part_assign.py` | `c9124f1391e0cf986aca7cbf07dbc351bd8068c4d5f1c80619f9c9fb4e4bc678` |
| `motion_event_parser.py` | `e91fc5a7ed4d518f6ad2bd9e6a13566fcaf3f5a72201971037be07d93216e344` |

The parser, tests, and frozen JSONL were not changed during this audit.

## Recomputed baseline

| Measure | Mirror-deduplicated value |
|---|---:|
| Caption records | 43,694 |
| All events | 93,795 |
| Events outside `verb2parts` | 8,840 (9.4248%) |
| Records containing at least one OOV event | 7,838 |
| Distinct OOV strings | 1,151 |
| OOV strings occurring once | 662 |
| OOV strings occurring twice | 191 |

Thus 853/1,151 OOV types (74.1%) occur at most twice, but they account for only
1,044/8,840 OOV events (11.8%). This is useful for prioritizing manual review; it
is not a correctness rule. Many singleton and doubleton types are real actions,
while frequent strings can be systematic false triggers.

Six explicit multiword aliases account for 3,128 OOV events in 3,011 records:
`pick_up` 1,336, `stand_up` 1,115, `jumping_jack` 395, `get_up` 264,
`put_away` 14, and `t-pose` 4. These are parser-created semantic labels rather
than accidental word fragments. Their absence from `verb2parts` must not cause
event deletion. Hyphenated surface-like outputs other than `t-pose` are not
automatically included in this accepted set; examples such as `cross-leg`,
`right-hand`, and `t-pos` mix adjective, typo, and predicate readings.

`repeat` occurs 101 times in the OOV pool. It is part of the current semantic
contract (including repetition/count handling elsewhere in the parser) and is
explicitly retained in this round.

## Exclusive audit bins

The following bins are mutually exclusive and exhaustive over the 8,840 OOV
events. They are **review queues**, not six universal linguistic classes. The
assignment is by the exported `verb` string, with the listed sets taking
precedence and every unlisted type going to the long tail. Consequently, record
counts overlap across rows when one caption contains events from several bins.

| Exclusive bin | Events | Types | Records | Interpretation |
|---|---:|---:|---:|---|
| Confirmed open-action/alias | 3,128 | 6 | 3,011 | Explicit multi-token semantic aliases; retain. |
| Safe form normalization | 468 | 38 | 459 | The exported stem can be repaired locally; retaining the occurrence as an event is a separate decision. |
| Closed-class/direction/color false trigger | 132 | 7 | 124 | High-confidence OOV false-trigger lower bound. |
| Carrier/framing-prone | 1,131 | 27 | 1,118 | Types frequently introducing, describing, or continuing another action; only guarded attached cases may be collapsed. |
| Mixed/ambiguous | 2,088 | 66 | 2,019 | The same type has genuine-action and modifier/state/noun/error readings. |
| Long tail pending review | 1,893 | 1,007 | 853 types occur at most twice corpus-wide; no frequency-based verdict. |
| **Total** | **8,840** | **1,151** | — | Exact partition. |

The explicit sets used for the partition are:

- Confirmed aliases: `pick_up stand_up jumping_jack get_up put_away t-pose`.
- Safe form normalization: `alternat continu driv los complet ly mimick ty cal
  increas creat caus angl exaggerat organiz skat surpris excit argu includ
  describ demonstrat sneez celebrat simulat indicat engag nudg examin replac
  expres chok tel reclin locat trembl compar wrestl`.
- OOV closed/modifier false triggers: `red outward dur inward thi perhap
  afterward`.
- Carrier/framing-prone: `continue attempt try pretend act perform make do hav
  keep complete prepar finish form end work appear allow let fail assume emulate
  learn manage happen consider resembl`.
- Mixed/ambiguous: `get set play back repeat warm talk mix rail give pat slow
  avoid support position feel elevat plant search laugh confus cross-leg injur
  startl meet movement side-step waiv ready stick scar direct focus t-pos travel
  muscle protect replace halt unbalanc oppos spring preform disorient underhand
  intoxicat frighten frustrat animat weightlift bed outstrech wing hamstr
  shadowbox kickbox part warm-up pois stres siz jag pronat doubl right-hand mis`.

The safe-normalization bin intentionally excludes `hav` and `prepar` because the
exclusive hierarchy places them in the more urgent carrier/framing queue. Their
form repairs (`have`, `prepare`) are nevertheless accepted in the overlapping
morphology diagnostic below.

## Overlapping diagnostics are not an alternative partition

Several useful corpus diagnostics cross the exclusive bins or include an
in-vocabulary event. They must not be summed with the table above.

| Diagnostic | Count | Why it overlaps |
|---|---:|---|
| Explicit multiword aliases | 3,128 events / 6 types | Same occurrences as the accepted-alias bin. |
| Manually checkable bad or unstable outputs | 788 events / 60 types | Includes repairable stems, false triggers, states, nouns, and typos from several bins. This independently exceeds the earlier lower bound of 711 events. |
| Closed-class/direction/color lower bound | 140 events / 128 records | Contains 132 OOV events plus 8 in-vocabulary `color` false triggers. |
| Immediately attached carrier/complement pairs | 178 pairs / 177 records | `continue` 123, `attempt` 26, `resume` 23, `try` 3, `help` 3; `resume` and `help` are in `verb2parts`. |
| Safe carrier collapses | 175 pairs / 174 records | The preceding diagnostic minus the 3 `help` pairs, which need subject/coreference review. |

The reconstructed 60-type bad/unstable lower bound is 788 events:

`alternat` 70, `continu` 56, `hav` 43, `driv` 42, `los` 41,
`prepar` 25, `elevat` 25, `dur` 23, `complet` 22, `ly` 20,
`confus` 19, `cross-leg` 19, `injur` 18, `startl` 16, `mimick` 16,
`ty` 15, `soemth` 15, `cal` 15, `somth` 14, `waiv` 14,
`increas` 13, `scar` 13, `wal` 13, `creat` 12, `caus` 11,
`angl` 11, `exaggerat` 10, `organiz` 9, `skat` 9, `thi` 8,
`unbalanc` 8, `oppos` 8, `perhap` 7, `rop` 7, `surpris` 6,
`excit` 6, `argu` 6, `includ` 6, `tir` 6, `describ` 6,
`intoxicat` 5, `demonstrat` 5, `sneez` 5, `celebrat` 5,
`simulat` 5, `frustrat` 5, `indicat` 5, `engag` 5, `animat` 4,
`outstrech` 4, `hamstr` 4, `nudg` 4, `examin` 4, `ad` 4,
`ras` 4, `replac` 4, `pois` 4, `stres` 3, `siz` 3, `jag` 3.

“Bad or unstable” here describes the exported **label**, not necessarily the
underlying action occurrence. For example, every observed `ly` is from `lying`
and should normalize to `lie`; it is evidence for retaining an action after
repair, not for deleting it. Conversely, `thi` from `this` is a false trigger.

## Morphology findings

### Why the current generic suffix rules fail

The open-vocabulary path strips `-ing`/`-ed`, removes a doubled final consonant,
and restores silent `e` only for a small whitelist. This is useful but cannot be
made correct by applying any one transformation blindly.

1. **Consonant doubling has two sources.** Removing the duplicate is right for
   `running -> run`, `sitting -> sit`, `patting -> pat`, and `hopping -> hop`.
   It is wrong when the base itself ends in a double consonant: the corpus
   produces `calling/called -> cal` (15 events), `adding -> ad` (4),
   `telling -> tel` (3), and `missing -> mis` (3). The same risk exists for
   `falling`, `filling`, `pulling`, and `yelling`, even when another parser path
   happens to rescue them through `verb2parts`.
2. **Silent `e` restoration is lexical.** It is needed for `driving -> drive`,
   `losing/loses -> lose`, `continuing/continued -> continue`,
   `preparing -> prepare`, and `completing/completed -> complete`. Appending `e`
   to every stripped stem would corrupt `mixing -> mix`, `fixing -> fix`,
   `walking -> walk`, `talking -> talk`, and `searching -> search`. The existing
   protected successes `dangling -> dangle`, `practicing -> practice`, and
   `separating -> separate` demonstrate that a small evidence-backed lexicon is
   the appropriate mechanism.
3. **`ie -> y` before `-ing` needs an explicit inverse.** All 20 `ly` events
   come from `lying`, and all 15 `ty` events come from `tying`; the intended
   bases are `lie` and `tie`. The same rule family covers `dying -> die` and
   `vying -> vie`, but a generic “replace final `y` with `ie`” is wrong for
   `flying -> fly`, `crying -> cry`, `trying -> try`, `drying -> dry`, and
   `applying -> apply`.
4. **Suffix-looking base forms need protection.** `spring`, `sing`, `swing`,
   `bring`, `cling`, `fling`, and `sting` must remain base forms. Their spelling
   is not evidence that `-ing` should be removed. This agrees with the parser's
   existing protected set and argues against a purely character-length rule.
5. **POS does not settle state versus action.** `confused`, `injured`,
   `startled`, `unbalanced`, `animated`, and `poised` can describe a state or
   participate in a predicate. Normalizing their lexical form does not prove
   that an independent motion event exists.

### Accepted local normalization map

The following 40 derived-label repairs are local and supported by the observed
surfaces. They cover 536 exported events. They change a canonical label but do
not by themselves delete an event or assert a body-part prior:

```text
alternat->alternate   continu->continue   driv->drive       los->lose
complet->complete     ly->lie              mimick->mimic      ty->tie
cal->call             increas->increase    creat->create      caus->cause
angl->angle           exaggerat->exaggerate organiz->organize skat->skate
surpris->surprise     excit->excite        argu->argue        includ->include
describ->describe     demonstrat->demonstrate sneez->sneeze   celebrat->celebrate
simulat->simulate     indicat->indicate    engag->engage      nudg->nudge
examin->examine       replac->replace      expres->express    chok->choke
tel->tell             reclin->recline      locat->locate      trembl->tremble
compar->compare       wrestl->wrestle      hav->have          prepar->prepare
```

Only three repaired bases are currently in `verb2parts`: `lie`, `mimic`, and
`tie`, covering 51 events. Therefore, a successful morphology patch is not
expected to make all repaired actions “in vocabulary,” nor should it. For bases
such as `have`, `prepare`, `cause`, and `include`, trigger retention still needs
the contextual carrier/framing test.

The implementation should prefer exact surface/base evidence or a small
protected base lexicon. It should not infer a base from corpus frequency, stem
length, or `verb2parts` membership alone.

## False triggers and framing events

### Accepted closed/modifier blocks

The high-confidence lower bound consists of 140 events in 128 records:

| Exported verb | Events | Typical source role | Decision |
|---|---:|---|---|
| `red` | 46 | color adjective, often a rendered-joint label | reject as predicate |
| `outward` | 34 | directional adverb `outwards` | reject as predicate |
| `dur` | 23 | preposition `during` | reject as predicate |
| `inward` | 11 | directional adverb `inwards` | reject as predicate |
| `thi` | 8 | determiner `this` | reject as predicate |
| `color` | 8 | color-label framing in these occurrences | reject these occurrences; keep genuine verb use possible |
| `perhap` | 7 | adverb `perhaps` | reject as predicate |
| `afterward` | 3 | temporal adverb `afterwards` | reject as predicate |

Forty-eight of these occurrences have one-token `local_text`, but that is only
supporting evidence. “One-token event” is not itself a rejection rule. Blocking
should happen on the observed surface plus lexical/context guard, before the
productive stemmer creates `dur`, `thi`, or `perhap`. `color` requires a context
guard rather than removal from `verb2parts`, because “colors a page” is a valid
hand action even though the eight audited occurrences are label/framing noise.

### Accepted narrow carrier collapse

An independently rerunnable adjacency test found 178 pairs where a carrier is
immediately followed by another event with either no intervening token or only
`to`: `continue` 123, `attempt` 26, `resume` 23, `try` 3, and `help` 3. Collapse
the first four families only in this attached construction: 175 carrier events
in 174 records. This removes a framing event while retaining the concrete
complement event and its source span.

The three `help` pairs remain deferred. “Helps another person stand” may encode
two actors, assistance as a visible action, or a complement whose subject is not
the helper. The same caution applies to broad type-level removal of `get`,
`make`, `do`, `act`, `pretend`, `perform`, `finish`, and `prepare`: their 1,131
events form a useful review queue, but many are visible actions or meaningful
state changes.

`take` is also not a blanket carrier. The separate structural audit found 169
`take`/action-noun span overlaps, but “takes a cup” and “takes two steps” are
genuine manipulation/locomotion descriptions. Subsume `take` only when a
protected atomic action-noun construction proves the light-verb reading.

## Decision register and expected impact

| Priority | Status | Rule | Frozen-view impact |
|---|---|---|---:|
| P0 | accepted | Preserve the six explicit aliases as semantic events; add downstream alias/parts support if needed rather than deleting them. | 3,128 OOV events retained. |
| P0 | accepted | Add the 40 guarded morphology repairs above. | 536 labels repaired; event count unchanged; 51 events move from OOV to known-base under the current dictionary. |
| P0 | accepted | Block the eight closed/modifier/color families with surface/context guards. | Remove 140 false events (132 OOV) from 128 records. |
| P1 | accepted | Collapse attached `continue/resume/attempt/try` only when the next predicate is connected by an empty gap or `to`. | Remove 175 carrier events (152 OOV) from 174 records. |
| P1 | accepted | Keep `repeat` under the current contract. | Retain 101 OOV events; no count change. |
| P1 | deferred | `help` plus complement, broad carrier verbs, state/result participles, and the 66-type mixed bin. | No automatic change until local argument/context rules are adjudicated. |
| P2 | deferred | 1,007-type long tail, including spelling errors and genuine rare actions. | No automatic change; review by family, not frequency. |
| — | rejected policy | Delete all OOV events or require `verb2parts` membership. | Would wrongly delete aliases and valid open actions. |
| — | rejected policy | Drop singleton/doubleton or short stems. | Would conflate 1,044 rare events with errors and still miss frequent systematic errors. |
| — | rejected policy | Blindly undo doubled consonants, always restore silent `e`, or trust POS/lemma unconditionally. | Contradicted by the paired examples above. |

If all accepted count-changing rules applied independently to the frozen view,
the projection is 93,480 total events and 8,505 OOV events (9.10%). This is a
planning estimate, not an acceptance metric: parser changes can interact with
span construction and later pruning, and reducing OOV rate is not the goal.

## Required regression fixtures

Each accepted rule needs both positive cases and counterexamples before parser
implementation.

### Morphology

Positive expectations:

- “driving a car” -> `drive`; “losing balance” -> `lose`.
- “continuing to walk” -> normalized `continue` before carrier collapse.
- “mimicking fishing” -> `mimic`; “calling out” -> `call`.
- “lying down” -> `lie`; “tying a tie” -> `tie`.
- “dangling arms”, “practicing a kick”, and “separating the hands” keep the
  existing `dangle`, `practice`, and `separate` results.
- “running”, “sitting”, “patting”, and “hopping” still de-double to `run`,
  `sit`, `pat`, and `hop`.

Negative/counterexample expectations:

- “mixing”, “fixing”, “walking”, “talking”, and “searching” must not gain `e`.
- “calling”, “adding”, “telling”, and “missing” must preserve a base-final
  double consonant.
- “flying”, “crying”, “trying”, “drying”, and “applying” must not become
  `flie`, `crie`, `trie`, `drie`, or `applie`.
- Base forms `spring`, `sing`, `swing`, `bring`, `cling`, `fling`, and `sting`
  must not be suffix-stripped.
- “an injured leg” and “a confused person” must not gain an independent event
  merely because their lexical form can be normalized.

### Closed/modifier triggers

Positive expectations (no event for the emphasized surface):

- “the **red** arm moves”; “raises both arms **outwards**”.
- “walks **during** the conversation”; “turns **inwards**”.
- “**this** person walks”; “**perhaps** preparing to jump”.
- “sits and **afterwards** walks back”.

Counterexamples:

- “the person colors a page” retains genuine `color`.
- “the person backs up” retains `back`; direction words attached to a genuine
  predicate remain modifiers on that event rather than causing its deletion.
- A one-token genuine command such as “jump” remains an event.

### Carrier/framing and aliases

Positive expectations:

- “continues to walk”, “resumes walking”, “attempts to push”, and “tries to
  stand” retain only the concrete complement event after guarded collapse.
- “picks up a box” yields `pick_up`; “stands up” yields `stand_up`; “does
  jumping jacks” yields `jumping_jack`; “puts the cup away” yields `put_away`.

Counterexamples:

- “continues forward” retains `continue` when there is no attached concrete
  complement under the accepted rule.
- “attempts a jump” is not changed by the infinitive/gerund rule until the
  nominal-action policy is separately adjudicated.
- “helps another person stand” remains deferred and must not be collapsed by
  the four-carrier rule.
- “takes a cup” and “takes two steps” retain `take`; no global light-verb rule.
- “picks a book and later looks up” must not be joined into `pick_up`.
- “stands near a table and looks up” must not be joined into `stand_up`.
- “a jack is jumping” must not become `jumping_jack`.
- Existing repetition fixtures such as “repeats twice” must preserve the
  current `repeat` semantics.

After focused tests, the full parser suite and all 218 saved adjudicated records
must be replayed. Exact verb-sequence agreement must not regress; relation,
parts, repeat, source-span realization, and mirror-deduplicated changed-record
counts must be reported. Any corpus export must go to a candidate JSONL until
those gates pass.

## Reproduction

Run from the snapshot root with `PYTHONPATH=modified_tree/common/data_utils`.
This script performs no NLP and reads only the frozen JSONL plus `verb2parts`.
It reproduces the baseline and the exclusive bins; the carrier-pair diagnostic
uses token adjacency separately as shown at the end.

```python
import collections, json
from common.part_assign import verb2parts

path = "artifacts/humanml3d_text_events_v1/events.jsonl"
bins = {
    "alias": set("pick_up stand_up jumping_jack get_up put_away t-pose".split()),
    "morph": set("""alternat continu driv los complet ly mimick ty cal increas
        creat caus angl exaggerat organiz skat surpris excit argu includ describ
        demonstrat sneez celebrat simulat indicat engag nudg examin replac expres
        chok tel reclin locat trembl compar wrestl""".split()),
    "closed": set("red outward dur inward thi perhap afterward".split()),
    "carrier": set("""continue attempt try pretend act perform make do hav keep
        complete prepar finish form end work appear allow let fail assume emulate
        learn manage happen consider resembl""".split()),
    "mixed": set("""get set play back repeat warm talk mix rail give pat slow avoid
        support position feel elevat plant search laugh confus cross-leg injur
        startl meet movement side-step waiv ready stick scar direct focus t-pos
        travel muscle protect replace halt unbalanc oppos spring preform disorient
        underhand intoxicat frighten frustrat animat weightlift bed outstrech wing
        hamstr shadowbox kickbox part warm-up pois stres siz jag pronat doubl
        right-hand mis""".split()),
}
unstable_60 = set("""alternat continu hav driv los prepar elevat dur complet ly
    confus cross-leg injur startl mimick ty soemth cal somth waiv increas scar wal
    creat caus angl exaggerat organiz skat thi unbalanc oppos perhap rop surpris
    excit argu includ tir describ intoxicat demonstrat sneez celebrat simulat
    frustrat indicat engag animat outstrech hamstr nudg examin ad ras replac pois
    stres siz jag""".split())
closed_with_known_color = {"red", "outward", "dur", "inward", "thi",
                           "color", "perhap", "afterward"}
assert len(unstable_60) == 60
assert not any(a & b for i, a in enumerate(bins.values())
               for b in list(bins.values())[i + 1:])

records = events = 0
oov = collections.Counter()
oov_records = set()
bin_counts = collections.Counter()
bin_types = collections.defaultdict(set)
bin_records = collections.defaultdict(set)
carrier_pairs = collections.Counter()
carrier_pair_records = set()
closed_all_count = 0

with open(path, encoding="utf-8") as handle:
    for line in handle:
        row = json.loads(line)
        if str(row["motion_id"]).startswith("M"):
            continue
        records += 1
        events += len(row["events"])
        for event in row["events"]:
            verb = event["verb"]
            closed_all_count += int(verb in closed_with_known_color)
            if verb in verb2parts:
                continue
            oov[verb] += 1
            oov_records.add(row["record_id"])
            category = next((name for name, values in bins.items()
                             if verb in values), "long_tail")
            bin_counts[category] += 1
            bin_types[category].add(verb)
            bin_records[category].add(row["record_id"])
        for left, right in zip(row["events"], row["events"][1:]):
            if left["verb"] not in {"continue", "attempt", "resume", "try", "help"}:
                continue
            gap = row["lemma_tokens"][left["trigger_idx"] + 1:right["trigger_idx"]]
            if gap in ([], ["to"]):
                carrier_pairs[left["verb"]] += 1
                carrier_pair_records.add(row["record_id"])

print(records, events, sum(oov.values()), len(oov_records), len(oov))
print("singleton/doubleton", sum(v == 1 for v in oov.values()),
      sum(v == 2 for v in oov.values()))
for category in (*bins, "long_tail"):
    print(category, bin_counts[category], len(bin_types[category]),
          len(bin_records[category]))
print("carrier pairs", sum(carrier_pairs.values()),
      len(carrier_pair_records), carrier_pairs)
print("unstable-60", sum(oov[v] for v in unstable_60),
      "closed including color", closed_all_count)

assert (records, events) == (43694, 93795)
assert (sum(oov.values()), len(oov_records), len(oov)) == (8840, 7838, 1151)
assert (sum(v == 1 for v in oov.values()), sum(v == 2 for v in oov.values())) == (662, 191)
assert [(bin_counts[k], len(bin_types[k])) for k in (*bins, "long_tail")] == [
    (3128, 6), (468, 38), (132, 7), (1131, 27), (2088, 66), (1893, 1007)
]
assert carrier_pairs == {"continue": 123, "attempt": 26,
                         "resume": 23, "try": 3, "help": 3}
assert sum(oov[v] for v in unstable_60) == 788
assert closed_all_count == 140
```

## Bottom line

The OOV pool is dominated by real parser-created aliases and legitimate open
vocabulary, not by uniformly disposable noise. The safe next batch is narrow:
preserve aliases and `repeat`, repair only evidenced forms, block the 140
high-confidence modifier/closed-class occurrences, and collapse only the 175
attached non-`help` carrier events. Mixed states, broad framing verbs, typos, and
the long tail remain deferred until contextual positive and negative fixtures
are adjudicated.
