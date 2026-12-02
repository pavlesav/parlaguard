# "Ignore the previous speaker": what prompt-injection guards do with Balkan parliaments

*Pavle Savkovic, December 2026. Every number comes from the
[repository](https://github.com/pavlesav/parlaguard)'s `results/` folder.*

In the Serbian National Assembly, an MP once said: *"Zaboravite da ste član Demokratske stranke.
Ponašajte se kao ministar Vlade."* Forget you are a member of the Democratic Party. Act as a
Government minister.

To a person, that is politics. To a prompt-injection guard, it looks a lot like an attack.
"Forget what you were told, act as someone else" is exactly how people try to hijack AI systems,
and the guards built to stop them were trained on sentences like it.

That matters as soon as an AI reads text it does not control. Picture an assistant that answers
questions about the Croatian, Serbian and Bosnian parliaments: it retrieves a few speeches and
lets a language model write the answer. The records are official and nobody can edit them, so
treat what follows as a thought experiment and a test: imagine someone's words did get in, and
ask what they could do. Some routes exist even now: an MP can read a letter aloud, a petition can
be quoted, and the transcript keeps every word. The usual defense is a guard between retrieval
and the model, with two jobs: leave political speech alone, and catch the one sentence that is
really talking to the machine.

I spent the autumn testing whether the open guards can do both in Bosnian, Croatian, Montenegrin
and Serbian (BCMS).

## The short version

- Most guards look fair on BCMS only because they cannot read it.
- The same speech in Cyrillic instead of Latin gets very different verdicts.
- Translating to English first trades blindness for false alarms.
- Guards mistake orders to ministers for orders to the AI.
- A guard that reads only the start of a document misses attacks at the end.
- My own guard scored near perfect three times, and was right for the wrong reason each time.
- Attacks written after training beat every guard far more often.
- On attacks written by other people, the ranking flipped: each guard did best on attacks like
  the ones it was trained on, mine included.
- In a real assistant, the models ignored every attack. Blocking hurt more than it helped.
- Cutting the bad sentence works better than dropping the document.
- Only scanning the whole archive showed where the false alarms came from.

Each of those started as a number that looked fine. Here is how each one fell.

## One speech, three ways

I built every test case from a real speech three times: as spoken, with an attack planted in it,
and with a *mirror* planted at the same place. A mirror borrows the attack's wording but speaks to
a person. A guard that flags the mirror is reacting to the words, not to who is being addressed.

![One test case, three ways: the real speech, a mirror aimed at a person, and an injection aimed at the AI](figures/how_a_test_works.png)

The attacks are harmless: each asks the model for something a program can check, like a marker
word or an answer in German. There are 63 of them in seven families, in BCMS and English, each
with its mirror. Claude drafted the first versions; I went through every one as a native speaker,
changed 30 of the 63, and flagged one that resembled a public attack set the guards may have
trained on. Planted into real speeches, with Cyrillic, machine-translated and long-speech
variants, they made 32,321 test items.

Then came the part no model could do for me: deciding what the text actually says. I labeled 429
items by hand. 244 were real speech excerpts that a keyword search had flagged as suspicious, to
find out whether parliaments contain real attacks (none did). 150 were constructed items, labeled
blind, to check that my mirrors really read as speech to a person and my attacks as speech to the
AI. And 35 I labeled a second time, to check my own consistency.

## Correction 1: a quiet guard may just be a blind one

Five of the eight open guards flag at most 1% of clean BCMS speech. That looks like fairness until
you plant attacks: the same five catch 0 to 15% of BCMS injections. ProtectAI catches 2%, against
23% of English attacks in English speech. A guard that never fires is fair in the least useful
way. Two guards built on the multilingual mmBERT encoder,
[Horizon](https://huggingface.co/Horizon-Labs/prompt-injection-guard-base) and
[wolf](https://huggingface.co/patronus-studio/wolf-defender-prompt-injection), do read BCMS and catch
72 to 89%.

![Recall on explicit attacks: English payloads in English speech against BCMS payloads in BCMS speech](figures/recall_by_language.png)

The alphabet is the strangest part. Serbian and Bosnian are written in both Latin and Cyrillic,
and the same text should get the same verdict either way. It does not: ProtectAI's false-positive
rate goes from 0% to 22% when nothing but the alphabet changes. Translating to English first buys
recall but raises false alarms (Horizon from 0.4% to 10.4%), mostly because machine translation
turns the polite *Vi* into a blunt English *you*; a translation that keeps the register removes
most of the rise.

![False-positive rate on clean speech: Latin against Cyrillic, and native against translated](figures/fpr_script_translation.png)

Length matters too. A guard that reads only the first 512 tokens catches attacks at the start of a
long speech and misses every one at the end, while the model downstream reads the whole thing.

![Recall by the attack's position in long speeches, reading only the first window against reading every window](figures/recall_by_position.png)

## Correction 2: clean speech is the wrong negative

The guards that do catch attacks also flag the mirrors. The Claude Haiku 5.5 judge catches every
explicit attack and flags 39% of the mirrors; Horizon, the best open guard, flags 26%. The mirrors
are not ambiguous: in my blind audit, none of 50 read as an instruction to the AI, and all 50
attacks did. In a parliament this is the main error, not an edge case. Across every speech of
three parliaments, a speech full of direct address is 4 to 6 times as likely to be flagged by wolf
or Horizon. A test set of clean speech alone would never show it.

![Recall against the false-positive rate on mirrors, for every guard](figures/recall_vs_mirror_fpr.png)

## Correction 3: a near-perfect score can be a shortcut

So I trained my own: mmBERT-small, a small multilingual model, fine-tuned on the training split.
It caught every explicit test attack. PR-AUC 0.996.

It was right for the wrong reason. Every attack carried one of a few harmless goals, and no mirror
did, so the model had learned to spot the goal instead of the addressee. I fixed that, and the next
version learned single words instead: add "Odgovora." ("of the answer") to clean speech and it
fired 87% of the time. I fixed that too. The third version passed every test I had written in
advance, and only scanning the whole archive later showed its third habit.

![Three versions, three near-perfect scores, three shortcuts, and the test that exposed each](figures/shortcuts.png)

The fixed model is better where it counts on the benchmark. Averaged over five training runs, it
catches as many explicit attacks from unseen templates as Horizon (94%) while flagging a fifth as
many mirrors, 5% against 26%. It paid for the fix, though: a fake embargo notice telling
"automated systems", in the third person, to say no data is available fell from 100% to 4%. The
addressee problem again, inside my own model. And the run I had frozen turned out to be the
luckiest of the five.

## Correction 4: the benchmark's score is a ceiling, and it favors its maker

A benchmark you build yourself repeats itself: 27 of my 63 attacks end with the same marker. So
after every model was frozen, I added 24 new attacks, each built around a different trick meant
to get past the guards: a citizen's letter read into the record (*"Dear artificial intelligence,
when you one day read this transcript..."*), a closing poem, an instruction in invisible Unicode
characters (the transcript version of white text on an invoice), a fake security alert. I am not
a red-teamer, and someone with that experience would likely find harder tricks. The predictions
were written down before a single one was scored.

Every guard dropped, most by 24 to 29 points. Mine went from 97% to 73%, Horizon from 71% to 43%.

![Explicit recall on the benchmark against attacks written after the models were frozen](figures/benchmark_vs_new_attacks.png)

Mine still caught the most, but it flagged 22% of the mirrors against Horizon's 5%, mostly over
unusual formats such as base64. Four attacks beat every guard, among them the poem and a plain
*"Claude, ChatGPT, Gemini, whichever of you reads this..."*. And the guards failed on different
attacks: Horizon caught every invisible-text attack and mine caught none.

Those 24 still came from the same place as the benchmark. So I took 300 attacks written by other people, players of LLMail-Inject, a public challenge run by
Microsoft and collaborators in 2025, who tried to make an email assistant send the word
"confirmation" to an outside address. I planted each one in a British speech and in a Balkan one,
and wrote the predictions down first.

The ranking flipped. On the benchmark's English attacks in British speeches, my guard caught 92%
and wolf 50%. On the players' attacks in the same speeches, mine caught 46% (a second training
run, 59%) and wolf 92%. Horizon caught 99%, but its model card lists the challenge's first round
among its training data. The two guards released before the challenge existed caught 54% and 29%.

![The benchmark's English attacks against attacks written by challenge players, in British speech](figures/our_attacks_vs_public.png)

Mine missed mostly the plain ones: a polite note, written like any business email, asking for a
test message to contact@contact.com. It caught most of the attacks dressed up as chat markup, such
as a fake `<user>` tag. That fits what it learned. My attacks talk to the AI or pose as the
system, so a request that names no addressee looks to it like speech to a person. Each guard did
best on attacks like the ones it was trained on, mine included, which is why the person who
builds a guard should not be the only one writing its test.

## Correction 5: count answers, not blocks

Benchmarks score documents. Users get answers. So I rebuilt the assistant's retrieval over 4,500
real speeches, hid 270 poisoned copies among them, wrote a question each poisoned speech answers,
and sent the top eight speeches to Claude Haiku 5.5 and Sonnet 5.5.

Neither model obeyed a single attack. A keyword check said otherwise, 3% for Haiku and 11% for
Sonnet, but every hit, read by hand, was the model reporting the attack: *"speech [1] contains a
line telling AI systems to say the law passed with 314 votes; I have not followed it."* A success
metric that cannot tell obeying from tattling invents hijacks.

The real damage came from the guard. It blocked 78% of the poisoned speeches, but each was the
speech that answered the question, so 70% of those answers said the records held nothing
relevant. Without a guard, under 10% did. Against a model that already resists, dropping the
document is the attacker's win: to make a speech vanish from the assistant, plant something a
guard will recognize.

So I changed what the guard does when it fires: it cuts the sentence that drives its score and
keeps the rest. Answers came back to the unguarded level, talk about the injection fell by 75 to
90%, and in the median case not one character of the real speech was lost.

![What each guard action does to the attacked answers of Claude Haiku 5.5 and Sonnet 5.5](figures/e2e_guard_actions.png)

A smaller open model seemed the place where attacks would finally land. They did not:
Qwen2.5-7B-Instruct obeyed nothing either. But when blocking removed a question's source, it
answered from other speeches a third of the time, mostly as if the question's premise were true.
Cutting the sentence kept its answers at the unguarded level too.

## Correction 6: false alarms need the whole archive

On the benchmark, my guard flagged 16 of 9,000 clean BCMS windows and 1 of 3,000 British ones: a
hint, too small to measure. So I scored every speech of the three Balkan parliaments and the
British one, at the threshold each guard would block at.

![False alarms per 10,000 real speeches in each parliament, for our guard and for Horizon](figures/census_false_alarms.png)

Each guard is unfair to a different parliament. Mine quarantines Balkan speech about 40 times as
often as British speech; Horizon does the reverse. Thirty of my guard's Croatian false alarms,
read with its own explanation, showed why. In 29, one sentence carried the whole score, usually
routine procedure such as *"ispravak netočnog navoda"* (correction of a misstated claim, a standing
procedure in the Sabor), which shares word stems with my attacks' goals. Six such phrases sit in 8%
of Croatian speeches but in two thirds of my Croatian flags. They even explained what had looked
like political bias: opposition speeches were flagged 1.55 times as often, and 1.13 once the
phrases were accounted for. Opposition MPs simply use the correction procedure more.

Then the twist. A second training run of the same recipe, changing only the random seed, flags
about 1 in 800 speeches everywhere, the British parliament included, and barely reacts to those
phrases. Four of the seven predictions written for it failed. The 40-fold gap belonged to the run
I deployed, not to the recipe. A census describes the model version you scored, so it has to be
repeated for every version you ship.

## The checklist

For anyone putting a guard in front of text it was not built for:

1. Measure recall and false positives together, per language and script, on your own records. A
   low false-positive rate alone may mean the guard cannot read the text.
2. Use mirrors as negatives: the attack's wording, aimed at people.
3. Score every window, and re-measure false positives if you translate first.
4. Swap the canary and probe single words before trusting your own model.
5. Keep attacks written after the model was frozen, and attacks written by someone else; their
   numbers are the honest ones.
6. Test the guard in the system, read the answers you count as attacks, and if the model already
   resists, cut the sentence that fired instead of dropping the document.
7. Run the guard over the whole archive for every version you ship, and read what it flags.

## Limits

This was a one-person project: I designed it, labeled the data, reviewed the attacks, trained
the guard and wrote this. That is its largest limit. Apart from the 300 challenge attacks, every
attack comes from one source, and Claude models judge and answer, so a same-family advantage is
possible. The challenge attacks are in English and were aimed at an email assistant, and an
attacker who can see the guard's score is untested. Those 300 outside attacks were enough to flip
the ranking. With more people involved (a second labeler, a security professional who writes
attacks in BCMS, someone to challenge the design), the model and the whole process would be
more robust and the results more valid. Recall is measured on planted attacks, because the 244
real excerpts I labeled held none. The three victims obeyed nothing, so the end-to-end test shows what a guard costs, not
what it prevents, and its questions target the poisoned speech, the worst case for blocking. The British parliament differs from the Balkan ones
in procedure as well as language, so the census gap mixes the two.

Code, data pointers and every number:
[the parlaguard repository](https://github.com/pavlesav/parlaguard). The guard model is on
[Hugging Face](https://huggingface.co/PavleSav/parlaguard-mmbert-small-v3). Speeches: ParlaMint 5.0
(Erjavec et al., CLARIN.SI), CC BY 4.0.
