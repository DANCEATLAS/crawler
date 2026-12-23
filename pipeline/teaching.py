"""Teaching research — how to teach anyone to dance, for the Best Dance Friend (BDF).

A standing research mission, separate from the atlas of dances (owner direction, 17 November 2026): find, filter and join
everything that shows how dancing is best taught, so that BDF's way of teaching rests on evidence and keeps deepening.
Every night, on free allowances only (Gemini free tier, YouTube Data API units, Europe PMC, arXiv, Wikipedia):

1. FIND LESSONS      beside the lessons the crawler finds for each dance, the lessons that teach what every dance shares
                     (the beat, groove, balance, confidence, first steps), in several languages   → pedagogy/foundation_lessons.json
2. RANK TEACHERS     every lesson is grouped by teacher (channel) and ranked by what learners wrote under the lessons:
                     crowd wisdom, not views                                                       → pedagogy/teachers.json
3. STUDY THE METHOD  the best lessons of the best-ranked teachers are watched with one question: HOW does this teacher
                     teach (screen, sequence, cues, encouragement, what is offered when a step is hard). The public
                     comments are read in the same call: what learners find hard, what clicked, what they ask for
                                                                                                   → pedagogy/methods/<video>.json
4. READ THE RESEARCH a list of topics (how movement is learned, what keeps people coming back, what is universal in
                     music and dance) and an open search that never ends: the most cited papers on dance and learning,
                     a few a night. A finding is kept only when its quote is found in the source     → pedagogy/science/<key>.json
                     A subject of the list is judged against itself; a subject about the person is asked a question of
                     its own, and the subjects of the field of machines are read from a second index as well (17 December 2026)
5. JOIN (no model)   the three kinds of evidence meet on one vocabulary of teaching practices     → BDF_TEACHING_SYSTEM.md,
                     pedagogy/bdf_system.json, public/catalog/bdf_teaching_system.json (for the AI teaching service)

Breadth first (one lesson from every ranked teacher), then depth (up to METHOD_PER_TEACHER lessons of the best), so the
mission never runs dry. Every observation is an unreviewed machine reading with a timestamp, so a person can check it;
the ranking counts learners' own words and is not a verdict on a teacher.
"""
import os, re, glob, math, time, datetime as dt, urllib.parse
from collections import Counter
from .common import jload, jsave, log, warn, now_iso, slugify, get_json, http, LLM, Report

PED = "pedagogy"
TEACHERS = os.path.join(PED, "teachers.json")
METHODS_DIR = os.path.join(PED, "methods")
SCIENCE_DIR = os.path.join(PED, "science")
FOUNDATION_LESSONS = os.path.join(PED, "foundation_lessons.json")
STATE = os.path.join(PED, "research_state.json")
SYSTEM_JSON = os.path.join(PED, "bdf_system.json")
PUBLIC_JSON = os.path.join("public", "catalog", "bdf_teaching_system.json")
DOC = "BDF_TEACHING_SYSTEM.md"
LESSONS = "tutorial_results.json"
METHOD_SECONDS = 600
RETRY_DAYS, SCIENCE_REFRESH_DAYS = 30, 180
PAPER_DEPTH_MAX = 120   # how far down a query's most-cited list the open search may look (20 more with every turn through the queries)
BASICS = "basics-"   # slug prefix of the lessons that teach what every dance shares
TALKS = "how-teachers-teach"   # the basics topic that holds talks, not lessons
MOVEMENT_TALKS = "movement-directors"   # talks and interviews of movement directors and movement coaches (the owner, 30 November 2026)
# A search for talks also returns ordinary step lessons: a talk is kept only when its title speaks of teaching or learning
# and does not announce a lesson. The word "teacher" alone is not enough: fan videos about a star who is "a dance teacher"
# carry it too. Nor are "improve", "secrets" or "tips": the night of 21 November 2026 kept "Improve Your Footwork!" and
# "Pirouette Tutorial: Ballet Beginner Secrets" as talks.
TALK_TITLE = re.compile(r"how (?:i|to|we|do you) teach|teaching (?:danc|beginner|adult|kid|child|tip|method|philosoph|people|someone|student)"
                        r"|(?:tips|advice|lessons?) for (?:dance )?teachers|what makes a (?:great|good) (?:dance )?teacher"
                        r"|\blearning (?:to|how|danc)|how to (?:\w+ )?(?:learn|improve|get better|practi[cs]e)\b|mistake|advice|\bwhy\b"
                        r"|philosoph|pedagog|mindset|confiden|motivat|struggl", re.I)
NOT_A_TALK = re.compile(r"tutorial|follow[- ]along|step[- ]by[- ]step|\broutine|choreograph|footwork|pirouette|\bsteps?\b|warm[- ]?up|work[- ]?out"
                        r"|\b(?:class|lesson|part|day) \d|beginner (?:class|lesson)|how to do\b", re.I)

def is_talk(title):
    t = str(title or "")
    return bool(TALK_TITLE.search(t)) and not NOT_A_TALK.search(t)

# The owner's direction of 30 November 2026 (PRODUCT_VISION.md): a movement director brings people who have never danced into
# another person's way of moving (an actor into Freddie Mercury or Elvis), and the best of them speak of why a body moves, not of
# steps. Their talks and interviews are studied like a teacher's talk. A search for them also returns trailers and film clips:
# a talk is kept only when its title names the craft, or the director the owner named, and does not announce something else.
MOVEMENT_TITLE = re.compile(r"movement (?:director|direction|coach|coaching|choreographer|consultant)|director of movement|polly bennett|\blaban\b|\blecoq\b", re.I)
NOT_A_MOVEMENT_TALK = re.compile(r"tutorial|follow[- ]along|\btrailer\b|show ?reel|\breel\b|official (?:video|audio|clip)|\blyrics?\b|full (?:movie|film|show|episode)"
                                 r"|warm[- ]?up|work[- ]?out|\b(?:class|lesson|part|day) \d", re.I)

def is_movement_talk(title):
    t = str(title or "")
    return bool(MOVEMENT_TITLE.search(t)) and not NOT_A_MOVEMENT_TALK.search(t)

TALK_TOPICS = {TALKS: is_talk, MOVEMENT_TALKS: is_movement_talk}
# Talks the owner named. 30 November 2026: his research brief on the movement director Polly Bennett (an AI wrote the brief;
# each address was looked up that day and is what its title says: a television demonstration of how she taught an actor to
# move like Elvis, a panel of three movement directors at Shakespeare's Globe, a long interview). The brief also named her
# showreel (finished work, not a talk) and an interview with the actor (the learner's side, which this study does not read yet).
NAMED_TALKS = {MOVEMENT_TALKS: ("auc7f1OPRr0", "iTB0jI7tdPo", "5t1X9AzJMsg")}
NAMED = frozenset(yid for ids in NAMED_TALKS.values() for yid in ids)
NAMED_BY = "named by the owner"   # basics topic -> what a title must say to be kept
FIRST_TALKS = (MOVEMENT_TALKS,)                                      # searched once each before the talk searches take their turns

# One vocabulary for all three kinds of evidence (teachers, learners, research): the join is on these keys.
# key: (what it is, what a teacher does about it)
PRACTICE = {
    "mirror_view": ("a mirrored or back view, so the learner copies without flipping left and right", "Show the step from behind or mirrored, so it can be copied directly."),
    "split_screen": ("two views at once: feet and whole body, front and back, or two speeds", "Show two views at once when feet and body both matter."),
    "on_screen_counts": ("counts, step names or arrows written on the screen", "Put the counts and the step names on the screen."),
    "demo_first": ("the whole step or phrase shown once at speed before it is broken down", "Show the whole thing once at speed before breaking it down."),
    "chunking": ("small pieces, each practised before the next one is added", "Teach one small piece at a time and practise it before adding the next."),
    "layering": ("feet first, then arms, styling, turns or a partner on top", "Feet first; add arms, styling and turns only when the feet are steady."),
    "tempo_ramp": ("slow first, then faster, then full speed", "Start slow and speed up in steps to full tempo."),
    "counts_and_rhythm": ("counting, or the rhythm spoken or clapped (quick-quick-slow, boom-cha)", "Count out loud or speak the rhythm."),
    "music_early": ("practice with the music early and often", "Bring in the music early, not only at the end."),
    "repetition": ("many repetitions, loops and follow-along rounds", "Repeat more than feels necessary, with follow-along rounds."),
    "recap_and_practice_plan": ("a recap, homework or a practice routine to take away", "End with a recap and one small practice to take away."),
    "imagery": ("an image or comparison instead of anatomy (\"paint the floor with your toe\")", "Give an image to aim at instead of a muscle to control."),
    "feel_and_groove": ("the feeling, bounce, weight and musicality before precision", "Teach the feeling and the bounce before precision."),
    "reason_for_the_movement": ("why this movement: the intention, the story or the history that makes a dancer move this way, given with its shape",
                                "Say what a movement is for, or where it comes from, before showing its shape, so that it is lived and not copied."),
    "character_and_attitude": ("the learner is asked to take on the character, the energy or the attitude of the dance or of one of its dancers, not only its shapes",
                               "Ask the learner to take on the dance's character and attitude, the way an actor takes on a part."),
    "watch_the_masters": ("the learner is sent to watch how the dance's own people or its great dancers move, and told what to look for",
                          "Point the learner to great dancers of this dance and say what to notice in them."),
    # looked for since 30 November 2026, from the owner's brief on how the movement director Polly Bennett works; like every
    # practice here they are things to look for, and count for the mentor only as far as lessons, talks and research show them
    "what_prepares_the_move": ("what the body does just before the move is shown and practised alone: the shift of weight, the bend, the breath or the accent that prepares it",
                               "Show what the body does one beat before the move, practise that small thing alone, then put the whole move back."),
    "from_what_you_already_do": ("the movement is built from something the learner already does: walking, an everyday action, a sport, an instrument, another dance",
                                 "Ask what already feels natural to the learner, and start the movement from there."),
    "same_thing_new_situation": ("the learner does what was just learned in a changed situation: other music, another direction, from the middle, after a pause or a missed beat",
                                 "Once a step holds, change one thing (the song, the direction, where it starts) and let the learner find it again."),
    "culture_and_meaning": ("where the dance comes from and what it means, inside the lesson", "Say where the dance comes from and what it means."),
    "play_and_variation": ("improvise, vary, make it yours", "Invite the learner to vary it and make it their own."),
    "quick_win": ("the learner is dancing something real within the first minutes", "Get the learner dancing something real in the first minutes."),
    "praise_and_expectancy": ("telling learners they can do it and celebrating small wins", "Tell learners they can do it, and name each small win."),
    "normalise_mistakes": ("mistakes are expected; the teacher makes light of them or shows their own", "Treat mistakes as normal, and show your own."),
    "fun_and_energy": ("humour, play and the teacher's own visible joy", "Bring humour and visible joy."),
    "autonomy": ("the learner chooses: pause, pick a tempo, pick a variation, own style", "Offer choices: the tempo, the variation, when to pause."),
    "social_connection": ("community, challenges, dancing with others, sharing", "Connect the learner with others: a partner, a challenge, something to share."),
    "reason_to_return": ("a reason to come back: the next lesson, a series, a challenge, a daily routine", "Give a reason to come back: the next step, a series, a routine."),
    "error_correction": ("the common mistake is named and its fix is shown", "Name the common mistake and show the fix."),
    "regression": ("an easier version is offered when the step is hard", "Offer an easier version the moment a step is hard."),
    "progression": ("a harder version, styling or speed for those who are ready", "Offer a harder version to those who are ready."),
    "body_adaptation": ("options for knees, balance, age, a small room or no partner", "Give options for different bodies, small rooms and no partner."),
    "self_check": ("how to check yourself: a mirror, filming, landmarks, questions to ask", "Teach learners how to check themselves."),
    # the mentor: not what is taught but who is teaching, and how the learner is met as a person
    "names_the_feeling": ("the teacher says out loud what the learner may be feeling (awkward, lost, frustrated) and answers it", "Say what the learner may be feeling, and answer it."),
    "own_story": ("the teacher shares their own beginnings, struggles or mistakes", "Share your own beginnings and struggles."),
    "dance_is_for_everyone": ("anyone can dance: any body, any age, no talent needed", "Say, and show, that dance belongs to everybody."),
    "learner_as_dancer": ("the learner is treated as a dancer already: \"you are dancing\", \"your style\"", "Treat the learner as a dancer from the first minute."),
    "long_road": ("the road ahead: what this leads to, how long it honestly takes, patience", "Show the road ahead and how long it honestly takes."),
    "checks_in": ("the learner is asked to notice: how did that feel, where is your weight, what changed", "Ask the learner to notice how it felt."),
    "rest_and_kindness": ("permission to pause, breathe or stop for today; kindness to oneself", "Give permission to pause and to come back tomorrow."),
    # owner, 21 November 2026: learning that feels at ease and inspiring, and learners who learn to teach others and take that into life
    "moment_of_presence": ("a moment to arrive before or after dancing: breath, stillness, listening to the music, giving thanks", "Open or close with a moment to arrive: breath, music, thanks."),
    "teach_back": ("the learner is asked to show, explain or teach the step to another person: a partner, a friend, the camera", "Ask the learner to show the step to another person."),
    "method_made_visible": ("the teacher says why it is taught this way, so the learner can do the same for others", "Say why you teach it this way, so the learner can pass it on."),
}
PRACTICES = {k: v[0] for k, v in PRACTICE.items()}
THEMES = [("See it", ["mirror_view", "split_screen", "on_screen_counts", "demo_first"]),
          ("Build it", ["chunking", "layering", "tempo_ramp", "counts_and_rhythm", "music_early", "repetition", "recap_and_practice_plan",
                        "what_prepares_the_move", "same_thing_new_situation"]),
          ("Feel it", ["imagery", "feel_and_groove", "culture_and_meaning", "play_and_variation", "moment_of_presence",
                       "reason_for_the_movement", "character_and_attitude", "watch_the_masters"]),
          ("Stay with it", ["quick_win", "praise_and_expectancy", "normalise_mistakes", "fun_and_energy", "autonomy", "social_connection", "reason_to_return"]),
          ("Fit the person", ["error_correction", "regression", "progression", "body_adaptation", "self_check", "from_what_you_already_do"]),
          ("Be a mentor", ["names_the_feeling", "own_story", "dance_is_for_everyone", "learner_as_dancer", "long_road", "checks_in", "rest_and_kindness"]),
          ("Pass it on", ["teach_back", "method_made_visible"])]
VIEWS = ("front", "back", "mirror", "side", "overhead", "feet_closeup", "split_screen", "picture_in_picture")
ON_SCREEN = ("counts", "step_names", "arrows_or_diagrams", "captions", "timer_or_progress")
EDITING = ("slow_motion", "loop_replay", "freeze_frame", "speed_labels")
ENTRY = ("watch_first", "count_first", "rhythm_first", "feet_first", "feel_first", "story_first")
VOICE = ("warm", "playful", "calm", "energetic", "precise", "humorous", "patient", "direct", "gentle", "passionate")
FEELINGS = ("awkward", "afraid_of_looking_silly", "frustrated", "overwhelmed", "bored", "tired", "self_doubt", "impatient", "proud", "joyful")
TALK_KINDS = ("teacher_talk", "movement_talk")   # what a studied video can be besides a lesson: said, not shown
SCHEMA = 3   # 2 = the mentor block (voice, beliefs, feelings met) and what a lesson meant to learners; 3 = a belief is about dancing and learning, never a step technique.
             # A record older than this is watched once more, in its teacher's turn.
ADAPT_KINDS = {"easier": "regression", "harder": "progression", "slower": "tempo_ramp", "different_body": "body_adaptation",
               "no_partner": "body_adaptation", "small_space": "body_adaptation", "mindset": "normalise_mistakes", "other": None}
TAG_LIST = "\n".join(f"- {k}: {v}" for k, v in PRACTICES.items())
# The mentor look: the moments that decide whether a learner stays, and what a teacher believes, sorted.
MOMENTS = {"opening": "How they open", "before_hard_part": "Before a hard part", "after_mistake": "After a mistake",
           "after_success": "After a success", "check_in": "Checking in", "closing": "How they close"}
HARD_MOMENTS = ("before_hard_part", "after_mistake")   # the moments of a lesson at which a film shows what a teacher does when it is hard (23 December 2026)
FILM_MIN = 3                                           # an answer to a difficulty stands on film when at least three teachers meet it there, as a practice does
ABOUT = {"who_can_dance": "Who can dance", "what_dancing_is_for": "What dancing is for", "how_people_learn": "How people learn", "what_a_teacher_is_for": "What a teacher is for"}
MENTOR_TAGS = [k for name, keys in THEMES if name in ("Stay with it", "Fit the person", "Be a mentor", "Pass it on") for k in keys] + ["recap_and_practice_plan", "moment_of_presence"]

METHOD_SYSTEM = """You are studying HOW an online dance class teaches, for the design of an AI dance teacher. Two sources, kept apart:
(A) the VIDEO: report only what is seen or heard in it. (B) the LEARNER COMMENTS written under it: report only what the comments say.
Output a single JSON object:
{"is_lesson": true|false  (true for a dance lesson, for a talk in which a dance teacher explains how to teach or how to learn dancing, and for a
                           talk or interview in which a movement director or movement coach explains how they bring a performer into a way of moving;
                           false for performances, music videos, trailers and vlogs about something else),
 "kind": "lesson|teacher_talk|movement_talk",
 "teacher_system": "<two or three sentences: what this teacher does, in order, to get a beginner dancing>",
 "signature": "<the one thing this teacher does that most teachers do not; empty if nothing stands out>",
 "screen": {"views": [<any of: """ + ", ".join(VIEWS) + """>], "on_screen": [<any of: """ + ", ".join(ON_SCREEN) + """>], "editing": [<any of: """ + ", ".join(EDITING) + """>]},
 "practices": [{"tag": "<one tag from the list below>", "t": "m:ss", "what": "<what the teacher does (in a talk: what the speaker says a teacher, a coach or a learner should do), at most 25 words; describe, do not transcribe>"}],
 "adaptations": [{"t": "m:ss", "difficulty": "<what a learner may find hard, as the teacher frames it>", "adjustment": "<what the teacher offers instead>",
                  "kind": "<one of: """ + ", ".join(ADAPT_KINDS) + """>"}],
 "entry_points": [<any of: """ + ", ".join(ENTRY) + """>],
 "pace": {"talk_vs_move": "mostly_talk|balanced|mostly_move", "seconds_before_first_movement": <integer or null>, "pieces_taught": <integer or null>},
 "mentor": {"voice": [<any of: """ + ", ".join(VOICE) + """>],
            "beliefs": [{"t": "m:ss", "about": "<one of: """ + ", ".join(ABOUT) + """, a_step_or_technique>", "belief": "<what the teacher says about it, in your own words, at most 25 words>"}],
            "feelings": [{"t": "m:ss", "feeling": "<one of: """ + ", ".join(FEELINGS) + """>", "response": "<what the teacher says or does about that feeling, at most 25 words>"}]},
 "learner_voice": {"struggles": [{"theme": "<what learners say they find hard, at most 12 words>", "tag": "<a tag from the list, or other>", "count": <comments saying it>}],
                   "clicked": [{"theme": "<what learners say made it work for them>", "tag": "<tag or other>", "count": <integer>}],
                   "requests": [{"theme": "<what learners ask the teacher for>", "tag": "<tag or other>", "count": <integer>}],
                   "meant": [{"theme": "<what learners say the lesson meant to them or how it made them feel>", "tag": "<tag or other>", "count": <integer>}]},
 "limits": "<what the video cannot show, or what you could not tell>"}
Tags:
""" + TAG_LIST + """
Rules: at most 12 practices and 6 adaptations, each with a real timestamp from the video; never invent a timestamp.
An adaptation is only what the teacher actually offers ("if this is hard, do this", "you can also"), never your own advice.
The mentor block is about the person teaching: at most 4 beliefs and 6 feelings, each with a real timestamp (a statement about how to do a step is labelled a_step_or_technique). A feeling is listed only
when the teacher names it or plainly speaks to it ("if you feel silly right now, good, so did I"); never guess what learners feel.
learner_voice comes ONLY from the comments: no names, no quotations, themes in your own words; empty lists when the comments
say nothing of the kind or none are supplied. Do not judge how good the teacher is. If is_lesson is false, keep every list empty.
Only the first """ + str(METHOD_SECONDS) + """ seconds of the video are supplied."""

MENTOR_SYSTEM = """You are studying how a dance teacher (or, in a talk about their work, a movement coach who prepares performers) MENTORS in one online lesson or talk, for the design of an AI dance mentor: not which
steps are taught, but how the teacher makes a learner feel able to dance, keeps them going when it is hard, and gives them a reason to come back.
Report only what is seen or heard in the VIDEO. Output a single JSON object:
{"voice": [<up to four of: """ + ", ".join(VOICE) + """>],
 "moments": [{"t": "m:ss", "moment": "<one of: """ + ", ".join(MOMENTS) + """>",
              "says": "<what the teacher says or does for the learner at that moment: a description in the third person that starts with 'The teacher', at most 30 words; never the teacher's own words>",
              "tag": "<the one tag from the list below that it shows, or other>"}],
 "beliefs": [{"t": "m:ss", "about": "<one of: """ + ", ".join(ABOUT) + """, a_step_or_technique>",
              "belief": "<what the teacher says about it, in your own words, at most 25 words>"}],
 "feelings": [{"t": "m:ss", "feeling": "<one of: """ + ", ".join(FEELINGS) + """>", "response": "<what the teacher says or does about that feeling, at most 25 words>"}],
 "what_stays": "<one sentence: how this teacher leaves a learner feeling about themselves as a dancer; empty if you cannot tell>"}
The moments: opening = the first words to the learner, before any step; before_hard_part = what is said just before something difficult;
after_mistake = how an expected or shown mistake is treated; after_success = what is said when a piece has been done; check_in = the teacher
asks how the learner is doing or invites a pause; closing = the last words: what to do next and why to come back.
Tags:
""" + "\n".join(f"- {k}: {PRACTICES[k]}" for k in MENTOR_TAGS) + """
Rules: at most 10 moments, 5 beliefs and 6 feelings, each with a real timestamp from the video; never invent a timestamp, and leave a list
empty when the video shows nothing of the kind. A feeling is listed only when the teacher names it or plainly speaks to it; never guess what
learners feel. Label a statement about how to do a step as a_step_or_technique. Write every says, belief and response in the third person.
Do not judge how good the teacher is.
Only the first """ + str(METHOD_SECONDS) + """ seconds of the video are supplied."""

def _note_question(reader, relevant, instruction, rules):
    """What one subject's sources are asked. The shape of the answer is one, so that every note joins the same way."""
    return ("You are writing a research note for the designers of " + reader + ". Use ONLY the SOURCES given.\n"
            "Output a single JSON object:\n"
            '{"relevant": true|false  (' + relevant + "),\n"
            ' "principle": "<one sentence: what the research says, in plain words>",\n'
            ' "findings": [{"finding": "<one plain sentence>", "quote": "<words copied exactly from the source, 8 to 30 words>", "source": "<that source\'s url, exactly as given>"}],\n'
            ' "for_the_teacher": ["<' + instruction + '>"],\n'
            ' "when_it_does_not_apply": "<limits, populations or disagreement stated in the sources; empty if none>",\n'
            ' "tags": [<up to 3 tags from the list below that the findings bear on>]}\n'
            "Tags:\n" + TAG_LIST + "\n" + rules)

_NOTE_RULES = ("Rules: 2 to 6 findings; every quote is copied character for character from the source it cites; nothing from memory.\n"
               "Most sources study movement learning in general: never write that they studied dance unless the source says so.\n"
               "At most 4 instructions, each one something a teacher can do in a lesson.")
# The open search (a paper nobody chose, found by its citations): is it about our matter at all?
SCIENCE_SYSTEM = _note_question("an AI dance teacher", "false when the sources are not about learning or teaching movement, music, or the wish to keep practising",
                                "one concrete instruction for an online dance teacher that follows from the findings", _NOTE_RULES)
# What a subject's sources are asked, by number, so that a note written under an older question is known for what it is.
# 1 (17 November 2026): the question above for everything. A subject of the list, too, was "relevant" only when its sources were "about
#   learning or teaching movement, music, or the wish to keep practising".
# 2 (17 December 2026): a subject of the list is judged against itself, and a subject about the person is asked its own question, for
#   a figure that is to do a person good. Read by eye that day: of the twelve subjects about the person that the two nights of
#   16 December tried, not one kept a finding. Six of them had four papers each and the model offered no quote at all; among them
#   four papers on recognising a feeling from a voice, for the subject "reading a feeling from a voice". The question asked whether
#   they were about teaching movement. They were not, and they were not meant to be.
QUESTION = 2
TOPIC_SYSTEM = _note_question("an AI dance teacher", "false only when none of the sources says anything about the TOPIC",
                              "one concrete instruction for an online dance teacher that follows from the findings",
                              _NOTE_RULES + "\nThe TOPIC was chosen by the designers: judge the sources against it. A source about something else is left out, and the note stands on the others.")
PERSON_SYSTEM = _note_question(
    "an AI dance friend: a figure that talks with one person, shows and teaches the dances of the world, and has to do that person good and never harm",
    "false only when none of the sources answers any part of the QUESTION",
    "one concrete thing the figure should do, or must never do, with a person, that follows from the findings",
    "Rules: 2 to 6 findings; every quote is copied character for character from the source it cites; nothing from memory.\n"
    "Judge the sources against the QUESTION. A source about something else is left out, and the note stands on the others.\n"
    "A finding says what was found, and with whom and with how many where the source says it. Where the sources disagree, give both sides.\n"
    "A finding against what the designers hope for is wanted as much as one for it.\n"
    "A source marked 'preprint' has not been reviewed by other researchers: when a finding rests on one, say so in when_it_does_not_apply.\n"
    "Never write that a source studied dance unless it says so.\n"
    "At most 4 instructions, each one something the figure can do, or refrain from, in a meeting with a person.")

# key, English Wikipedia title ("" = none), Europe PMC query ("" = none), the practices it bears on
SCIENCE = [
    ("external_focus", "", 'ABSTRACT:"external focus" AND ABSTRACT:"motor learning"', ["imagery"]),
    ("expectancies_and_autonomy", "", 'ABSTRACT:"enhanced expectancies" AND ABSTRACT:"motor learning"', ["praise_and_expectancy", "autonomy"]),
    ("autonomy_support", "Self-determination theory", 'ABSTRACT:"autonomy support" AND ABSTRACT:"motor learning"', ["autonomy"]),
    ("self_efficacy", "Self-efficacy", 'ABSTRACT:"self-efficacy" AND ABSTRACT:"motor skill" AND ABSTRACT:feedback', ["praise_and_expectancy", "normalise_mistakes"]),
    ("early_success", "", 'ABSTRACT:success AND ABSTRACT:expectancies AND ABSTRACT:"motor learning"', ["quick_win", "praise_and_expectancy"]),
    ("enjoyment_and_staying_with_it", "", 'ABSTRACT:enjoyment AND ABSTRACT:adherence AND ABSTRACT:dance', ["fun_and_energy", "reason_to_return"]),
    ("basic_needs", "", 'ABSTRACT:"basic psychological needs" AND ABSTRACT:dance', ["autonomy", "praise_and_expectancy", "social_connection"]),
    ("habit_formation", "Habit", 'ABSTRACT:"habit formation" AND ABSTRACT:"physical activity"', ["reason_to_return", "recap_and_practice_plan"]),
    ("music_and_reward", "", 'ABSTRACT:music AND ABSTRACT:pleasure AND ABSTRACT:dopamine', ["music_early", "fun_and_energy", "quick_win"]),
    ("observational_learning", "Observational learning", 'ABSTRACT:"observational learning" AND ABSTRACT:"motor skill"', ["demo_first", "mirror_view"]),
    ("action_observation_in_dance", "Mirror neuron", 'ABSTRACT:"action observation" AND ABSTRACT:dance', ["demo_first", "mirror_view"]),
    ("chunking", "Chunking (psychology)", 'ABSTRACT:chunking AND ABSTRACT:"motor sequence"', ["chunking", "layering"]),
    ("part_and_whole_practice", "", 'ABSTRACT:"part practice" AND ABSTRACT:motor', ["chunking", "layering", "demo_first"]),
    ("spacing", "Distributed practice", 'ABSTRACT:"distributed practice" AND ABSTRACT:motor', ["recap_and_practice_plan", "repetition"]),
    ("varied_practice", "Varied practice", 'ABSTRACT:"contextual interference" AND ABSTRACT:"motor learning"', ["play_and_variation", "repetition"]),
    ("challenge_point", "Desirable difficulty", 'ABSTRACT:"challenge point" AND ABSTRACT:motor', ["regression", "progression"]),
    ("adaptive_difficulty", "", 'ABSTRACT:adaptive AND ABSTRACT:difficulty AND ABSTRACT:"motor learning"', ["regression", "progression", "autonomy"]),
    ("individual_differences", "", 'ABSTRACT:"individual differences" AND ABSTRACT:"motor learning"', ["regression", "progression", "body_adaptation"]),
    ("errorless_learning", "Errorless learning", 'ABSTRACT:"errorless learning" AND ABSTRACT:motor', ["regression", "normalise_mistakes"]),
    ("feedback", "Knowledge of results", 'ABSTRACT:"augmented feedback" AND ABSTRACT:"motor learning"', ["error_correction", "self_check"]),
    ("self_controlled_practice", "", 'ABSTRACT:"self-controlled" AND ABSTRACT:"motor learning"', ["autonomy", "self_check"]),
    ("video_feedback", "", 'ABSTRACT:"video feedback" AND ABSTRACT:"motor skill"', ["self_check", "split_screen"]),
    ("motor_imagery", "Motor imagery", 'ABSTRACT:"motor imagery" AND ABSTRACT:dance', ["imagery", "recap_and_practice_plan"]),
    ("analogy_learning", "Implicit learning", 'ABSTRACT:"analogy learning" AND ABSTRACT:motor', ["imagery"]),
    ("rhythm_entrainment", "Entrainment (biomusicology)", 'ABSTRACT:"sensorimotor synchronization" AND ABSTRACT:rhythm', ["counts_and_rhythm", "music_early", "feel_and_groove"]),
    ("groove", "", 'ABSTRACT:groove AND ABSTRACT:music AND ABSTRACT:movement', ["music_early", "feel_and_groove"]),
    ("universals_of_music_and_dance", "", 'ABSTRACT:universal AND ABSTRACT:music AND ABSTRACT:dance AND ABSTRACT:societies', ["feel_and_groove", "culture_and_meaning", "counts_and_rhythm"]),
    ("infants_move_to_rhythm", "", 'ABSTRACT:infants AND ABSTRACT:rhythmic AND ABSTRACT:movement AND ABSTRACT:music', ["feel_and_groove", "counts_and_rhythm"]),
    ("speed_and_accuracy", "", 'ABSTRACT:"speed-accuracy" AND ABSTRACT:"motor learning"', ["tempo_ramp"]),
    ("cognitive_load", "Cognitive load", 'ABSTRACT:"cognitive load" AND ABSTRACT:"motor learning"', ["chunking", "on_screen_counts", "split_screen"]),
    ("words_and_pictures", "Dual-coding theory", 'ABSTRACT:"multimedia learning" AND ABSTRACT:"motor skill"', ["on_screen_counts", "split_screen"]),
    ("mirrors_in_dance", "", 'ABSTRACT:mirror AND ABSTRACT:dance AND ABSTRACT:learning', ["mirror_view", "self_check"]),
    ("online_dance_learning", "", 'ABSTRACT:online AND ABSTRACT:dance AND ABSTRACT:teaching', ["split_screen", "mirror_view", "social_connection"]),
    ("dance_pedagogy", "Dance education", 'ABSTRACT:"dance education" AND ABSTRACT:pedagogy', ["culture_and_meaning", "play_and_variation"]),
    ("beginners", "", 'ABSTRACT:novice AND ABSTRACT:dance AND ABSTRACT:learning', ["quick_win", "chunking"]),
    ("scaffolding", "Instructional scaffolding", 'ABSTRACT:scaffolding AND ABSTRACT:"motor skill"', ["regression", "progression", "layering"]),
    ("zone_of_proximal_development", "Zone of proximal development", "", ["regression", "progression"]),
    ("mastery_learning", "Mastery learning", "", ["repetition", "progression"]),
    ("growth_mindset", "Mindset", 'ABSTRACT:"growth mindset" AND ABSTRACT:sport', ["normalise_mistakes", "praise_and_expectancy"]),
    ("flow", "Flow (psychology)", 'ABSTRACT:flow AND ABSTRACT:dance AND ABSTRACT:experience', ["feel_and_groove", "progression"]),
    ("play", "Play (activity)", 'ABSTRACT:playfulness AND ABSTRACT:adults AND ABSTRACT:learning', ["fun_and_energy", "play_and_variation"]),
    ("overlearning", "Overlearning", "", ["repetition"]),
    ("retrieval_practice", "Testing effect", "", ["self_check", "recap_and_practice_plan"]),
    ("moving_together", "Social learning theory", 'ABSTRACT:dance AND ABSTRACT:synchrony AND ABSTRACT:"social bonding"', ["social_connection"]),
    ("older_learners", "", 'ABSTRACT:dance AND ABSTRACT:"older adults" AND ABSTRACT:balance AND ABSTRACT:intervention', ["body_adaptation"]),
    ("children", "", 'ABSTRACT:dance AND ABSTRACT:children AND ABSTRACT:"motor skill"', ["body_adaptation", "play_and_variation"]),
    ("dance_across_life", "Dance and health", 'ABSTRACT:dance AND ABSTRACT:lifespan', ["body_adaptation", "reason_to_return"]),
    ("embodied_cognition", "Embodied cognition", "", ["feel_and_groove", "culture_and_meaning"]),
    ("gamification", "Gamification of learning", 'ABSTRACT:gamification AND ABSTRACT:"physical activity" AND ABSTRACT:motivation', ["social_connection", "reason_to_return"]),
    # the mentor: the relationship, the voice, how feelings are met, how a tutor adapts to one person over time
    ("coach_and_learner_relationship", "", 'ABSTRACT:"coach-athlete relationship" AND ABSTRACT:motivation', ["checks_in", "own_story", "social_connection"]),
    ("working_alliance", "Therapeutic relationship", 'ABSTRACT:"working alliance" AND ABSTRACT:coaching', ["checks_in", "names_the_feeling"]),
    ("teacher_enthusiasm", "", 'ABSTRACT:"teacher enthusiasm" AND ABSTRACT:motivation', ["fun_and_energy"]),
    ("need_supportive_teaching", "", 'ABSTRACT:"need-supportive" AND ABSTRACT:"physical education"', ["autonomy", "learner_as_dancer", "checks_in"]),
    ("teacher_expectations", "Pygmalion effect", 'ABSTRACT:"teacher expectations" AND ABSTRACT:achievement', ["learner_as_dancer", "praise_and_expectancy"]),
    ("self_compassion", "Self-compassion", 'ABSTRACT:"self-compassion" AND ABSTRACT:exercise', ["rest_and_kindness", "normalise_mistakes"]),
    ("embarrassment_and_body_image", "", 'ABSTRACT:dance AND ABSTRACT:"body image" AND ABSTRACT:adults', ["names_the_feeling", "dance_is_for_everyone"]),
    ("anxiety_and_confidence", "Stage fright", 'ABSTRACT:dance AND ABSTRACT:anxiety AND ABSTRACT:"self-confidence"', ["names_the_feeling", "rest_and_kindness"]),
    ("emotion_and_learning", "", 'ABSTRACT:emotions AND ABSTRACT:"motor learning" AND ABSTRACT:performance', ["names_the_feeling", "fun_and_energy"]),
    ("identity_and_staying", "", 'ABSTRACT:"exercise identity" AND ABSTRACT:adherence', ["learner_as_dancer", "reason_to_return"]),
    ("human_tutoring", "Bloom's 2 sigma problem", 'ABSTRACT:"human tutoring" AND ABSTRACT:"intelligent tutoring systems"', ["checks_in", "regression", "progression"]),
    ("adaptive_tutors", "Intelligent tutoring system", 'ABSTRACT:"intelligent tutoring" AND ABSTRACT:adaptive AND ABSTRACT:learning', ["checks_in", "regression", "progression"]),
    ("virtual_coaches", "", 'ABSTRACT:"conversational agent" AND ABSTRACT:"physical activity" AND ABSTRACT:coaching', ["checks_in", "reason_to_return"]),
    ("mentoring", "Mentorship", 'ABSTRACT:mentoring AND ABSTRACT:"self-efficacy" AND ABSTRACT:learning', ["own_story", "long_road"]),
    ("deliberate_practice", "Practice (learning method)", 'ABSTRACT:"deliberate practice" AND ABSTRACT:expertise', ["long_road", "repetition"]),
    ("adult_learners", "Andragogy", 'ABSTRACT:"adult learners" AND ABSTRACT:motivation AND ABSTRACT:"physical activity"', ["long_road", "autonomy"]),
    ("dance_for_everyone", "", 'ABSTRACT:dance AND ABSTRACT:inclusive AND ABSTRACT:disability', ["dance_is_for_everyone", "body_adaptation"]),
    # owner, 21 November 2026: ease and openness; an experience that inspires; learning joined with movement, knowledge and other people;
    # and people who learn to teach, and take the foundations of mentoring into life
    ("psychological_safety", "Psychological safety", 'ABSTRACT:"psychological safety" AND ABSTRACT:learning', ["normalise_mistakes", "names_the_feeling"]),
    ("learning_climate", "", 'ABSTRACT:"motivational climate" AND ABSTRACT:dance', ["normalise_mistakes", "praise_and_expectancy", "fun_and_energy"]),
    ("mindful_movement", "Mindfulness", 'ABSTRACT:mindfulness AND (ABSTRACT:"motor learning" OR ABSTRACT:"motor skill" OR ABSTRACT:"motor performance")', ["moment_of_presence", "checks_in"]),
    ("awe_and_transcendence", "Awe", 'ABSTRACT:awe AND ABSTRACT:"self-transcendence"', ["moment_of_presence", "culture_and_meaning"]),
    ("spirituality_and_dance", "", 'ABSTRACT:dance AND (ABSTRACT:spirituality OR ABSTRACT:spiritual OR ABSTRACT:transcendence)', ["moment_of_presence", "culture_and_meaning"]),
    ("ritual_and_belonging", "Collective effervescence", 'ABSTRACT:synchrony AND (ABSTRACT:"social bonding" OR ABSTRACT:cooperation OR ABSTRACT:affiliation)', ["social_connection", "moment_of_presence"]),
    ("meaning_and_staying", "", 'ABSTRACT:"meaning in life" AND ABSTRACT:"physical activity"', ["culture_and_meaning", "reason_to_return"]),
    ("embodied_learning", "Kinesthetic learning", 'ABSTRACT:"embodied learning" AND ABSTRACT:education', ["culture_and_meaning", "feel_and_groove"]),
    ("learning_by_teaching", "Learning by teaching", 'ABSTRACT:"learning by teaching"', ["teach_back"]),
    ("peer_teaching", "Peer learning", 'ABSTRACT:"peer teaching" AND ABSTRACT:"physical education"', ["teach_back", "social_connection"]),
    ("peer_tutoring_of_movement", "Reciprocal teaching", 'ABSTRACT:"peer tutoring" AND ABSTRACT:"physical education"', ["teach_back", "error_correction"]),
    ("peer_mentoring", "Peer mentoring", 'ABSTRACT:"peer mentoring" AND ABSTRACT:"self-efficacy"', ["teach_back", "own_story"]),
    ("life_skills_that_transfer", "", 'ABSTRACT:"life skills" AND ABSTRACT:transfer AND ABSTRACT:sport', ["method_made_visible", "long_road"]),
    ("how_teachers_learn_to_teach", "", 'ABSTRACT:"dance teachers" AND (ABSTRACT:teaching OR ABSTRACT:pedagogy OR ABSTRACT:education)', ["method_made_visible"]),
    # The owner's direction of 30 November 2026 (PRODUCT_VISION.md): how a person with no dance training is brought into another
    # body's way of moving, and into the spirit of a dance: the craft of movement directors, and what research says under it.
    ("movement_direction", "Movement director", '(ABSTRACT:"actor training" OR ABSTRACT:"acting students" OR ABSTRACT:"theatre training" OR ABSTRACT:"drama students") AND (ABSTRACT:movement OR ABSTRACT:body OR ABSTRACT:embodiment)', ["character_and_attitude", "reason_for_the_movement"]),
    ("laban_movement_analysis", "Laban movement analysis", 'ABSTRACT:"Laban Movement Analysis"', ["reason_for_the_movement", "imagery"]),
    ("embodying_a_character", "Stanislavski's system", 'ABSTRACT:actors AND (ABSTRACT:embodiment OR ABSTRACT:embodied) AND (ABSTRACT:character OR ABSTRACT:acting OR ABSTRACT:role)', ["character_and_attitude", "imagery"]),
    ("imitation_of_a_person", "Imitation", 'ABSTRACT:imitation AND (ABSTRACT:"motor learning" OR ABSTRACT:movement) AND (ABSTRACT:goal OR ABSTRACT:intention OR ABSTRACT:style)', ["watch_the_masters", "demo_first"]),
    ("recognising_a_mover", "Biological motion", 'ABSTRACT:"biological motion" AND (ABSTRACT:identity OR ABSTRACT:"person recognition" OR ABSTRACT:individual)', ["watch_the_masters", "learner_as_dancer"]),
    ("kinesthetic_empathy", "Mirroring", 'ABSTRACT:"kinesthetic empathy" OR ABSTRACT:"kinaesthetic empathy"', ["watch_the_masters", "social_connection"]),
    ("emotion_in_the_body", "Body language", 'ABSTRACT:"body movement" AND ABSTRACT:emotion AND (ABSTRACT:expression OR ABSTRACT:recognition)', ["character_and_attitude", "feel_and_groove"]),
    ("somatic_practice", "Somatics", 'ABSTRACT:somatic AND ABSTRACT:dance AND (ABSTRACT:education OR ABSTRACT:training OR ABSTRACT:practice)', ["checks_in", "feel_and_groove"]),
    ("non_dancers_learning_to_move", "", 'ABSTRACT:"non-dancers" AND (ABSTRACT:learning OR ABSTRACT:training OR ABSTRACT:movement)', ["dance_is_for_everyone", "body_adaptation"]),
    # the room, the floor, the clothes and the task shape how a body moves (a band that began in tiny venues and in suits moves little);
    # in motor learning this is the constraints-led approach: design the conditions and let the movement come, instead of prescribing its shape
    ("conditions_shape_movement", "Affordance", 'ABSTRACT:"constraints-led" AND (ABSTRACT:skill OR ABSTRACT:movement OR ABSTRACT:coaching)',
     ["reason_for_the_movement", "from_what_you_already_do", "same_thing_new_situation"]),
    # The owner's direction of 7 December 2026 (PRODUCT_VISION.md; MUSIC_STRATEGY.md): music as a teaching instrument. Music made
    # for a lesson: slower first, the count heard, room for the mentor to speak and sing the steps over it. What research says under
    # it. Each search was asked of the paper database that day and its first answers read (hits: 147, 104, 77, 40, 7, 4, 42, 27).
    # Left out: speech over music (its papers were on hearing loss), learning in the mother tongue (no paper), words called on the beat (no answer in a minute).
    ("auditory_cueing_of_movement", "", 'ABSTRACT:"auditory cueing" AND (ABSTRACT:movement OR ABSTRACT:gait OR ABSTRACT:"motor learning")', ["counts_and_rhythm", "music_early"]),
    ("finding_the_beat", "Beat (music)", 'ABSTRACT:"beat perception" AND (ABSTRACT:synchronization OR ABSTRACT:movement OR ABSTRACT:training)', ["counts_and_rhythm", "feel_and_groove"]),
    ("movement_sonification", "Sonification", 'ABSTRACT:sonification AND (ABSTRACT:"motor learning" OR ABSTRACT:movement)', ["counts_and_rhythm", "self_check"]),
    ("singing_while_moving", "Singing game", 'ABSTRACT:singing AND ABSTRACT:movement AND (ABSTRACT:learning OR ABSTRACT:children OR ABSTRACT:memory)', ["counts_and_rhythm", "play_and_variation"]),
    ("slowed_music_for_learning", "", 'ABSTRACT:tempo AND (ABSTRACT:"motor learning" OR ABSTRACT:"skill acquisition") AND (ABSTRACT:music OR ABSTRACT:metronome)', ["tempo_ramp", "counts_and_rhythm"]),
    ("music_made_for_exercise", "", 'ABSTRACT:music AND ABSTRACT:tempo AND ABSTRACT:exercise AND (ABSTRACT:synchronous OR ABSTRACT:synchronization)', ["music_early", "fun_and_energy"]),
    ("familiar_music_and_movement", "", 'ABSTRACT:familiar AND ABSTRACT:music AND (ABSTRACT:"motor learning" OR ABSTRACT:movement OR ABSTRACT:exercise)', ["music_early", "feel_and_groove"]),
    ("dance_and_its_music_together", "", 'ABSTRACT:dance AND ABSTRACT:music AND (ABSTRACT:teaching OR ABSTRACT:pedagogy OR ABSTRACT:instruction)', ["music_early", "counts_and_rhythm"]),
    # The same direction, the same evening: the two properties the first searches left without a source (room for a voice; the
    # learner's own language). Their sources are of another kind: the crafts that have always put a voice over dance music, and
    # what is known of a voice heard over sound and of words fitted to a beat. Each article was asked of Wikipedia that day as
    # this stage asks it (its length in characters follows the line); each search was asked of the paper database and its first
    # answers read (papers). A search that did not answer in a minute, or whose most cited answers were on something else, was
    # left out and its article stands alone: learning in the first language and singing together (no answer), the rhythm of a
    # language (25 papers, the most cited on dyslexia), spoken rhythm syllables (13, on breathing and animals), a word called
    # ahead of the move (4, on exercise for patients).
    ("the_caller", "Caller (dancing)", "", ["counts_and_rhythm", "music_early"]),                                                     # 10,789
    ("hearing_a_voice_over_music", "Auditory masking", 'ABSTRACT:"background music" AND (ABSTRACT:lyrics OR ABSTRACT:instrumental OR ABSTRACT:vocal) AND (ABSTRACT:comprehension OR ABSTRACT:learning OR ABSTRACT:memory)',
     ["music_early", "counts_and_rhythm"]),                                                                                              # 14,736; 19 papers
    ("words_set_to_a_tune", "Prosody (music)", '(ABSTRACT:"text setting" OR ABSTRACT:textsetting OR (ABSTRACT:lyrics AND ABSTRACT:stress AND ABSTRACT:meter)) AND ABSTRACT:music', ["counts_and_rhythm"]),   # 4,738; 3 papers
    ("spoken_rhythm_syllables", "Konnakol", "", ["counts_and_rhythm", "culture_and_meaning"]),                                         # 4,884
    ("counting_aloud", "Counting (music)", "", ["counts_and_rhythm", "chunking"]),                                                     # 11,359
    ("rhythm_of_a_language", "Isochrony", "", ["counts_and_rhythm", "culture_and_meaning"]),                                           # 9,775
    ("learning_in_the_first_language", "Medium of instruction", "", ["from_what_you_already_do", "dance_is_for_everyone"]),            # 18,318
    ("mouth_music_for_dancing", "Puirt à beul", "", ["counts_and_rhythm", "culture_and_meaning"]),                                     # 4,087
    ("songs_that_time_the_work", "Work song", "", ["counts_and_rhythm", "social_connection"]),                                         # 17,401
    ("call_and_response", "Call and response (music)", "", ["counts_and_rhythm", "social_connection", "play_and_variation"]),          # 11,011
    ("music_with_a_part_left_out", "Backing track", "", ["music_early", "layering"]),                                                  # 6,940
    ("music_taught_through_movement", "Dalcroze eurhythmics", 'ABSTRACT:Dalcroze OR ABSTRACT:eurhythmics', ["counts_and_rhythm", "music_early", "feel_and_groove"]),   # 10,888; 14 papers
    ("saying_the_cue_oneself", "", 'ABSTRACT:"self-talk" AND (ABSTRACT:"motor" OR ABSTRACT:sport) AND (ABSTRACT:instructional OR ABSTRACT:performance)', ["counts_and_rhythm", "self_check"]),   # 53 papers
    ("the_musical_phrase", "Phrase (music)", "", ["counts_and_rhythm", "chunking"]),                                                   # 4,858
]
MOVEMENT_TOPICS = ("movement_direction", "laban_movement_analysis", "embodying_a_character", "imitation_of_a_person", "recognising_a_mover", "kinesthetic_empathy",
                   "emotion_in_the_body", "somatic_practice", "non_dancers_learning_to_move", "conditions_shape_movement")
MUSIC_TOPICS = ("auditory_cueing_of_movement", "finding_the_beat", "movement_sonification", "singing_while_moving", "slowed_music_for_learning", "music_made_for_exercise",
                "familiar_music_and_movement", "dance_and_its_music_together")
VOICE_TOPICS = ("the_caller", "hearing_a_voice_over_music", "words_set_to_a_tune", "spoken_rhythm_syllables", "counting_aloud", "rhythm_of_a_language", "learning_in_the_first_language",
                "mouth_music_for_dancing", "songs_that_time_the_work", "call_and_response", "music_with_a_part_left_out", "music_taught_through_movement", "saying_the_cue_oneself", "the_musical_phrase")
# The open search: one of these a night, in turn; the most cited papers not yet read get a note each. It never ends.
PAPER_QUERIES = [
    'ABSTRACT:dance AND ABSTRACT:teaching AND ABSTRACT:learning', 'ABSTRACT:dance AND ABSTRACT:"motor learning"', 'ABSTRACT:dance AND ABSTRACT:motivation AND ABSTRACT:enjoyment',
    'ABSTRACT:dance AND ABSTRACT:adherence', 'ABSTRACT:dance AND ABSTRACT:beginners', 'ABSTRACT:dance AND ABSTRACT:feedback AND ABSTRACT:learning', 'ABSTRACT:dance AND ABSTRACT:imagery',
    'ABSTRACT:dance AND ABSTRACT:rhythm AND ABSTRACT:synchronization', 'ABSTRACT:dance AND ABSTRACT:"older adults" AND ABSTRACT:cognition', 'ABSTRACT:dance AND ABSTRACT:children AND ABSTRACT:learning',
    'ABSTRACT:dance AND ABSTRACT:"virtual reality" AND ABSTRACT:learning', 'ABSTRACT:dance AND ABSTRACT:"augmented reality"', 'ABSTRACT:dance AND ABSTRACT:online AND ABSTRACT:learning',
    'ABSTRACT:dance AND ABSTRACT:video AND ABSTRACT:instruction', 'ABSTRACT:dance AND ABSTRACT:"self-efficacy"', 'ABSTRACT:dance AND ABSTRACT:creativity AND ABSTRACT:improvisation',
    'ABSTRACT:dance AND ABSTRACT:wellbeing AND ABSTRACT:intervention', 'ABSTRACT:dance AND ABSTRACT:expertise AND ABSTRACT:observation', 'ABSTRACT:music AND ABSTRACT:movement AND ABSTRACT:pleasure',
    'ABSTRACT:"motor learning" AND ABSTRACT:motivation AND ABSTRACT:autonomy', 'ABSTRACT:"skill acquisition" AND ABSTRACT:"augmented feedback"', 'ABSTRACT:dance AND ABSTRACT:"cross-cultural"',
    'ABSTRACT:exergame AND ABSTRACT:dance', 'ABSTRACT:dance AND ABSTRACT:pedagogy AND ABSTRACT:inclusive', 'ABSTRACT:dance AND ABSTRACT:memory AND ABSTRACT:choreography',
    'ABSTRACT:dance AND ABSTRACT:partner AND ABSTRACT:coordination', 'ABSTRACT:dance AND ABSTRACT:anxiety AND ABSTRACT:confidence', 'ABSTRACT:dance AND ABSTRACT:"social bonding"',
    # the mentor
    'ABSTRACT:"coach-athlete relationship"', 'ABSTRACT:"teacher enthusiasm"', 'ABSTRACT:"need-supportive teaching"', 'ABSTRACT:"autonomy-supportive" AND ABSTRACT:coaching',
    'ABSTRACT:"virtual coach" AND ABSTRACT:"physical activity"', 'ABSTRACT:"intelligent tutoring systems" AND ABSTRACT:motor', 'ABSTRACT:dance AND ABSTRACT:"body image"',
    'ABSTRACT:dance AND ABSTRACT:teacher AND ABSTRACT:relationship', 'ABSTRACT:dance AND ABSTRACT:lifelong', 'ABSTRACT:"motor learning" AND ABSTRACT:emotion',
    'ABSTRACT:mentoring AND ABSTRACT:motivation AND ABSTRACT:"skill"', 'ABSTRACT:"self-compassion" AND ABSTRACT:"physical activity"',
]
# The owner's direction of 21 November 2026 (PRODUCT_VISION.md, points 8 and 9): ease and openness, an experience that inspires,
# and learners who learn to teach. What follows is read FIRST, ahead of everything that was already waiting, one strand after
# another each night; when it has been read once it takes its ordinary turn with the rest.
FIRST_QUERIES = [
    'ABSTRACT:"psychological safety" AND ABSTRACT:students', 'ABSTRACT:"learning by teaching"', 'ABSTRACT:dance AND (ABSTRACT:spirituality OR ABSTRACT:spiritual)',
    'ABSTRACT:dance AND ABSTRACT:mindfulness', 'ABSTRACT:"peer teaching" AND ABSTRACT:motor', 'ABSTRACT:dance AND ABSTRACT:meaning AND ABSTRACT:experience',
    'ABSTRACT:dance AND ABSTRACT:community AND ABSTRACT:belonging', 'ABSTRACT:"peer mentoring" AND ABSTRACT:youth', 'ABSTRACT:dance AND ABSTRACT:transcendence',
    'ABSTRACT:"life skills" AND ABSTRACT:sport AND ABSTRACT:transfer',
]
# The owner's direction of 30 November 2026: the same way, after those. A search already asked is not asked again as "first"
# (the count of first searches done is kept in the state), so these are the next eight nights' open searches.
FIRST_QUERIES += [
    'ABSTRACT:actors AND ABSTRACT:movement AND ABSTRACT:training', 'ABSTRACT:Laban AND ABSTRACT:movement', 'ABSTRACT:dance AND ABSTRACT:embodiment AND ABSTRACT:identity',
    'ABSTRACT:dance AND ABSTRACT:"non-dancers"', 'ABSTRACT:imitation AND ABSTRACT:dance', 'ABSTRACT:dance AND ABSTRACT:expressiveness',
    'ABSTRACT:"movement quality" AND ABSTRACT:dance', 'ABSTRACT:dance AND ABSTRACT:empathy',
]
# The owner's direction of 16 December 2026 (LEDGER.md, "What this is for"). "How BDF will come to know its client: it is quite
# clear that this is research that has to be done, and it includes the kinds of AI that learn people from their reactions and
# micro-reactions"; "the science of how to make an interaction with human beings is something that will only develop, and
# research has to be made around it all the time". And what stands behind the purpose he named that day: what a machine with a
# human face does to a person, what dancing does to a person, how a person who does not move takes a first step. He is not to
# be taken at his word only (7 December): each of his claims is a subject here. Read FIRST, after the strands before it.
PERSON_SCIENCE = [
    # how BDF comes to know the person in front of it
    ("finding_what_a_person_likes_by_showing", "Preference elicitation", '(ABSTRACT:"preference elicitation" OR ABSTRACT:"conversational recommender") AND (ABSTRACT:users OR ABSTRACT:user)', ["autonomy", "demo_first"]),
    ("signs_of_interest_in_a_person", "Nonverbal communication", '(ABSTRACT:engagement OR ABSTRACT:interest) AND (ABSTRACT:"automatic detection" OR ABSTRACT:"automatic recognition" OR ABSTRACT:multimodal) AND (ABSTRACT:gaze OR ABSTRACT:posture OR ABSTRACT:"body movement" OR ABSTRACT:prosody)', ["checks_in"]),
    ("reading_a_feeling_from_a_face", "Emotion recognition", 'ABSTRACT:"facial expressions" AND ABSTRACT:emotion AND (ABSTRACT:infer OR ABSTRACT:validity OR ABSTRACT:reliability) AND ABSTRACT:context', ["names_the_feeling"]),
    ("the_smallest_reactions", "Microexpression", 'ABSTRACT:"micro-expression" OR ABSTRACT:microexpression OR ABSTRACT:"micro-expressions"', ["names_the_feeling"]),
    ("reading_a_feeling_from_a_voice", "", 'ABSTRACT:"speech emotion recognition" AND (ABSTRACT:"in the wild" OR ABSTRACT:generalization OR ABSTRACT:"cross-corpus")', ["names_the_feeling"]),
    ("rapport_with_a_figure_on_a_screen", "Embodied agent", '(ABSTRACT:"virtual human" OR ABSTRACT:"embodied conversational agent" OR ABSTRACT:"virtual agent") AND (ABSTRACT:rapport OR ABSTRACT:"working alliance" OR ABSTRACT:trust)', ["checks_in", "social_connection"]),
    ("how_a_figure_moves_when_it_talks", "", '(ABSTRACT:"virtual agent" OR ABSTRACT:"embodied agent" OR ABSTRACT:avatar) AND (ABSTRACT:gesture OR ABSTRACT:gaze OR ABSTRACT:backchannel OR ABSTRACT:mimicry) AND ABSTRACT:conversation', ["mirror_view"]),
    ("a_figure_almost_human", "Uncanny valley", 'ABSTRACT:"uncanny valley"', ["character_and_attitude"]),
    # a machine with a human face: what it does to a person
    ("machines_that_befriend_and_loneliness", "Artificial human companion", '(ABSTRACT:"AI companion" OR ABSTRACT:"companion chatbot" OR ABSTRACT:"social chatbot" OR ABSTRACT:Replika) AND (ABSTRACT:loneliness OR ABSTRACT:"well-being" OR ABSTRACT:wellbeing)', ["social_connection"]),
    ("dependence_on_a_machine_that_talks", "ELIZA effect", '(ABSTRACT:chatbot OR ABSTRACT:"conversational agent" OR ABSTRACT:"conversational AI") AND (ABSTRACT:"emotional dependence" OR ABSTRACT:"problematic use" OR ABSTRACT:attachment OR ABSTRACT:overreliance)', ["autonomy"]),
    ("bonds_with_one_side_only", "Parasocial interaction", 'ABSTRACT:parasocial AND (ABSTRACT:"well-being" OR ABSTRACT:loneliness)', ["social_connection"]),
    ("answering_to_another_person", "Köhler effect", '(ABSTRACT:accountability OR ABSTRACT:"exercise partner" OR ABSTRACT:"social support") AND ABSTRACT:exercise AND ABSTRACT:adherence', ["social_connection", "reason_to_return"]),
    # what dancing does to a person: each of his claims
    ("dancing_together_and_pain", "", 'ABSTRACT:dance AND (ABSTRACT:"pain threshold" OR ABSTRACT:"pain tolerance" OR ABSTRACT:endorphin) AND (ABSTRACT:synchrony OR ABSTRACT:bonding OR ABSTRACT:pain)', ["social_connection", "fun_and_energy"]),
    ("dance_and_troubles_of_the_mind", "Dance therapy", 'ABSTRACT:dance AND (ABSTRACT:depression OR ABSTRACT:anxiety) AND (ABSTRACT:"meta-analysis" OR ABSTRACT:"systematic review")', ["rest_and_kindness"]),
    ("dance_and_sleep", "", 'ABSTRACT:dance AND ABSTRACT:"sleep quality"', ["rest_and_kindness"]),
    ("dance_and_how_a_person_sees_themselves", "Body image", 'ABSTRACT:dance AND (ABSTRACT:"body image" OR ABSTRACT:"self-esteem") AND (ABSTRACT:intervention OR ABSTRACT:programme OR ABSTRACT:program)', ["learner_as_dancer"]),
    ("what_keeps_people_from_dancing", "", 'ABSTRACT:dancing AND (ABSTRACT:barriers OR ABSTRACT:"self-conscious" OR ABSTRACT:embarrassment OR ABSTRACT:alcohol) AND ABSTRACT:adults', ["dance_is_for_everyone", "normalise_mistakes"]),
    # the first step of a person who does not move
    ("a_first_step_for_a_person_who_does_not_move", "Sedentary lifestyle", '(ABSTRACT:sedentary OR ABSTRACT:"physically inactive") AND ABSTRACT:adults AND ABSTRACT:"physical activity" AND (ABSTRACT:"light-intensity" OR ABSTRACT:"small changes" OR ABSTRACT:"brief bouts" OR ABSTRACT:"exercise snacks")', ["quick_win", "regression"]),
    ("moving_in_a_heavy_body", "Social stigma of obesity", 'ABSTRACT:obesity AND ABSTRACT:"physical activity" AND (ABSTRACT:"weight stigma" OR ABSTRACT:enjoyment OR ABSTRACT:barriers) AND ABSTRACT:adults', ["body_adaptation", "dance_is_for_everyone"]),
    ("speaking_without_pressure", "Motivational interviewing", 'ABSTRACT:"motivational interviewing" AND ABSTRACT:"physical activity"', ["autonomy", "rest_and_kindness"]),
    ("one_habit_opens_the_door_to_others", "", 'ABSTRACT:"physical activity" AND (ABSTRACT:spillover OR ABSTRACT:"gateway behavior" OR ABSTRACT:"multiple health behavior change" OR ABSTRACT:"transfer effects")', ["reason_to_return", "long_road"]),
    # The same day, 12:52: "the same process also develops their muscles, their neurology, makes positive moods, and in the end a feeling of
    # community and of sharing with other people"; the product as "a layer" that keeps the harmful effects of AI from a person, through something
    # that "creates a longing to come back". Each link is a claim, and a longing to come back has to be told from being held.
    ("dance_and_the_muscles", "", 'ABSTRACT:dance AND (ABSTRACT:"muscle strength" OR ABSTRACT:balance OR ABSTRACT:"physical function" OR ABSTRACT:falls) AND (ABSTRACT:"meta-analysis" OR ABSTRACT:"systematic review")', ["body_adaptation", "progression"]),
    ("dance_and_the_brain", "Neuroplasticity", 'ABSTRACT:dance AND (ABSTRACT:neuroplasticity OR ABSTRACT:hippocampus OR ABSTRACT:"brain volume" OR ABSTRACT:"cognitive function" OR ABSTRACT:"executive function") AND (ABSTRACT:randomized OR ABSTRACT:randomised OR ABSTRACT:"meta-analysis")', ["chunking", "long_road"]),
    ("dance_and_good_mood", "", 'ABSTRACT:dance AND (ABSTRACT:"positive affect" OR ABSTRACT:mood OR ABSTRACT:vitality) AND (ABSTRACT:"single session" OR ABSTRACT:acute OR ABSTRACT:"after dancing" OR ABSTRACT:"pre-post")', ["fun_and_energy", "names_the_feeling"]),
    ("dancing_and_feeling_less_alone", "Loneliness", 'ABSTRACT:dance AND (ABSTRACT:loneliness OR ABSTRACT:"social connectedness" OR ABSTRACT:"social isolation" OR ABSTRACT:belonging) AND (ABSTRACT:intervention OR ABSTRACT:programme OR ABSTRACT:program OR ABSTRACT:class)', ["social_connection"]),
    ("moving_in_place_of_a_screen_that_holds", "Problematic smartphone use", '(ABSTRACT:exercise OR ABSTRACT:"physical activity") AND (ABSTRACT:"smartphone addiction" OR ABSTRACT:"mobile phone addiction" OR ABSTRACT:"internet addiction" OR ABSTRACT:"problematic smartphone use" OR ABSTRACT:"gaming disorder") AND (ABSTRACT:randomized OR ABSTRACT:randomised OR ABSTRACT:"meta-analysis")', ["reason_to_return", "autonomy"]),
    ("a_passion_that_is_good_and_one_that_holds", "", '(ABSTRACT:"harmonious passion" OR ABSTRACT:"obsessive passion") AND (ABSTRACT:dance OR ABSTRACT:exercise OR ABSTRACT:sport OR ABSTRACT:"well-being")', ["reason_to_return", "rest_and_kindness"]),
    ("when_moving_itself_becomes_a_compulsion", "Exercise addiction", '(ABSTRACT:"exercise addiction" OR ABSTRACT:"exercise dependence" OR ABSTRACT:"compulsive exercise") AND (ABSTRACT:prevalence OR ABSTRACT:"risk factors" OR ABSTRACT:review)', ["rest_and_kindness", "checks_in"]),
    # "how an interaction is begun, how it is kept moving ... natural behaviour, making a natural contact with an AI"
    ("how_a_talk_with_a_machine_is_begun", "", '(ABSTRACT:"conversational agent" OR ABSTRACT:chatbot OR ABSTRACT:"virtual agent" OR ABSTRACT:"voice assistant") AND (ABSTRACT:"first impression" OR ABSTRACT:greeting OR ABSTRACT:"small talk" OR ABSTRACT:onboarding)', ["checks_in", "quick_win"]),
    ("a_machine_that_speaks_first", "", '(ABSTRACT:"conversational agent" OR ABSTRACT:chatbot OR ABSTRACT:"voice assistant" OR ABSTRACT:"virtual agent" OR ABSTRACT:robot) AND (ABSTRACT:proactive OR ABSTRACT:proactivity OR ABSTRACT:"mixed-initiative")', ["autonomy", "checks_in"]),
    ("taking_turns_with_a_machine", "Turn-taking", '(ABSTRACT:"turn-taking" OR ABSTRACT:backchannel OR ABSTRACT:"barge-in") AND (ABSTRACT:"spoken dialogue" OR ABSTRACT:"conversational agent" OR ABSTRACT:"voice assistant" OR ABSTRACT:"human-robot")', ["checks_in", "moment_of_presence"]),
    ("a_figure_that_stays_with_a_person_for_months", "", '(ABSTRACT:"relational agent" OR ABSTRACT:"virtual coach" OR ABSTRACT:"embodied conversational agent" OR ABSTRACT:"conversational agent") AND (ABSTRACT:"physical activity" OR ABSTRACT:exercise) AND (ABSTRACT:adherence OR ABSTRACT:"long-term" OR ABSTRACT:retention)', ["reason_to_return", "long_road", "checks_in"]),
]
# The order they are read in, three a night (16 December 2026, 12:52). After the three the first night read: what a machine that talks does to a
# person and what tells a longing to come back from being held ("a human AI that has no ability to harm: the most important thing in this product",
# and the part of the product on which nothing stands); then how a talk is begun and kept; then what dancing does; then the first step.
PERSON_READ_IN = (
    "finding_what_a_person_likes_by_showing", "signs_of_interest_in_a_person", "reading_a_feeling_from_a_face",
    "machines_that_befriend_and_loneliness", "dependence_on_a_machine_that_talks", "moving_in_place_of_a_screen_that_holds", "a_passion_that_is_good_and_one_that_holds",
    "when_moving_itself_becomes_a_compulsion", "bonds_with_one_side_only", "answering_to_another_person",
    "how_a_talk_with_a_machine_is_begun", "a_machine_that_speaks_first", "taking_turns_with_a_machine", "a_figure_that_stays_with_a_person_for_months", "rapport_with_a_figure_on_a_screen",
    "how_a_figure_moves_when_it_talks", "a_figure_almost_human", "the_smallest_reactions", "reading_a_feeling_from_a_voice",
    "dancing_together_and_pain", "dance_and_troubles_of_the_mind", "dance_and_sleep", "dance_and_how_a_person_sees_themselves", "dance_and_the_muscles", "dance_and_the_brain",
    "dance_and_good_mood", "dancing_and_feeling_less_alone", "what_keeps_people_from_dancing",
    "a_first_step_for_a_person_who_does_not_move", "moving_in_a_heavy_body", "speaking_without_pressure", "one_habit_opens_the_door_to_others")
PERSON_SCIENCE.sort(key=lambda item: PERSON_READ_IN.index(item[0]))        # a subject with no place in the order fails here, at import
# What leans on the field of human-like AI (the owner, 17 December 2026, 11:54): how an active conversation is made, in which BDF is the one
# who starts, asks and wants to try something, "is not that critical right now", because "in the end we will have to lean on some development
# in this field"; it goes on "unless it takes no resources". What is most important today, in his words, is what is human: the dance styles
# and the knowledge around them, and teaching. So these subjects are read last: after the subjects about what does a person good or harm,
# about what dancing does and about the first step, and after the subjects of the older strands that are asked again. Six short questions a
# night come out of the free questions the night leaves unused (666 of about 1,000 were asked on 16 December); they take nothing from the lessons.
LEANS_ON_THE_FIELD = ("finding_what_a_person_likes_by_showing", "signs_of_interest_in_a_person", "reading_a_feeling_from_a_face", "the_smallest_reactions",
                      "reading_a_feeling_from_a_voice", "rapport_with_a_figure_on_a_screen", "how_a_figure_moves_when_it_talks", "a_figure_almost_human",
                      "how_a_talk_with_a_machine_is_begun", "a_machine_that_speaks_first", "taking_turns_with_a_machine", "a_figure_that_stays_with_a_person_for_months")
assert all(key in PERSON_READ_IN for key in LEANS_ON_THE_FIELD)
# The learner's own side, from published studies (23 December 2026). Until 22 December what learners find hard was taken from what they
# wrote under lessons on the video service, which its rules for developers do not allow (VULNERABILITIES.md, J52). Studies of dance
# classes ask the learners themselves: interviews, journals, surveys. Asked of the index of medicine that day, the three questions
# brought no record, 22 about patients in rehabilitation, and 6 off the subject; they are asked of the index of education (ERIC).
LEARNER_SCIENCE = [
    ("what_learners_find_hard_in_a_dance_class", "", "", ["regression", "normalise_mistakes"]),
    ("what_learners_say_helped_them_learn_to_dance", "", "", ["error_correction", "praise_and_expectancy"]),
    ("why_learners_stop_coming_to_dance_classes", "", "", ["reason_to_return", "long_road"]),
]
SCIENCE += LEARNER_SCIENCE
SCIENCE += PERSON_SCIENCE
PERSON_TOPICS = tuple(key for key, _, _, _ in PERSON_SCIENCE)
LISTED = frozenset(key for key, _, _, _ in SCIENCE)        # the subjects somebody chose; a paper of the open search is not one of them
# What each subject about the person asks of its sources, in a sentence (17 December 2026). The name of a subject is the owner's
# matter in a few words ("moving in place of a screen that holds"); a reader that has only the name cannot tell which source answers it.
ASKS = {
    "finding_what_a_person_likes_by_showing": "How a system finds out what a person likes by showing options and asking short questions: what works, how many questions a person bears, and what puts them off.",
    "signs_of_interest_in_a_person": "Which signs tell a system that a person is interested or has stopped being interested (gaze, posture, movement, voice), and how surely they can be read.",
    "reading_a_feeling_from_a_face": "How far a feeling can be read from a face, by people or by software, and where the reading fails.",
    "the_smallest_reactions": "Whether the smallest, shortest expressions of a face can be detected, and what they reliably tell.",
    "reading_a_feeling_from_a_voice": "How well a feeling is recognised from a voice outside the laboratory: across speakers, languages and recordings.",
    "rapport_with_a_figure_on_a_screen": "What builds rapport and trust between a person and a virtual human, and what breaks them.",
    "how_a_figure_moves_when_it_talks": "How a virtual figure's gestures, gaze, nods and mirroring while it talks change the way a person experiences it.",
    "a_figure_almost_human": "When a figure that is almost human becomes eerie, and what keeps it from being so.",
    "machines_that_befriend_and_loneliness": "What talking with an AI companion or a companion chatbot does to loneliness and to wellbeing: whom it helps, whom it harms, and over how long.",
    "dependence_on_a_machine_that_talks": "When the use of a chatbot becomes emotional dependence or problematic use: who is at risk, and what in the design feeds it or holds it back.",
    "bonds_with_one_side_only": "What a one-sided bond with a media figure does to wellbeing and to loneliness.",
    "answering_to_another_person": "Whether answering to another person (a partner, support from others, being expected) keeps people exercising.",
    "dancing_together_and_pain": "Whether dancing, and dancing in time with other people, raises the threshold of pain and the bond between the dancers.",
    "dance_and_troubles_of_the_mind": "What dancing does for depression and anxiety, by reviews of trials: how large the effect, for whom, compared with what.",
    "dance_and_sleep": "Whether dancing improves the quality of sleep.",
    "dance_and_how_a_person_sees_themselves": "Whether dance programmes change body image and self-esteem.",
    "what_keeps_people_from_dancing": "What keeps adults from dancing: self-consciousness, embarrassment, the part alcohol plays, other barriers.",
    "a_first_step_for_a_person_who_does_not_move": "What first small amount of movement helps an adult who does not move, and how it is kept up.",
    "moving_in_a_heavy_body": "What makes physical activity hard, and what makes it enjoyable, for adults with obesity; stigma about weight included.",
    "speaking_without_pressure": "Whether speaking without pressure (motivational interviewing) brings people to more physical activity, and how it is done.",
    "one_habit_opens_the_door_to_others": "Whether taking up physical activity carries over to other healthy habits.",
    "dance_and_the_muscles": "What dancing does for muscle strength, balance, physical function and falls, by reviews of trials.",
    "dance_and_the_brain": "What dancing does to the brain and to thinking, by trials: what was measured, in whom, after how long.",
    "dance_and_good_mood": "What one session of dancing does to a person's mood.",
    "dancing_and_feeling_less_alone": "Whether dance programmes lessen loneliness and raise the feeling of belonging.",
    "moving_in_place_of_a_screen_that_holds": "Whether exercise or physical activity lessens problematic use of a phone, the internet or games, and by how much.",
    "a_passion_that_is_good_and_one_that_holds": "What tells a passion a person chooses and that fits their life from a passion that holds them, and what each does to wellbeing.",
    "when_moving_itself_becomes_a_compulsion": "When exercise itself becomes an addiction or a compulsion: how common it is, who is at risk, and its signs.",
    "how_a_talk_with_a_machine_is_begun": "How a talking agent should open a first conversation with a person: the greeting, small talk, the first impression.",
    "a_machine_that_speaks_first": "When an agent that speaks first, without being asked, is welcome, and when it is felt as an intrusion.",
    "taking_turns_with_a_machine": "How taking turns with a spoken agent is made natural: pauses, interruptions, the small sounds of listening.",
    "a_figure_that_stays_with_a_person_for_months": "What happens over weeks and months with an agent that accompanies a person: who stays, what keeps them, what wears off.",
}
# A second index. The first is an index of the life sciences. Asked on 16 December 2026 how a system finds what a person likes ("preference
# elicitation"), it gave four papers on the valuing of states of health; asked for the signs of a person's interest, a pain scale for horses.
# What is known about machines that talk with people is written by another field, and its papers stand open in arXiv: no key, no cost.
# Its terms ask for no more than one request every three seconds. Its papers are preprints, posted by their authors and reviewed by nobody
# yet: each is marked so, and the question tells the reader to say when a finding rests on one. Each question below was put to it by hand
# on 17 December 2026 and its first four papers were read by title; the first index is still asked as well, because trials with people are there.
ARXIV = {
    "finding_what_a_person_likes_by_showing": '(abs:"preference elicitation" OR abs:"conversational recommender") AND (abs:users OR abs:user)',
    "signs_of_interest_in_a_person": '(abs:"engagement detection" OR abs:"engagement recognition" OR abs:"user engagement" OR abs:disengagement) AND (abs:gaze OR abs:posture OR abs:facial OR abs:prosody OR abs:multimodal) AND (abs:"human-robot" OR abs:"conversational agent" OR abs:"virtual agent" OR abs:"human-agent" OR abs:learners OR abs:students)',
    "reading_a_feeling_from_a_face": 'abs:"facial expressions" AND (abs:"emotion recognition" OR abs:"affect recognition") AND (abs:bias OR abs:validity OR abs:"in the wild" OR abs:"cross-cultural" OR abs:context)',
    "the_smallest_reactions": 'abs:"micro-expression" OR abs:microexpression OR abs:"micro-expressions"',
    "reading_a_feeling_from_a_voice": 'abs:"speech emotion recognition" AND (abs:"in the wild" OR abs:generalization OR abs:"cross-corpus")',
    "rapport_with_a_figure_on_a_screen": '(abs:"virtual human" OR abs:"embodied conversational agent" OR abs:"virtual agent") AND (abs:rapport OR abs:"working alliance" OR abs:trust)',
    "how_a_figure_moves_when_it_talks": '(abs:"virtual agent" OR abs:"embodied agent" OR abs:avatar) AND (abs:gesture OR abs:gaze OR abs:backchannel OR abs:mimicry) AND abs:conversation',
    "a_figure_almost_human": 'abs:"uncanny valley"',
    "machines_that_befriend_and_loneliness": '(abs:"AI companion" OR abs:"companion chatbot" OR abs:"social chatbot" OR abs:Replika) AND (abs:loneliness OR abs:"well-being" OR abs:wellbeing)',
    "dependence_on_a_machine_that_talks": '(abs:chatbot OR abs:"conversational agent" OR abs:"conversational AI") AND (abs:"emotional dependence" OR abs:"problematic use" OR abs:attachment OR abs:overreliance)',
    "how_a_talk_with_a_machine_is_begun": '(abs:"conversational agent" OR abs:chatbot OR abs:"voice assistant" OR abs:"social robot" OR abs:"virtual agent") AND (abs:"first impression" OR abs:"first impressions" OR abs:greeting OR abs:"small talk" OR abs:"self-introduction" OR abs:"first encounter" OR abs:"conversation opening")',
    "a_machine_that_speaks_first": '(abs:"conversational agent" OR abs:chatbot OR abs:"voice assistant" OR abs:"virtual agent" OR abs:robot) AND (abs:proactive OR abs:proactivity OR abs:"mixed-initiative")',
    "taking_turns_with_a_machine": '(abs:"turn-taking" OR abs:backchannel OR abs:"barge-in") AND (abs:"spoken dialogue" OR abs:"conversational agent" OR abs:"voice assistant" OR abs:"human-robot")',
    "a_figure_that_stays_with_a_person_for_months": '(abs:"relational agent" OR abs:"virtual coach" OR abs:"conversational agent" OR abs:chatbot OR abs:"social robot") AND (abs:longitudinal OR abs:"long-term") AND (abs:engagement OR abs:adherence OR abs:retention OR abs:"novelty effect") AND (abs:users OR abs:participants)',
    "virtual_coaches": '(abs:"conversational agent" OR abs:chatbot OR abs:"virtual coach") AND (abs:"physical activity" OR abs:exercise OR abs:fitness) AND (abs:coaching OR abs:coach OR abs:motivation OR abs:"behavior change")',
    "adaptive_tutors": 'abs:"intelligent tutoring" AND abs:adaptive AND abs:learning',
    "human_tutoring": 'abs:"human tutoring" AND abs:"intelligent tutoring systems"',
}
ARXIV_PAPERS, ARXIV_EVERY = 3, 3.2      # papers taken for a subject; seconds between two requests (its terms: one request every three seconds)
# The third index (23 December 2026): ERIC, the index of education research. How dancing is taught, and what learners say of being
# taught, is written in journals of education and of dance education. The index of medicine does not hold them: of the listed subjects
# on which nothing stood, six had been read from it and found "not about it" or too thin.
# The searches were tried by hand that day and each brought records with abstracts. THAT WAS A COUNT, NOT A READING. The first run
# against the index (atlas_daily 152, the same day) read them: three subjects that had stood on nothing stood (teaching dance at a
# distance, mentoring, learners teaching each other), and the three of the learner's own side were asked with words that match any
# abstract in which a dance is mentioned: the four records brought for "what learners find hard" were about choreographing a
# musical, grading, a trombone and a computer tutor, and the reader said so. They are now held to the index's own descriptor for
# dance education, and the first records each brings were read by title before the search was kept (mirrors and the difficulty of a
# phrase; barriers to training; feedback in the technique class; why students take part and why they leave).
ERIC = {
    "what_learners_find_hard_in_a_dance_class": 'subject:"Dance Education" AND subject:("Student Attitudes" OR "Barriers" OR "Difficulty Level") AND description:(difficult OR difficulties OR challenging OR struggle OR barriers)',
    "what_learners_say_helped_them_learn_to_dance": 'subject:"Dance Education" AND subject:("Student Attitudes" OR "Student Experience" OR "Learner Engagement") AND description:(helped OR helpful OR feedback OR enjoyed OR "teaching methods")',
    "why_learners_stop_coming_to_dance_classes": 'subject:("Dance Education" OR "Dance") AND subject:("Persistence" OR "Dropouts" OR "Student Attrition" OR "Student Motivation") AND description:(continue OR persistence OR dropout OR quit OR motivation)',
    "what_keeps_people_from_dancing": 'description:(dance AND (barriers OR reluctance OR embarrassment OR "self-conscious") AND (adults OR participation))',
    "online_dance_learning": 'description:(dance AND (online OR video OR "distance education") AND (teaching OR learning))',
    "mentoring": 'description:(dance AND (mentoring OR mentor))',
    "peer_tutoring_of_movement": 'description:(("peer teaching" OR "peer tutoring" OR "reciprocal teaching") AND (dance OR "physical education"))',
}


def eric_search_stands(key, rec):
    """Whether nothing about the index of education asks for this note to be read again now. A note says which search it was read with;
    a subject on which nothing stood and that was never asked of that index is read now; and so are the three subjects of the learner's
    own side as first read on 23 December 2026, before a note said its search and before their searches were corrected."""
    if key not in ERIC:
        return True
    if "eric_search" in rec:
        return rec["eric_search"] == ERIC[key]
    if "ERIC" not in (rec.get("read_from") or []):
        return rec.get("status") == "ok"
    return key not in {k for k, _, _, _ in LEARNER_SCIENCE}
PAPER_QUERIES += FIRST_QUERIES
FIRST_TOPICS = ("psychological_safety", "learning_by_teaching", "awe_and_transcendence", "learning_climate", "peer_teaching", "spirituality_and_dance",
                "mindful_movement", "peer_mentoring", "meaning_and_staying", "embodied_learning", "life_skills_that_transfer", "ritual_and_belonging",
                "peer_tutoring_of_movement", "how_teachers_learn_to_teach") + MOVEMENT_TOPICS + MUSIC_TOPICS + VOICE_TOPICS + PERSON_TOPICS
FIRST_FOUNDATIONS = ("arriving", "teaching-others")
# The same topics by the three strands of his words (PRODUCT_VISION.md, point 8), for the reading list shown to him.
STRANDS = [("ease", "Ease and openness", ("psychological_safety", "learning_climate", "mindful_movement")),
           ("inspires", "An experience that inspires", ("awe_and_transcendence", "spirituality_and_dance", "ritual_and_belonging", "meaning_and_staying", "embodied_learning")),
           ("teach", "People who learn to teach", ("learning_by_teaching", "peer_teaching", "peer_tutoring_of_movement", "peer_mentoring", "life_skills_that_transfer", "how_teachers_learn_to_teach")),
           # his words of 30 November 2026: to take the spirit of a dance into oneself, as movement directors bring actors into a mover
           ("embody", "Becoming the dance, not copying it", MOVEMENT_TOPICS),
           # his words of 7 December 2026: "we need an absolute teaching instrument of music"
           ("music", "Music as a teaching instrument", MUSIC_TOPICS),
           # the same evening: the mentor speaks and sings the steps over the music, in the learner's own language. Who has always done that, and what is known of it
           ("voice", "The voice of the lesson, in the learner's language", VOICE_TOPICS),
           # his words of 16 December 2026: how BDF comes to know its client; a human-like AI that cannot harm; what dancing does to a person
           ("person", "Knowing the person, and doing a person good", PERSON_TOPICS)]
# A second, wider search for a topic whose own search finds fewer than two papers. The searches of the owner's topics were
# asked of the paper database on 21 November: two found nothing at all and four found fewer than five papers; those were
# rewritten (hits now: 3 to 1,856), and the narrower ones keep this net. A topic left without sources waits for its next turn.
WIDER = {
    "peer_tutoring_of_movement": 'ABSTRACT:"peer tutoring"',
    "how_teachers_learn_to_teach": 'ABSTRACT:"teacher education" AND ABSTRACT:"physical education"',
    "ritual_and_belonging": 'ABSTRACT:ritual AND (ABSTRACT:"social cohesion" OR ABSTRACT:belonging OR ABSTRACT:bonding)',
    "learning_climate": 'ABSTRACT:"motivational climate" AND ABSTRACT:"physical education"',
    "mindful_movement": 'ABSTRACT:"mindful movement"',
    "peer_teaching": 'ABSTRACT:"peer teaching" AND ABSTRACT:skills',
    "life_skills_that_transfer": 'ABSTRACT:"life skills" AND ABSTRACT:sport',
    "movement_direction": 'ABSTRACT:actors AND ABSTRACT:training AND ABSTRACT:movement',
    "laban_movement_analysis": 'ABSTRACT:Laban AND ABSTRACT:movement',
    "kinesthetic_empathy": 'ABSTRACT:empathy AND ABSTRACT:dance AND ABSTRACT:observation',
    "non_dancers_learning_to_move": 'ABSTRACT:novices AND ABSTRACT:dance AND ABSTRACT:learning',
    "conditions_shape_movement": 'ABSTRACT:affordances AND ABSTRACT:movement AND (ABSTRACT:learning OR ABSTRACT:skill)',
    "embodying_a_character": 'ABSTRACT:acting AND ABSTRACT:embodiment',
}
# What every dance shares. Lessons for people who believe they cannot dance: slug, title, searches (closed since 21 December 2026: see ytdlp_search).
FOUNDATIONS = [
    ("first-steps", "First steps", [   # for people who believe they cannot dance
        "how to dance for absolute beginners", "learn to dance at home for beginners step by step", "two step dance tutorial for beginners",
        "como aprender a bailar desde cero principiantes", "como dançar para iniciantes passo a passo", "apprendre à danser débutant pas de base",
        "tanzen lernen für anfänger grundschritt", "как научиться танцевать с нуля", "ダンス 初心者 基礎 練習", "डांस कैसे सीखें शुरुआत से", "belajar dance dasar untuk pemula", "零基础 学跳舞 教学"]),
    ("finding-the-beat", "Finding the beat", ["how to find the beat in music for dancing", "how to dance on beat for beginners", "rhythm training for beginner dancers", "cómo encontrar el ritmo para bailar"]),
    ("groove-and-bounce", "Groove and bounce", ["how to groove dance basics for beginners", "bounce and rock basic dance groove tutorial"]),
    ("weight-and-balance", "Weight transfer and balance", ["weight transfer dance tutorial for beginners", "balance exercises for dancers beginners"]),
    ("musicality", "Musicality", ["musicality for dancers tutorial", "how to dance to the music musicality for beginners"]),
    ("confidence", "Confidence and letting go", ["how to dance with confidence for beginners", "how to stop being awkward when dancing"]),
    ("coordination", "Coordination", ["dance coordination exercises for beginners", "arms and legs coordination dance tutorial"]),
    ("isolations", "Isolations", ["body isolations dance tutorial for beginners"]),
    ("partner-connection", "Partner connection", ["lead and follow basics for beginners partner dance", "connection in partner dancing tutorial"]),
    ("freestyle", "Freestyle and improvisation", ["how to freestyle dance for beginners", "dance improvisation exercises for beginners"]),
    ("turns", "Turns and spins", ["how to spin without getting dizzy dance tutorial", "how to turn dance tutorial for beginners"]),
    ("remembering", "Remembering choreography", ["how to remember choreography faster"]),
    ("children", "Teaching children", ["dance lesson for kids beginners follow along", "creative movement dance class for kids"]),
    ("older-beginners", "Older beginners", ["dance lesson for seniors beginners", "chair dance for seniors beginners follow along"]),
    ("party", "Dancing at a party", ["how to dance at a party for beginners", "simple dance moves for weddings beginners"]),
    ("arriving", "Arriving and being at ease", ["guided dance warm up to relax and let go for beginners", "mindful movement dance for beginners guided", "conscious dance for beginners guided session"]),
    ("teaching-others", "Teaching someone else", ["how to teach a friend to dance who has never danced", "how to teach your partner to dance beginner tips", "teach someone a dance move step by step tips"]),
    # teachers explaining HOW they teach and how to learn: talks, not lessons; the mentor's own words
    ("how-teachers-teach", "How teachers teach", ["how to teach dance to adult beginners tips for teachers", "how to teach rhythm to someone with no rhythm", "what makes a great dance teacher",
                                                   "dance teaching philosophy master teacher interview", "how to teach dance to shy beginners", "how to learn dance faster advice from a teacher",
                                                   "why adults struggle to learn to dance and how to fix it", "how to motivate dance students to keep practicing"]),
    # movement directors and movement coaches on how they bring a performer with no dance training into a way of moving (the owner, 30 November 2026)
    (MOVEMENT_TALKS, "How movement directors work", ["movement director interview how I work with actors", "Polly Bennett movement director interview",
                                                     "movement coach explains how an actor learned to move like a real person", "what does a movement director do",
                                                     "movement direction masterclass for actors", "movement director panel discussion the role of movement",
                                                     "Laban efforts explained for actors", "how actors transform their body for a role movement coach interview",
                                                     # others of the craft, named in the sources read on 30 November 2026 (the newspaper article the
                                                     # owner supplied, the panel he named, a 2019 report on the craft's recognition, the machine's own find)
                                                     "Ellen Kane choreographer movement director interview", "Shelley Maxwell movement director interview",
                                                     "Vanessa Ewan movement direction for actors", "Ayse Tashkiran movement directors in conversation"]),
]
# ------------------------------------------------------------------ lessons made for a kind of person (the owner, 15 December 2026)
# "Build the cut, in the most extreme way, of how to communicate with each client by where he is, his wishes, his needs and
# his abilities." Until that day lessons were looked for dance by dance and for what every dance shares. Seven of those
# topics happen to be made for a kind of person (first steps, a party, arriving at ease, confidence, remembering, children,
# older beginners): two searches each, in English, 73 lessons kept, among them one for children and none for a person who
# sits, who is pregnant, who does not hear or see. Each row: the topic (an existing topic keeps its lessons), its title, the
# kinds of person as pipeline/fit.py names them, what a lesson's OWN TITLE must say to count as made for them, the searches.
FOR_PEOPLE = [
    ("first-steps", "First steps", ("first_time",),
     r"beginner|from (?:zero|scratch)|never danced|two left feet|can'?t dance|principiantes?|desde cero|iniciantes?|do zero|débutants?|anfänger|с нуля|начинающ|初心者|शुरुआत|pemula|零基础|入门", []),
    ("coming-back", "Coming back to dancing", ("coming_back",),
     r"return(?:ing)? to danc|back (?:in)?to danc|after (?:\w+ )?(?:years|break)|adult return|rusty|haven'?t danced|volver a bailar|voltar a dançar|reprendre la danse",
     ["returning to dance as an adult after years class", "getting back into dance after a long break beginner class", "volver a bailar después de años clase para adultos"]),
    ("already-dancing", "For people who already dance", ("experienced",),
     r"advanced|intermediate|plateau|next level|experienced|avanzad|avançad|avancé|fortgeschritten|продвинут|上級|中級|进阶",
     ["how to break a plateau in dance advice for experienced dancers", "intermediate dance class take your dancing to the next level", "advanced dance drills for experienced dancers"]),
    ("for-a-wedding", "A couple before their wedding", ("a_wedding",),
     r"wedding|first dance|\bboda\b|novios|casamento|noivos|mariage|hochzeit|свадеб|結婚式|शादी|pernikahan|婚礼",
     ["wedding first dance tutorial for beginners couples", "first dance lesson for couples who cannot dance", "baile de boda fácil para novios principiantes",
      "valsa dos noivos fácil para iniciantes", "ouverture de bal mariage facile débutants", "hochzeitstanz für anfänger einfach", "свадебный танец для начинающих урок",
      "शादी के लिए कपल डांस आसान स्टेप्स", "婚礼 第一支舞 教学 简单"]),
    ("party", "Dancing at a party", ("an_evening_out",),
     r"party|\bclub|social danc|night out|wedding|fiesta|festa|soirée|вечеринк|パーティ",
     ["how to dance at a club for beginners simple moves", "cómo bailar en una fiesta pasos fáciles para principiantes"]),
    ("for-fitness", "Dancing as exercise", ("fitness",),
     r"workout|fitness|cardio|zumba|aerobic|exercise|ejercicio|exercício|entraînement|training|тренировк|フィットネス|エクササイズ|senam|健身|燃脂",
     ["dance fitness class for beginners follow along low impact", "zumba for absolute beginners step by step", "baile fitness para principiantes paso a paso",
      "aula de dança fitness para iniciantes", "танцевальная тренировка для начинающих", "ダンスエクササイズ 初心者 簡単", "senam aerobik pemula gerakan mudah", "健身舞 初学者 简单"]),
    ("for-a-stage", "Before a stage, a show or an audition", ("a_stage",),
     r"stage fright|performance (?:anxiety|nerves|tips)|first (?:performance|recital|show|competition)|audition|on stage|miedo escénico|\btrac\b|lampenfieber",
     ["how to overcome stage fright for dancers", "first dance performance tips for beginners", "dance audition tips for beginners what to expect"]),
    ("arriving", "Arriving and being at ease", ("ease_of_mind",),
     r"relax|let go|mindful|conscious|calm|stress|meditat|ecstatic|free movement|somatic|relaj|meditac|détente|entspann", []),
    ("confidence", "Confidence and letting go", ("afraid_of_being_seen",),
     r"confiden|awkward|\bshy|nervous|self[- ]conscious|embarrass|stiff|vergüenza|pena|timidez|vergonha|timide|gêné|schüchtern|стесня|恥ずかし",
     ["how to dance when you are shy and self conscious beginner", "how to stop feeling embarrassed when dancing", "cómo perder la vergüenza al bailar",
      "como perder a vergonha de dançar", "comment danser sans être gêné débutant", "как перестать стесняться танцевать"]),
    ("when-it-feels-too-much", "When it feels too much", ("overwhelmed", "discouraged"),
     r"slow|step by step|frustrat|stuck|give up|can'?t (?:dance|learn)|struggl|despacio|devagar|lentement|langsam|медленно|ゆっくり",
     ["very slow dance tutorial for people who struggle to learn steps", "frustrated learning to dance what to do advice", "why you feel stuck learning dance and how to keep going"]),
    ("remembering", "Remembering choreography", ("attention_and_memory",),
     r"remember|memor|retention|retain|pick(?:ing)? up|learn choreograph|adhd|focus|forget|recordar|mémoris|merken|запомн|覚え",
     ["how to learn choreography with adhd tips", "dance class tips for people who forget the steps"]),
    ("for-a-heavy-heart", "On a low or heavy day", ("mood_low_or_heavy",),
     r"depress|grief|griev|\bsad|low (?:mood|day)|mood|lonel|heal|anxiety|mental health|uplift|feel better|tristeza|ansiedad|ansiedade",
     ["gentle dance to lift your mood guided movement for low days", "dance movement therapy session for depression follow along", "movement practice for grief guided gentle dance"]),
    ("children", "Teaching children", ("a_child",),
     r"kids?\b|child|toddler|preschool|kindergarten|niñ|infantil|crianças?|enfants?|kinder|дет(?:ей|и|ск)|子供|こども|キッズ|幼児|बच्च|\banak\b|儿童|少儿|幼儿",
     ["dance class for kids ages 5 to 8 beginners", "toddler dance class follow along ages 2 to 4", "kindergarten dance lesson easy", "clase de baile para niños principiantes",
      "aula de dança para crianças iniciantes", "cours de danse pour enfants débutants", "tanzen für kinder anfänger zum mitmachen", "танцы для детей урок для начинающих",
      "キッズダンス 初心者 レッスン", "बच्चों के लिए डांस सीखें आसान", "tari anak mudah untuk pemula", "少儿舞蹈 基础 教学"]),
    ("for-teenagers", "Teenagers", ("a_teenager",),
     r"teen|adolescen|jugendliche|подростк|ティーン|中高生|remaja|青少年",
     ["dance class for teens beginners", "beginner dance tutorial for teenagers easy", "clase de baile para adolescentes principiantes"]),
    ("older-beginners", "Older beginners", ("an_older_person",),
     r"senior|older (?:adult|people|beginner)|over (?:50|60|70)|(?:50|60|70)\s?\+|elderly|golden age|adultos? mayores|tercera edad|idosos?|terceira idade|personnes âgées|senioren|пожил|シニア|高齢|बुजुर्ग|lansia|老年",
     ["gentle dance lesson for older adults over 60 beginners", "baile para adultos mayores principiantes paso a paso", "dança para idosos iniciantes aula", "danse pour seniors débutants cours",
      "tanzen für senioren anfänger", "танцы для пожилых начинающих урок", "シニア ダンス 初心者 レッスン", "中老年 舞蹈 零基础 教学", "senam tari lansia pemula"]),
    ("for-sore-joints", "With pain or after an injury", ("pain_or_injury",),
     r"knee|joint|arthrit|low[- ]impact|no[- ]jump|injur|back pain|rehab|rodilla|articulac|joelho|genou|gelenk|сустав|膝",
     ["low impact dance workout for bad knees no jumping beginners", "gentle dance class for arthritis and sore joints", "getting back to dance after an injury gentle class",
      "baile de bajo impacto sin saltos para rodillas"]),
    ("for-seated", "Dancing seated", ("limited_movement",),
     r"chair|seated|sitting|wheelchair|limited mobility|silla|sentad|cadeira|chaise|assis|sitz|rollstuhl|на стуле|сидя|椅子|座って|車椅子|kursi|坐",
     ["seated dance class for beginners follow along", "wheelchair dance class for beginners", "chair dance for limited mobility gentle follow along", "baile sentado en silla para principiantes",
      "dança sentada na cadeira para iniciantes", "danse assise sur chaise débutants", "sitztanz für anfänger zum mitmachen", "танцы сидя на стуле для начинающих",
      "椅子に座って ダンス 初心者", "坐着 跳舞 椅子舞 教学"]),
    ("for-bigger-bodies", "A heavier body, or out of condition", ("a_heavier_or_unfit_body",),
     r"plus[- ]size|overweight|obes|bigger bod|unfit|out of shape|curvy|tallas? grandes?|sobrepeso|übergewicht",
     ["plus size dance class for beginners", "beginner dance workout for overweight beginners low impact", "dance for unfit beginners start slowly follow along",
      "baile para personas con sobrepeso principiantes bajo impacto"]),
    ("for-pregnancy", "During pregnancy", ("pregnancy",),
     r"prenatal|pregnan|trimester|embaraz|gestante|grávida|enceinte|schwanger|беременн|妊婦|マタニティ|hamil|孕",
     ["prenatal dance class follow along all trimesters", "pregnancy safe dance workout for beginners", "baile para embarazadas clase segura", "dança para gestantes aula", "マタニティ ダンス 初心者"]),
    ("for-deaf-or-blind", "A learner who does not hear or does not see", ("hearing_or_sight",),
     r"deaf|hard of hearing|sign language|\bASL\b|\bBSL\b|blind|low vision|visually impaired|audio[- ]described|sord|cieg|surd|sourd|aveugle|gehörlos|глух|незряч|слабовидящ|聴覚|視覚|ろう",
     ["dance class for deaf beginners in sign language", "audio described dance class for blind and low vision", "how to teach dance to deaf students", "how to teach dance to blind students"]),
]
MADE_FOR = {slug: kinds for slug, _, kinds, _, _ in FOR_PEOPLE}
_SAYS_WHOM = {slug: re.compile(words, re.I) for slug, _, _, words, _ in FOR_PEOPLE}
FOUNDATIONS[-2:-2] = [(slug, title, []) for slug, title, _, _, _ in FOR_PEOPLE if all(slug != s for s, _, _ in FOUNDATIONS)]   # named beside the other topics; searched in their own turn (discover_people)

_DANCING = re.compile(r"danc|dans|danz|baile|bailar|dança|dançar|danse|tanz|tänz|танц|танец|ダンス|踊|舞|춤|댄스|डांस|नृत्य|رقص|\btari\b|menari|senam|zumba|ballet|choreo|coreograf|chorégraph|"
                      r"salsa|bachata|tango|waltz|\bvals|swing|hip[- ]?hop|bollywood|ballroom", re.I)
_MOVING = re.compile(r"movement|moving|movimiento|movimento|mouvement|bewegung", re.I)
CALLED_MOVEMENT = ("arriving", "for-a-heavy-heart")      # being at ease in the body is taught by people who call it movement (the owner's topic of 21 November)
NAMED_BY_THEIR_DANCE = ("first-steps",)                  # found only by searches for a dance lesson for people who never danced, in twelve languages; such a lesson is often named by its dance (forró, discofox)


def says_whom(slug, title):
    """True when a lesson kept under a topic made for a kind of person says in its OWN TITLE whom it is for, and that it is about dancing.
    Read by eye on 16 December 2026: the first search for 'stage fright for dancers' kept two talks about speaking in public, and
    the search for a dance workout kept an exercise class with no dancing in its title."""
    words, title = _SAYS_WHOM.get(slug), str(title or "")
    return bool(words and words.search(title) and (slug in NAMED_BY_THEIR_DANCE or _DANCING.search(title) or (slug in CALLED_MOVEMENT and _MOVING.search(title))))

# Read by eye on 16 December 2026: a lesson for a couple before their wedding had been found by a search for a party and stood
# under "an evening out", while "a wedding" showed no lesson; a class "for Beginners & Seniors" stood under older people only.
# A title that says who the learner is says so wherever the lesson was found. Only two topics are trusted that far: the words of
# the others are also in the names of songs and bands ("blind", "teen", "child") or say how a lesson feels ("slow", "step by
# step"), and count only where the search itself was aimed at such a person.
NAMES_THE_PERSON = ("first-steps", "for-a-wedding")


def kinds_named(slug, title):
    """The kinds of person a lesson kept under the topic `slug` is made for, by its own title: the kinds of its topic, and those of a
    topic in NAMES_THE_PERSON whose words the title says. () when the title does not say whom the lesson is for."""
    if not says_whom(slug, title):
        return ()
    out = list(MADE_FOR.get(slug) or ())
    for other in NAMES_THE_PERSON:
        if other != slug and _SAYS_WHOM[other].search(str(title or "")):
            out += [k for k in MADE_FOR[other] if k not in out]
    return tuple(out)


def people_searches():
    """Every search for lessons made for a kind of person: each kind's first search before any kind's second."""
    rows = [(n, i, slug, q) for i, (slug, _, _, _, qs) in enumerate(FOR_PEOPLE) for n, q in enumerate(qs)]
    return [(slug, q) for _, _, slug, q in sorted(rows)]

# In a paper database "dance" is also the honeybee's waggle dance, and those papers are cited most: keep the search on people.
PEOPLE = (" AND (ABSTRACT:participants OR ABSTRACT:students OR ABSTRACT:dancers OR ABSTRACT:learners OR ABSTRACT:adults OR ABSTRACT:children)"
          " NOT ABSTRACT:bees NOT ABSTRACT:honeybee NOT ABSTRACT:honeybees")
PRAISE = ["finally clicked", "best teacher", "so clear", "i learned so much", "wish i had this earlier", "made it simple", "thank you so much", "understand now", "perfect breakdown",
          "amazing instructor", "patient teacher", "easy to follow", "changed my life", "this works", "helped me a lot", "great teacher", "well explained", "makes sense now",
          "muchas gracias", "muito obrigad", "merci beaucoup", "vielen dank", "спасибо", "ありがとう", "谢谢", "謝謝", "धन्यवाद", "شكرا", "terima kasih", "grazie mille", "teşekkür", "감사합니다"]
COMPLAINT = ["too fast", "confusing", "wrong", "misleading", "inappropriate", "incorrect", "hard to follow", "can't keep up", "muy rápido", "muito rápido", "trop vite", "zu schnell", "слишком быстро", "速すぎ"]

# ------------------------------------------------------------------ small helpers
def channel_key(name):
    return slugify(name or "") or "unknown"

def wilson(pos, n, z=1.64):
    """Lower bound of the share of praise: 9 of 10 counts for less than 90 of 100."""
    if n <= 0:
        return 0.0
    p = pos / n
    return max(0.0, (p + z * z / (2 * n) - z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / (1 + z * z / n))

def _records(folder):
    return {os.path.basename(f)[:-5]: (jload(f, {}) or {}) for f in glob.glob(os.path.join(folder, "*.json"))}

def _secs(t):
    m = re.match(r"^(?:(\d+):)?(\d{1,2}):(\d{2})$", str(t or "").strip())
    return (int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))) if m else None

def _enum(v, allowed):
    return [x for x in dict.fromkeys(v or []) if x in allowed] if isinstance(v, list) else []

def _days_since(stamp, today=None):
    try:
        return ((today or dt.date.today()) - dt.date.fromisoformat(str(stamp or "")[:10])).days
    except Exception:
        return 10 ** 6

def basics_name(slug):
    return next((title for s, title, _ in FOUNDATIONS if BASICS + s == slug), slug.replace("-", " ")) + " (basics)"

def all_lessons(per_dance, foundations):
    """One list: the crawler's lessons per dance, and the lessons that teach what every dance shares."""
    out = dict(per_dance or {})
    for slug, v in ((foundations or {}).get("topics") or {}).items():
        out[BASICS + slug] = {"lessons": v.get("lessons") or []}
    return out

# ------------------------------------------------------------------ 1. find the lessons every dance shares (free search, comments decide)
def praise(comments):
    low = " \n ".join(comments).lower()
    return sum(low.count(s) for s in PRAISE), sum(low.count(s) for s in COMPLAINT)

def ytdlp_search(q, n=15):
    """21 December 2026: closed. A second reader of the project found that the machine searched YouTube with an outside downloader so as to spend no search quota. YouTube's terms allow automated access only through its own interface, and the owner's limit is that nothing is scraped against a platform's terms (VULNERABILITIES.md, J43). Nothing here reaches YouTube any more. The searches for the lessons every dance shares, for the talks and for the lessons made
    for a kind of person find nothing new until they are asked through YouTube's own interface, inside its free quota."""
    return []

def fetch_comments(yid, n=60):
    """22 December 2026: closed (pipeline/closed.py). Until this day: the public comments under a lesson (one quota unit),
    text only, given to the model that studies a teacher's method so that it wrote what learners find hard. The video
    service's rules for developers let nothing new be derived from what its interface gives. No comment is asked for: a
    method is studied from the film alone, and its "learner_voice" comes back empty."""
    return []

def video_facts(ids, talk=False):
    """Title, channel, length, views and comment count for up to 50 videos (one quota unit). Music videos and films are left out.
    talk: a movement director's talk or panel is long, little watched and often without comments: up to three hours,
    300 views, and no comment is asked of it (a lesson needs learners' comments; such a talk is kept on its title)."""
    from .hero_qc import _api, _isodur, SONGHARD, MOVIE
    out, longest, views, comments = [], (10800 if talk else 3600), (300 if talk else 1500), (0 if talk else 1)
    for it in (_api("videos", {"part": "snippet,statistics,contentDetails,status", "id": ",".join(ids[:50])}) or {}).get("items") or []:
        sn, st = it.get("snippet") or {}, it.get("statistics") or {}
        title, ch = sn.get("title") or "", sn.get("channelTitle") or ""
        d = _isodur((it.get("contentDetails") or {}).get("duration"))
        if (120 <= d <= longest and int(st.get("commentCount") or 0) >= comments and int(st.get("viewCount") or 0) >= views and (it.get("status") or {}).get("embeddable")
                and str(sn.get("categoryId")) != "10" and not SONGHARD.search(title + " " + ch) and not MOVIE.search(title + " " + ch)):
            out.append({"youtube_id": it["id"], "title": title[:140], "channel": ch, "comments": int(st.get("commentCount") or 0)})
    return sorted(out, key=lambda c: -c["comments"])

def named_facts(ids):
    """The videos behind addresses the owner named, as the video service gives them: title and channel, nothing filtered
    (he chose them; the study decides what each one is). An address that is no video does not come back."""
    from .hero_qc import _api
    out = []
    for it in (_api("videos", {"part": "snippet,statistics", "id": ",".join(ids[:50])}) or {}).get("items") or []:
        sn = it.get("snippet") or {}
        out.append({"youtube_id": it["id"], "title": (sn.get("title") or "")[:140], "channel": sn.get("channelTitle") or "",
                    "comments": int((it.get("statistics") or {}).get("commentCount") or 0)})
    return out

def discover_named(store, state, today=None):
    """Talks the owner named are added once, before any search: the lessons the night studies first among their kind."""
    done, added = set(state.get("named_talks") or []), 0
    waiting = [(slug, yid) for slug, ids in NAMED_TALKS.items() for yid in ids if yid not in done]
    if not waiting:
        return 0
    facts = {c["youtube_id"]: c for c in named_facts([yid for _, yid in waiting])}
    for slug, yid in waiting:
        c = facts.get(yid)
        if not c or not c["channel"]:
            continue                # not answered, or no such video: asked again on the next night (one request for all of them)
        have = store.setdefault("topics", {}).setdefault(slug, {"lessons": []})["lessons"]
        if not any(l.get("youtube_id") == yid for l in have):
            have.insert(0, {"youtube_id": yid, "title": c["title"], "channel": c["channel"], "pos": 0, "neg": 0, "ratio": 0.0, "lesson_status": "foundation",
                            "found_by": NAMED_BY, "found_at": (today or dt.date.today()).isoformat()})
            added += 1
        done.add(yid)
    state["named_talks"] = sorted(done)
    return added

def discover_foundations(store, state, searches, per_search=4, today=None):
    """A few searches a night, in turn through FOUNDATIONS. A video becomes a lesson only when learners praise it."""
    flat = [(slug, q) for slug, _, qs in FOUNDATIONS for q in qs if slug not in TALK_TOPICS]
    first = [(slug, q) for slug, q in flat if slug in FIRST_FOUNDATIONS]
    talks = [(slug, q) for slug, _, qs in FOUNDATIONS for q in qs if slug in TALK_TOPICS]
    first_talks = [(slug, q) for slug, q in talks if slug in FIRST_TALKS]
    seen, added = set(state.get("videos_seen") or []), 0
    topics = store.setdefault("topics", {})
    for n in range(max(0, searches)):
        # the night's last search looks for a teacher explaining how they teach: the mentor's own words must not wait their turn
        pool, counter = (talks, "talk_search") if (talks and searches >= 2 and n == searches - 1) else (flat, "foundation_search")
        used, heard = int(state.get("foundation_first") or 0), int(state.get("talk_first") or 0)
        if pool is flat and used < len(first):      # the owner's topics of 21 November, once each, before the turn goes on
            (slug, q), state["foundation_first"] = first[used], used + 1
        elif pool is talks and heard < len(first_talks):   # the movement directors' talks (30 November), once each, before the turn goes on
            (slug, q), state["talk_first"] = first_talks[heard], heard + 1
        else:
            i = int(state.get(counter) or 0)
            slug, q = pool[i % len(pool)]
            state[counter] = i + 1
        new = [x for x in ytdlp_search(q) if x not in seen]
        seen.update(new)
        if not new:
            continue
        have = topics.setdefault(slug, {"lessons": []})["lessons"]
        keep = TALK_TOPICS.get(slug)
        facts = [c for c in video_facts(new, talk=slug == MOVEMENT_TALKS) if keep is None or keep(c.get("title"))]
        for c in facts[:per_search]:
            pos, neg = praise(fetch_comments(c["youtube_id"], n=100))
            # learners' praise makes a video a lesson; an interview with a movement director gets few comments of that kind
            # and is kept on what its title says (the study then decides whether it is such a talk at all)
            if ((pos >= 2 and pos > neg) or slug == MOVEMENT_TALKS) and len(have) < 40:
                have.append({"youtube_id": c["youtube_id"], "title": c["title"], "channel": c["channel"], "pos": pos, "neg": neg, "ratio": round(pos / (neg + 1.0), 2),
                             "lesson_status": "foundation", "found_by": q, "found_at": (today or dt.date.today()).isoformat()})
                added += 1
    state["videos_seen"] = sorted(seen)[-6000:]
    return added

def discover_people(store, state, searches, per_search=4, today=None):
    """Lessons made for a kind of person (the owner, 15 December 2026): a few searches a night, in their own turn through
    FOR_PEOPLE. A video is kept when its own title says whom it is for AND learners praise it (the rule of every lesson)."""
    pool = people_searches()
    seen, added = set(state.get("videos_seen") or []), 0
    topics = store.setdefault("topics", {})
    for _ in range(max(0, searches)):
        i = int(state.get("people_search") or 0)
        slug, q = pool[i % len(pool)]
        state["people_search"] = i + 1
        new = [x for x in ytdlp_search(q) if x not in seen]
        seen.update(new)
        if not new:
            continue
        have = topics.setdefault(slug, {"lessons": []})["lessons"]
        for c in [c for c in video_facts(new) if says_whom(slug, c.get("title"))][:per_search]:
            pos, neg = praise(fetch_comments(c["youtube_id"], n=100))
            if pos >= 2 and pos > neg and len(have) < 60:
                have.append({"youtube_id": c["youtube_id"], "title": c["title"], "channel": c["channel"], "pos": pos, "neg": neg, "ratio": round(pos / (neg + 1.0), 2),
                             "lesson_status": "foundation", "found_by": q, "found_at": (today or dt.date.today()).isoformat(), "made_for": list(MADE_FOR[slug])})
                added += 1
    state["videos_seen"] = sorted(seen)[-6000:]
    return added

# ------------------------------------------------------------------ 2. teachers (crowd wisdom, no model)
def build_teachers(lessons, studied=None, methods=None):
    """lessons: all_lessons(); studied: pedagogy/videos records; methods: pedagogy/methods records (both by video id)."""
    studied, methods, by = studied or {}, methods or {}, {}
    for slug, v in sorted((lessons or {}).items()):
        for l in (v or {}).get("lessons") or []:
            ch, yid = str(l.get("channel") or "").strip(), l.get("youtube_id")
            if not ch or not yid or "not_a_lesson" in ((studied.get(yid) or {}).get("status"), (methods.get(yid) or {}).get("status")):
                continue   # a video that either study found not to be a lesson does not count for its channel
            t = by.setdefault(channel_key(ch), {"key": channel_key(ch), "teacher": ch, "lessons": [], "dances": set(), "praise": 0, "complaints": 0})
            pos, neg = int(l.get("pos") or 0), int(l.get("neg") or 0)
            t["lessons"].append({"youtube_id": yid, "slug": slug, "title": str(l.get("title") or "")[:140], "pos": pos, "neg": neg})
            t["dances"].add(slug); t["praise"] += pos; t["complaints"] += neg
    out = []
    for t in by.values():
        n = t["praise"] + t["complaints"]
        # how sure the praise is, times how much of it there is (100 praising comments = full weight)
        score = round(100 * wilson(t["praise"], n) * min(1.0, math.log10(1 + t["praise"]) / 2), 1)
        ok = sorted((m for m in methods.values() if m.get("teacher_key") == t["key"] and m.get("status") == "ok"), key=lambda m: m.get("analysed_at") or "")
        t["lessons"].sort(key=lambda l: (-l["pos"], l["youtube_id"]))
        out.append({"key": t["key"], "teacher": t["teacher"], "score": score, "praise": t["praise"], "complaints": t["complaints"],
                    "lessons_found": len(t["lessons"]), "dances": sorted(t["dances"]), "lessons": t["lessons"][:12],
                    "methods_studied": len(ok), "methods_current": sum(1 for m in ok if int(m.get("schema") or 1) >= SCHEMA), "system": (ok[-1]["method"].get("teacher_system") if ok else ""),
                    "signature": next((m["method"]["signature"] for m in reversed(ok) if m["method"].get("signature")), "")})
    out.sort(key=lambda t: (-t["score"], -t["lessons_found"], t["key"]))
    for i, t in enumerate(out):
        t["rank"] = i + 1
    return out

# ------------------------------------------------------------------ 3. method study (video + comments, one call)
def _due(rec, today=None):
    """A studied video is done; a failed read waits two days (twice), then a month."""
    if not rec:
        return True
    if rec.get("status") == "ok":
        return int(rec.get("schema") or 1) < SCHEMA   # watched with an earlier reading: once more
    if rec.get("status") == "not_a_lesson":
        return False
    wait = 2 if (rec.get("status") == "failed" and int(rec.get("attempts") or 1) < 3) else RETRY_DAYS
    return _days_since(rec.get("attempted_at") or rec.get("analysed_at"), today) >= wait

def pick_methods(teachers, methods, budget, per_teacher=3, today=None, want=None, skip=()):
    """Breadth before depth: the best unstudied lesson of every teacher in rank order, then a second, then a third."""
    picked, taken = [], Counter()
    for depth in range(per_teacher):
        for t in teachers:
            if len(picked) >= budget:
                return picked
            if t.get("methods_current", t["methods_studied"]) + taken[t["key"]] != depth:
                continue
            for l in t["lessons"]:
                if (want is None or want(l)) and l["youtube_id"] not in skip and _due(methods.get(l["youtube_id"]), today) and all(l["youtube_id"] != p[1]["youtube_id"] for p in picked):
                    picked.append((t, l)); taken[t["key"]] += 1
                    break
    return picked

def tonight(teachers, methods, n, per=3, basics_share=3, talk_share=1, today=None):
    """Tonight's lessons: first a teacher explaining how they teach, when one is waiting (the mentor's own words), then one waiting
    lesson on arriving at ease or on teaching someone else (the owner's direction of 21 November), then the basics, then the dances."""
    ids = lambda picked: {l["youtube_id"] for _, l in picked}
    talk = pick_methods(teachers, methods, min(n, talk_share), per, today=today, want=lambda l: l["slug"] == BASICS + TALKS and is_talk(l["title"]))
    # and one talk of a movement director, when one is waiting (the owner's direction of 30 November 2026)
    room = min(max(0, n - len(talk)), 1)
    named = pick_methods(teachers, methods, room, per, today=today, want=lambda l: l["slug"] == BASICS + MOVEMENT_TALKS and l["youtube_id"] in NAMED, skip=ids(talk))
    talk += named or pick_methods(teachers, methods, room, per, today=today, want=lambda l: l["slug"] == BASICS + MOVEMENT_TALKS and is_movement_talk(l["title"]), skip=ids(talk))
    room = max(0, min(n, basics_share) - len(talk))
    # a video stored among the movement directors' talks whose title is not such a talk (a trailer, a clip) is nobody's lesson
    stray = lambda l: l["slug"] == BASICS + MOVEMENT_TALKS and not is_movement_talk(l["title"]) and l["youtube_id"] not in NAMED
    lead = talk + pick_methods(teachers, methods, min(room, 1), per, today=today, want=lambda l: l["slug"] in {BASICS + x for x in FIRST_FOUNDATIONS}, skip=ids(talk))
    basics = lead + pick_methods(teachers, methods, max(0, min(n, basics_share) - len(lead)), per, today=today, want=lambda l: l["slug"].startswith(BASICS) and not stray(l), skip=ids(lead))
    rest = pick_methods(teachers, methods, n - len(basics), per, today=today, want=lambda l: not stray(l), skip=ids(basics))
    return basics + rest, len(basics), len(talk)

# The practices added on 21 November 2026 (the owner's direction of that day: a moment of presence, ease and openness,
# learners who pass it on) are looked for only in lessons read since: the 51 lessons read before that day were never
# asked about them. They are read once more, a few a night BESIDE the night's new lessons. Raising SCHEMA would have had
# every lesson read again, teacher by teacher, before any new one: eleven nights without a new teacher.
WIDENED = "2026-11-30"   # 21 November: presence, ease, passing it on; 30 November: the reason for a movement, character, watching the masters,
                         # what prepares a move, building from what the learner already does, the same thing in a new situation
REFRESH_A_NIGHT = 3

def refresh(teachers, methods, n, skip=(), today=None):
    """Lessons whose reading is older than the widening of the practices: the oldest reading first, at most n. A lesson
    whose second reading failed keeps its first one (save_method) and is tried again after two weeks, not every night."""
    by_id = {l["youtube_id"]: (t, l) for t in teachers for l in t["lessons"]}
    old = [m for yid, m in methods.items() if m.get("status") == "ok" and str(m.get("analysed_at") or "9") < WIDENED and yid in by_id and yid not in skip
           and (not m.get("attempted_at") or _days_since(m.get("attempted_at"), today) >= 14)]
    old.sort(key=lambda m: (m.get("analysed_at") or "", m.get("youtube_id") or ""))
    return [by_id[m["youtube_id"]] for m in old[:max(0, n)] if m.get("youtube_id") in by_id]

def _voice(v):
    out = []
    for x in (v or []) if isinstance(v, list) else []:
        if isinstance(x, dict) and str(x.get("theme") or "").strip():
            try:
                c = max(1, min(60, int(x.get("count") or 1)))
            except Exception:
                c = 1
            out.append({"theme": str(x["theme"]).strip()[:120], "tag": x.get("tag") if x.get("tag") in PRACTICES else "other", "count": c})
    return out[:8]

def _beliefs(v, n):
    """What a teacher believes about dancing and learning. A statement the model itself labels as step technique is not a belief."""
    out = []
    for b in v if isinstance(v, list) else []:
        if isinstance(b, dict) and b.get("about") != "a_step_or_technique" and _secs(b.get("t")) is not None and str(b.get("belief") or "").strip():
            row = {"t": str(b.get("t"))[:8], "belief": str(b["belief"]).strip()[:220]}
            if b.get("about") in ABOUT:
                row["about"] = b["about"]
            out.append(row)
    return out[:n]

def _feelings(v, n=6):
    return [{"t": str(f.get("t"))[:8], "feeling": f.get("feeling"), "response": str(f.get("response") or "").strip()[:220]}
            for f in (v if isinstance(v, list) else []) if isinstance(f, dict) and f.get("feeling") in FEELINGS and _secs(f.get("t")) is not None and str(f.get("response") or "").strip()][:n]

def normalise_method(jd):
    """Keep only what fits the vocabulary; an item without a real timestamp or a known tag is dropped, not guessed."""
    sc = jd.get("screen") if isinstance(jd.get("screen"), dict) else {}
    pc = jd.get("pace") if isinstance(jd.get("pace"), dict) else {}
    lv = jd.get("learner_voice") if isinstance(jd.get("learner_voice"), dict) else {}
    mt = jd.get("mentor") if isinstance(jd.get("mentor"), dict) else {}
    rows = lambda v: [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []
    out = {
        "teacher_system": str(jd.get("teacher_system") or "").strip()[:500],
        "signature": str(jd.get("signature") or "").strip()[:300],
        "screen": {"views": _enum(sc.get("views"), VIEWS), "on_screen": _enum(sc.get("on_screen"), ON_SCREEN), "editing": _enum(sc.get("editing"), EDITING)},
        "practices": [{"tag": p["tag"], "t": str(p.get("t"))[:8], "what": str(p.get("what") or "").strip()[:220]}
                      for p in (jd.get("practices") or []) if isinstance(p, dict) and p.get("tag") in PRACTICES and _secs(p.get("t")) is not None and str(p.get("what") or "").strip()][:12],
        "adaptations": [{"t": str(a.get("t"))[:8], "difficulty": str(a.get("difficulty") or "").strip()[:200], "adjustment": str(a.get("adjustment") or "").strip()[:240],
                         "kind": a.get("kind") if a.get("kind") in ADAPT_KINDS else "other"}
                        for a in (jd.get("adaptations") or []) if isinstance(a, dict) and _secs(a.get("t")) is not None and str(a.get("difficulty") or "").strip() and str(a.get("adjustment") or "").strip()][:6],
        "entry_points": _enum(jd.get("entry_points"), ENTRY),
        "pace": {"talk_vs_move": pc.get("talk_vs_move") if pc.get("talk_vs_move") in ("mostly_talk", "balanced", "mostly_move") else None,
                 "seconds_before_first_movement": pc.get("seconds_before_first_movement") if isinstance(pc.get("seconds_before_first_movement"), int) and 0 <= pc["seconds_before_first_movement"] <= METHOD_SECONDS else None,
                 "pieces_taught": pc.get("pieces_taught") if isinstance(pc.get("pieces_taught"), int) and 0 < pc["pieces_taught"] < 60 else None},
        "mentor": {"voice": _enum(mt.get("voice"), VOICE),
                   "beliefs": _beliefs(mt.get("beliefs"), 4), "feelings": _feelings(mt.get("feelings"))},
        "learner_voice": {k: _voice(lv.get(k)) for k in ("struggles", "clicked", "requests", "meant")},
        "limits": str(jd.get("limits") or "").strip()[:300]}
    return out

def study(teacher, lesson, dance_name, llm, comments=()):
    yid = lesson["youtube_id"]
    url = f"https://www.youtube.com/watch?v={yid}"
    user = (f"DANCE OR TOPIC: {dance_name}\nVIDEO TITLE: {lesson.get('title')}\nTEACHER (channel): {teacher['teacher']}\n\n"
            f"LEARNER COMMENTS ({len(comments)} supplied):\n" + ("\n".join("- " + c for c in comments) if comments else "(none supplied)"))
    jd = llm.json(METHOD_SYSTEM, user, strong=False, temperature=0.1, max_tokens=4500, video_url=url, video_seconds=METHOD_SECONDS)
    rec = {"youtube_id": yid, "slug": lesson.get("slug"), "dance": dance_name, "title": lesson.get("title"), "teacher": teacher["teacher"],
           "teacher_key": teacher["key"], "teacher_score": teacher["score"], "analysed_at": now_iso(), "url": url, "comments_read": len(comments),
           "schema": SCHEMA, "window": {"start_s": 0, "end_s": METHOD_SECONDS, "resolution": "low", "human_verified": False}}
    if not isinstance(jd, dict):
        rec["status"] = "failed"
    elif jd.get("is_lesson") is False:
        rec["status"] = "not_a_lesson"
    else:
        rec["method"] = normalise_method(jd)
        rec["kind"] = jd.get("kind") if jd.get("kind") in ("teacher_talk", "movement_talk") else "lesson"
        rec["status"] = "ok" if (rec["method"]["practices"] or rec["method"]["teacher_system"]) else "failed"
    return rec

def save_method(rec):
    """A failed read never replaces a studied one (the same rule as the lesson study)."""
    path = os.path.join(METHODS_DIR, rec["youtube_id"] + ".json")
    prev = jload(path, {}) or {}
    rec["attempts"] = int(prev.get("attempts") or (1 if prev else 0)) + 1
    if rec["status"] != "ok" and prev.get("status") == "ok":
        prev["attempted_at"], prev["attempts"] = rec["analysed_at"], rec["attempts"]
        jsave(path, prev)
        return "kept"
    if rec["status"] == "ok" and prev.get("status") == "ok":   # read once more: what was learned about the mentor is added to, never lost
        rec["method"]["mentor"] = merge_mentor((prev.get("method") or {}).get("mentor"), rec["method"].get("mentor"))
        if prev.get("mentor_look"):
            rec["mentor_look"] = prev["mentor_look"]
    jsave(path, rec)
    return rec["status"]

# ------------------------------------------------------------------ 3b. the mentor look (a second, narrower question to a lesson already studied)
FIRST_PERSON = re.compile(r"\bI\b|\bI'(?:m|ll|ve|d)\b|(?i:\b(?:my|we|our|let's)\b)")

def _described(text):
    """The study describes what a teacher does. A sentence in the first person is the teacher's own words, which are not kept."""
    return bool(str(text or "").strip()) and not FIRST_PERSON.search(str(text))

def _near(a, b, s=12):
    x, y = _secs(a), _secs(b)
    return x is not None and y is not None and abs(x - y) <= s

def merge_mentor(old, new):
    """A later reading adds to an earlier one. Two items are the same when they sit at the same moment of the video; then the later one stands."""
    old, new = old or {}, new or {}
    out = {"voice": list(dict.fromkeys((old.get("voice") or []) + (new.get("voice") or [])))[:6]}
    for key, same in (("beliefs", lambda a, b: _near(a["t"], b["t"])),
                      ("feelings", lambda a, b: a["feeling"] == b["feeling"] and _near(a["t"], b["t"], 20)),
                      ("moments", lambda a, b: a["moment"] == b["moment"] and _near(a["t"], b["t"], 20))):
        rows = list(new.get(key) or [])
        rows += [x for x in old.get(key) or [] if not any(same(x, y) for y in rows)]
        if rows or key != "moments":
            out[key] = sorted(rows, key=lambda x: _secs(x["t"]) or 0)
    if new.get("what_stays") or old.get("what_stays"):
        out["what_stays"] = new.get("what_stays") or old.get("what_stays")
    return out

def normalise_look(jd):
    """Only listed moments, voices and feelings, each with a real moment in the video."""
    rows = jd.get("moments") if isinstance(jd.get("moments"), list) else []
    return {"voice": _enum(jd.get("voice"), VOICE)[:4],
            "moments": [{"t": str(x.get("t"))[:8], "moment": x["moment"], "says": str(x.get("says") or "").strip()[:240], "tag": x.get("tag") if x.get("tag") in PRACTICES else "other"}
                        for x in rows if isinstance(x, dict) and x.get("moment") in MOMENTS and _secs(x.get("t")) is not None and _described(x.get("says"))][:10],
            "beliefs": _beliefs(jd.get("beliefs"), 5), "feelings": _feelings(jd.get("feelings")),
            "what_stays": str(jd.get("what_stays") or "").strip()[:240]}

def look(rec, llm):
    """One more free question about a lesson already studied: only how the teacher mentors. What it finds is added to the lesson's record."""
    user = f"DANCE OR TOPIC: {rec.get('dance')}\nVIDEO TITLE: {rec.get('title')}\nTEACHER (channel): {rec.get('teacher')}"
    jd = llm.json(MENTOR_SYSTEM, user, strong=False, temperature=0.1, max_tokens=3000, video_url=rec["url"], video_seconds=METHOD_SECONDS)
    state = {"at": now_iso(), "attempts": int((rec.get("mentor_look") or {}).get("attempts") or 0) + 1, "status": "failed"}
    if isinstance(jd, dict):
        got = normalise_look(jd)
        rec["method"]["mentor"] = merge_mentor(rec["method"].get("mentor"), got)
        state.update(status="ok", moments=len(got["moments"]), beliefs=len(got["beliefs"]), feelings=len(got["feelings"]))
    rec["mentor_look"] = state
    return state["status"]

def _look_due(rec, today=None):
    lk = rec.get("mentor_look") or {}
    if rec.get("status") != "ok" or lk.get("status") == "ok":
        return False
    return not lk or _days_since(lk.get("at"), today) >= (2 if int(lk.get("attempts") or 1) < 3 else RETRY_DAYS)

def pick_looks(teachers, methods, budget, today=None):
    """The look goes to the best-ranked teachers first: one lesson of each before a second of any."""
    rank, seen, out = {t["key"]: i for i, t in enumerate(teachers)}, Counter(), []
    for yid in sorted(methods, key=lambda y: (rank.get(methods[y].get("teacher_key"), 10 ** 6), y)):
        if _look_due(methods[yid], today):
            k = methods[yid].get("teacher_key")
            out.append((seen[k], rank.get(k, 10 ** 6), yid)); seen[k] += 1
    return [methods[y] for _, _, y in sorted(out)][:max(0, budget)]

# ------------------------------------------------------------------ 4. research (open sources, checked quotes)
def europe_pmc(query, n=4):
    """The most cited papers whose ABSTRACT matches; abstracts are open to read. No key, no cost."""
    if not query:
        return []
    u = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
        {"query": query + (PEOPLE if "ABSTRACT:dance" in query else "") + " AND HAS_ABSTRACT:y", "format": "json", "resultType": "core", "pageSize": str(max(12, min(3 * PAPER_DEPTH_MAX, 3 * n))), "sort": "CITED desc"})
    out = []
    for r in ((get_json(u, timeout=60, retries=2) or {}).get("resultList") or {}).get("result") or []:
        ab = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.get("abstractText") or "")).strip()
        if len(ab) < 400 or not r.get("id"):
            continue
        out.append({"url": f"https://europepmc.org/article/{r.get('source') or 'MED'}/{r['id']}", "kind": "paper",
                    "title": str(r.get("title") or "").strip().rstrip("."), "authors": str(r.get("authorString") or "")[:160], "year": str(r.get("pubYear") or ""),
                    "journal": (((r.get("journalInfo") or {}).get("journal") or {}).get("title") or ""), "cited_by": int(r.get("citedByCount") or 0), "text": ab[:4000]})
        if len(out) >= n:
            break
    return out

def eric(query, n=4):
    """Peer-reviewed records of ERIC that match the search as it is written (description: the abstract; subject: the index's own
    descriptors), the closest first; abstracts are open to read. No key, no cost.
    ERIC is the index of education research kept by the Institute of Education Sciences of the United States."""
    if not query:
        return []
    import html
    clean = lambda v: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(str(v or "")))).strip()
    u = "https://api.ies.ed.gov/eric/?" + urllib.parse.urlencode({"search": "(%s) AND peerreviewed:T" % query, "format": "json", "rows": str(max(12, 3 * n)),
                                                                   "fields": "id,title,author,publicationdateyear,source,description"})
    out = []
    for r in ((get_json(u, timeout=60, retries=2) or {}).get("response") or {}).get("docs") or []:
        ab = clean(r.get("description"))
        if len(ab) < 400 or not r.get("id"):
            continue
        who = r.get("author") if isinstance(r.get("author"), list) else [r.get("author")]
        out.append({"url": "https://eric.ed.gov/?id=" + str(r["id"]), "kind": "paper", "title": clean(r.get("title")).rstrip("."),
                    "authors": "; ".join(str(a) for a in who if a)[:160], "year": str(r.get("publicationdateyear") or ""),
                    "journal": clean(r.get("source")) or "ERIC", "cited_by": 0, "text": ab[:4000]})
        if len(out) >= n:
            break
    return out

_arxiv_asked = [0.0]

def arxiv(query, n=ARXIV_PAPERS, newest=False):
    """Papers of arXiv whose abstract matches: the closest first, or the newest first. Open to read, no key, no cost.
    They are preprints: posted by their authors and reviewed by nobody yet. Each says so in its kind and in its journal."""
    if not query:
        return []
    import xml.etree.ElementTree as ET
    wait = ARXIV_EVERY - (time.time() - _arxiv_asked[0])
    if wait > 0:
        time.sleep(wait)
    u = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({"search_query": query, "start": "0", "max_results": str(max(8, 2 * n)),
                                                                            "sortBy": "submittedDate" if newest else "relevance", "sortOrder": "descending"})
    try:
        _, txt, _ = http(u, headers={"Accept": "application/atom+xml"}, timeout=60, retries=2)
    finally:
        _arxiv_asked[0] = time.time()
    A = "{http://www.w3.org/2005/Atom}"
    words = lambda e, tag: " ".join(str(e.findtext(A + tag) or "").split())
    out = []
    for e in ET.fromstring((txt or "").encode("utf-8")).iter(A + "entry"):
        m = re.search(r"arxiv\.org/abs/(\S+?)(?:v\d+)?$", words(e, "id"))
        if not m:                                              # a question it cannot read is answered with an entry that is an error, not a paper
            raise ValueError("arXiv: " + (words(e, "summary") or words(e, "title") or "an entry with no address")[:160])
        text, published = words(e, "summary"), words(e, "published")[:10]
        if len(text) < 400 or not published:
            continue
        out.append({"url": "https://arxiv.org/abs/" + m.group(1), "kind": "preprint", "title": words(e, "title").rstrip("."),
                    "authors": ", ".join(" ".join(str(a.findtext(A + "name") or "").split()) for a in e.iter(A + "author"))[:160],
                    "year": published[:4], "published": published, "journal": "arXiv (a preprint: not reviewed)", "cited_by": 0, "text": text[:4000]})
        if len(out) >= n:
            break
    return out

class Found(list):
    """The sources found for one subject, and the indexes that did not answer when they were asked: their papers may be there tomorrow."""
    def __init__(self, sources=(), unanswered=()):
        super().__init__(sources)
        self.unanswered = list(unanswered)

def index_away(e):
    """An index of papers that is busy, down or out of reach. That is the index's trouble and not ours: it is noted, and the same thing is asked tomorrow."""
    return getattr(e, "code", None) in (429, 500, 502, 503, 504) or isinstance(e, OSError)

def science_sources(item, away_tonight=None):
    """One subject's sources. away_tonight: the indexes already found away this night (a set the night keeps): they are not asked again
    for every subject, each one waiting out its retries, and a subject that needed one of them is left for another night."""
    key, wiki, query, _ = item
    src, away, skip = [], [], (away_tonight if away_tonight is not None else set())
    def lost(name, e):
        away.append(name)
        if index_away(e):
            skip.add(name)
        warn("science " + name, key, type(e).__name__)
    reads = (["arXiv"] if key in ARXIV else []) + (["ERIC"] if key in ERIC else []) + (["Europe PMC"] if query else [])
    if reads and all(name in skip for name in reads):      # every index this subject is read from was found away tonight: it is left, and its page is not fetched for nothing
        return Found([], reads)
    if wiki:
        try:
            from .sources import wiki_page
            wp = wiki_page(wiki)
            if wp and not wp.get("disambiguation") and len(wp.get("text") or "") > 800:
                src.append({"url": wp["url"], "kind": "encyclopedia", "title": wp["title"], "authors": "Wikipedia contributors", "year": "", "journal": "Wikipedia", "cited_by": 0, "text": wp["text"][:9000]})
        except Exception as e:
            warn("science wiki", key, type(e).__name__)
    if key in ARXIV:                                # a subject of the field of machines: its papers are in the second index
        if "arXiv" in skip:
            away.append("arXiv")
        else:
            try:
                src += arxiv(ARXIV[key])
            except Exception as e:
                lost("arXiv", e)
    if key in ERIC:                                 # a subject of teaching and of learners: what is written about it is in the third index
        if "ERIC" in skip:
            away.append("ERIC")
        else:
            try:
                src += eric(ERIC[key])
            except Exception as e:
                lost("ERIC", e)
    if query and "Europe PMC" in skip:
        away.append("Europe PMC")
    else:
        try:
            papers = europe_pmc(query)
            if len(papers) < 2 and WIDER.get(key):  # the first search found too little to stand on: one wider search
                seen = {p["url"] for p in papers}
                papers += [p for p in europe_pmc(WIDER[key]) if p["url"] not in seen]
            src += papers[:4]
        except Exception as e:
            lost("Europe PMC", e)
    return Found(src, away)

def science_note(item, llm, sources=None, topic=None, away_tonight=None):
    """item = (key, wikipedia title, query, tags). With no tags given (a paper from the open search) the model proposes up to three."""
    from .research import _vnorm, _quote_in
    key, _, _, tags = item
    src = (science_sources(item, away_tonight) if away_tonight is not None else science_sources(item)) if sources is None else sources
    away = list(getattr(src, "unanswered", None) or [])
    rec = {"key": key, "topic": topic or key.replace("_", " "), "tags": [t for t in tags if t in PRACTICES], "written_at": now_iso(), "question": QUESTION,
           "sources": [{k: s[k] for k in ("url", "kind", "title", "authors", "year", "journal", "cited_by")} for s in src]}
    if sources is None:                             # which indexes answered for this subject (23 December 2026): a subject given a new index is known not to have been asked of it
        rec["read_from"] = [name for name, on in (("arXiv", key in ARXIV), ("ERIC", key in ERIC), ("Europe PMC", bool(item[2]))) if on and name not in away]
        if "ERIC" in rec["read_from"]:
            rec["eric_search"] = ERIC[key]          # a search that is changed later is known not to be the one this note was read with
    if away:
        rec["indexes_that_did_not_answer"] = away
        if sum(1 for s in src if s.get("kind") != "encyclopedia") < 2:     # nothing to stand on tonight, and not the subject's fault: no question is spent
            rec["status"] = "index_away"; return rec
    if not src:
        rec["status"] = "no_sources"; return rec
    person = key in ASKS
    system = PERSON_SYSTEM if person else (TOPIC_SYSTEM if key in LISTED else SCIENCE_SYSTEM)
    user = f"TOPIC: {rec['topic']}\n" + (f"QUESTION: {ASKS[key]}\n" if person else "") + "\nSOURCES:\n" + "\n\n".join(f"[{s['url']}] {s['title']} ({s['authors']}, {s['year']}) {s['journal']}\n{s['text']}" for s in src)
    jd = llm.json(system, user, strong=False, temperature=0.1, max_tokens=2500)
    if not isinstance(jd, dict):
        rec["status"] = "failed"; return rec
    texts = {s["url"]: _vnorm(s["text"]) for s in src}
    good = []
    for f in (jd.get("findings") or []) if isinstance(jd.get("findings"), list) else []:
        if not isinstance(f, dict):
            continue
        q, u = _vnorm(f.get("quote")), str(f.get("source") or "").strip()
        if u in texts and len(q.split()) >= 6 and _quote_in(q, texts[u]) and str(f.get("finding") or "").strip():
            good.append({"finding": str(f["finding"]).strip()[:300], "quote": str(f["quote"]).strip()[:320], "source": u})
    rec["quotes_offered"], rec["findings"] = len(jd.get("findings") or []), good[:6]
    rec["principle"] = str(jd.get("principle") or "").strip()[:400]
    rec["for_the_teacher"] = [str(x).strip()[:260] for x in (jd.get("for_the_teacher") or []) if isinstance(x, str) and x.strip()][:4]
    rec["when_it_does_not_apply"] = str(jd.get("when_it_does_not_apply") or "").strip()[:400]
    if not rec["tags"]:
        rec["tags"] = _enum(jd.get("tags"), PRACTICES)[:3]
    # a note stands only on quotes that are really in the sources: fewer than two, and it is not used
    if jd.get("relevant") is False:
        rec["said_not_about_it"] = True                # the reader said the sources do not speak to the subject: whoever reads this record knows which it was
    rec["status"] = "ok" if (jd.get("relevant") is not False and len(good) >= 2 and rec["principle"] and rec["tags"]) else "thin"
    if away and rec["status"] != "ok":
        rec["status"], rec["model_asked"] = "index_away", True     # thin, perhaps only because an index was away: nothing is written against the subject
    return rec

def pick_science(notes, n, today=None):
    """Tonight's topics: those never read first (the owner's topics of 21 November ahead of the rest), then the notes due for a fresh reading."""
    first, due = {k: i for i, k in enumerate(FIRST_TOPICS)}, []
    for pos, item in enumerate(SCIENCE):
        rec = notes.get(item[0])
        last = len(first) + 2 if item[0] in LEANS_ON_THE_FIELD else None     # read when nothing that comes first can be: it costs nothing
        if not rec:
            due.append(((0, last or first.get(item[0], len(first)), pos), item))
        elif rec.get("status") in ("thin", "no_sources") and int(rec.get("question") or 1) < QUESTION:
            # Asked an older question and nothing stood: it was never really read. The subjects about the person take their place in the
            # order they are read in ("the most important thing in this product"); the older strands follow them.
            due.append(((0, last or (first[item[0]] if item[0] in PERSON_TOPICS else len(first) + 1), pos), item))
        elif not eric_search_stands(item[0], rec):
            # 23 December 2026: nothing stood on it and it was never asked of the index that holds its field, or it was asked of that index
            # with a search that has been changed since. It is read now, not in a month.
            due.append(((0, last or len(first) + 1, pos), item))
        elif _days_since(rec.get("written_at"), today) >= (7 if rec.get("indexes_that_did_not_answer") else
                                                             {"ok": SCIENCE_REFRESH_DAYS, "no_sources": 7, "failed": 2}.get(rec.get("status"), RETRY_DAYS)):
            due.append(((1, 0, pos), item))        # no source found cost no question: searched again after a week, not a month;
                                                   # no answer from the model is not the topic's fault: asked again after two days;
                                                   # a note that stands on one index while the other was away is read again after a week, with both
    due.sort(key=lambda x: x[0])
    return [item for _, item in due[:max(0, n)]]

def paper_key(p):
    return "paper-" + re.sub(r"[^A-Za-z0-9]+", "-", p["url"].split("/article/")[-1]).strip("-").lower()

def discover_papers(state, notes, n, search=None):
    """The open search: tonight's query, its most cited papers that have no note yet."""
    if n <= 0:
        return []
    used, depth = int(state.get("paper_first") or 0), 20
    if used < len(FIRST_QUERIES):                    # the owner's searches of 21 November, once each, before the turn goes on
        query, turn = FIRST_QUERIES[used], ("paper_first", used + 1)
    else:
        i = int(state.get("paper_search") or 0)
        query, turn = PAPER_QUERIES[i % len(PAPER_QUERIES)], ("paper_search", i + 1)
        # The research does not end: every turn through the queries looks 20 papers further down the list of the most cited,
        # so a query never runs out of papers that have not been read (a night reads a few of them; the cap is years away).
        depth = min(PAPER_DEPTH_MAX, 20 * (1 + i // len(PAPER_QUERIES)))
    seen = set(state.get("papers_seen") or [])
    found = (search or europe_pmc)(query, n=depth)       # an index that does not answer raises here, before the turn moves: the same search is made tomorrow
    state[turn[0]] = turn[1]
    fresh = [p for p in found if paper_key(p) not in seen and paper_key(p) not in notes][:n]
    state["papers_seen"] = sorted(seen | {paper_key(p) for p in fresh})[-8000:]
    return fresh

# ------------------------------------------------------------------ 5. the join (no model)
def _link(m, t):
    s = _secs(t)
    return m["url"] + (f"&t={s}s" if s else "")

def _spread(rows, n):
    """The first example of every teacher before the second of any: the page shows many teachers, not one."""
    seen, out = Counter(), []
    for i, r in enumerate(rows):
        out.append((seen[r["teacher"]], i)); seen[r["teacher"]] += 1
    return [rows[i] for _, i in sorted(out)][:n]

def _practices(m):
    """What a lesson shows. A feeling the teacher names and answers IS the practice "names the feeling", and a moment of the mentor look
    that shows a practice is evidence for that practice: the same moment of the video counts once."""
    ps, mt = list(m["method"]["practices"]), m["method"].get("mentor") or {}
    more = [{"tag": "names_the_feeling", "t": f["t"], "what": f["response"]} for f in mt.get("feelings") or []]
    more += [{"tag": x["tag"], "t": x["t"], "what": x["says"]} for x in mt.get("moments") or [] if x.get("tag") in PRACTICES and _described(x.get("says"))]
    for e in more:
        if not any(p["tag"] == e["tag"] and _near(p["t"], e["t"], 20) for p in ps):
            ps.append(e)
    return ps

def fuse(teachers, methods, notes, family_of=None, today=None):
    family_of = family_of or {}
    fam = lambda m: "the basics" if str(m.get("slug") or "").startswith(BASICS) else (family_of.get(m.get("slug")) or "other")
    oks = sorted((m for m in methods.values() if m.get("status") == "ok" and m.get("method")), key=lambda m: (-(m.get("teacher_score") or 0), m["youtube_id"]))
    score = {t["key"]: t["score"] for t in teachers}
    keys = sorted({m["teacher_key"] for m in oks}, key=lambda k: (-score.get(k, 0), k))
    top = set(keys[:len(keys) // 3]) if len(keys) >= 6 else set()   # the best-ranked third, once there are enough to compare
    # What a note about the person tells the figure to do is the reader's own step from a finding, and nothing checks that step. Read by eye on
    # 17 December 2026 in the first five such notes (atlas_daily 128): the quotes were the sources' own words and on the subject; one instruction
    # told the figure to stay with a person in distress and not to send them to others, where its source only described that some machines do
    # the one and some the other. So a note's principle and its findings are joined, and what it tells the figure to do stays in the note
    # itself, a lead for a session, until something checks an instruction against its finding (the list, T2.3).
    held = lambda n: dict(n, for_the_teacher=[], instructions_held=len(n.get("for_the_teacher") or [])) if n.get("key") in PERSON_TOPICS else n
    sci = [held(n) for n in notes.values() if n.get("status") == "ok"]
    cites = lambda n: max([int(s.get("cited_by") or 0) for s in n.get("sources") or []] or [0])
    practices = []
    for tag, meaning in PRACTICES.items():
        using = [m for m in oks if any(p["tag"] == tag for p in _practices(m))]
        who = sorted({m["teacher_key"] for m in using})
        voice = {k: sum(v["count"] for m in oks for v in m["method"]["learner_voice"][k] if v["tag"] == tag) for k in ("struggles", "clicked", "requests")}
        themes = Counter()
        for m in oks:
            for k in ("struggles", "clicked", "requests"):
                for v in m["method"]["learner_voice"][k]:
                    if v["tag"] == tag:
                        themes[(k, v["theme"].lower())] += v["count"]
        ns = sorted((n for n in sci if tag in (n.get("tags") or [])), key=lambda n: (n["key"].startswith("paper-"), -len(n.get("findings") or []), -cites(n), n["key"]))
        seen, examples = set(), []
        for m in using:   # one example per teacher, best-ranked first
            for p in _practices(m):
                if p["tag"] == tag and m["teacher"] not in seen:
                    seen.add(m["teacher"])
                    examples.append({"teacher": m["teacher"], "dance": m.get("dance"), "t": p["t"], "what": p["what"], "url": _link(m, p["t"])})
        share = lambda group: (round(sum(1 for m in group if any(p["tag"] == tag for p in _practices(m))) / len(group), 2) if group else None)
        shown, said = [m for m in using if m.get("kind") not in TALK_KINDS], [m for m in using if m.get("kind") in TALK_KINDS]
        practices.append({"tag": tag, "meaning": meaning, "do": PRACTICE[tag][1], "lessons": len(shown), "talks": len(said), "teachers": len(who),
                          "show_it": len({m["teacher_key"] for m in shown}), "say_it": len({m["teacher_key"] for m in said}), "families": len({fam(m) for m in using}),
                          "share_of_lessons": share(oks),
                          "share_best_ranked": share([m for m in oks if m["teacher_key"] in top]) if top else None,
                          "share_others": share([m for m in oks if m["teacher_key"] not in top]) if top else None,
                          "learner_voice": voice, "learner_themes": [{"kind": k, "theme": th, "count": c} for (k, th), c in themes.most_common(4)],
                          "science": [{"key": n["key"], "topic": n.get("topic"), "principle": n.get("principle"), "for_the_teacher": n.get("for_the_teacher") or [],
                                       "sources": [s["url"] for s in n.get("sources") or []][:4]} for n in ns[:4]],
                          "science_notes": len(ns), "examples": examples[:4],
                          # three kinds of evidence: several teachers do it, learners talk about it, research supports it
                          "evidence_kinds": int(len(who) >= 3) + int(sum(voice.values()) >= 3) + int(bool(ns)),
                          # the same count with nothing taken from learners' comments (23 December 2026): what will stand when that body goes
                          "evidence_without_comments": int(len(who) >= 3) + int(bool(ns))})
    by_tag = {p["tag"]: p for p in practices}
    practices.sort(key=lambda p: (-p["evidence_kinds"], -p["teachers"], -sum(p["learner_voice"].values()), p["tag"]))
    adapt = []
    for m in oks:
        for a in m["method"]["adaptations"]:
            adapt.append({"kind": a["kind"], "tag": ADAPT_KINDS.get(a["kind"]), "difficulty": a["difficulty"], "adjustment": a["adjustment"],
                          "teacher": m["teacher"], "dance": m.get("dance"), "url": _link(m, a["t"])})
    struggles = Counter()
    for m in oks:
        for v in m["method"]["learner_voice"]["struggles"]:
            struggles[(v["tag"], v["theme"].lower())] += v["count"]
    # the mentor: who is teaching and how the learner is met as a person
    block = lambda m: m["method"].get("mentor") or {}
    voice = Counter(v for m in oks for v in block(m).get("voice") or [])
    beliefs, said_before, feelings, meant, clicked = [], set(), {}, Counter(), Counter()
    looked = lambda m: (m.get("mentor_look") or {}).get("status") == "ok"
    moments, believers, stays = {k: [] for k in MOMENTS}, {k: set() for k in ABOUT}, []
    for m in oks:   # best-ranked teachers first
        for b in block(m).get("beliefs") or []:
            if not b.get("about") and looked(m):
                continue   # the mentor look has sorted this lesson's beliefs: an unsorted one from the first reading is no longer shown
            if b.get("about") in ABOUT:
                believers[b["about"]].add(m.get("teacher_key") or m["teacher"])
            k = re.sub(r"\W+", " ", b["belief"].lower()).strip()
            if k not in said_before:
                said_before.add(k)
                beliefs.append({"belief": b["belief"], "about": b.get("about") if b.get("about") in ABOUT else None, "teacher": m["teacher"], "dance": m.get("dance"), "url": _link(m, b["t"])})
        for x in block(m).get("moments") or []:
            if x.get("moment") in MOMENTS and _described(x.get("says")):
                moments[x["moment"]].append({"says": x["says"], "tag": x.get("tag"), "teacher": m["teacher"], "dance": m.get("dance"), "url": _link(m, x["t"])})
        if block(m).get("what_stays"):
            stays.append({"says": block(m)["what_stays"], "teacher": m["teacher"], "url": m["url"]})
        for f in block(m).get("feelings") or []:
            feelings.setdefault(f["feeling"], []).append({"response": f["response"], "teacher": m["teacher"], "dance": m.get("dance"), "url": _link(m, f["t"])})
        for v in m["method"]["learner_voice"].get("meant") or []:
            meant[v["theme"].lower()] += v["count"]
        for v in m["method"]["learner_voice"]["clicked"]:
            if v["tag"] in PRACTICES:
                clicked[v["tag"]] += v["count"]
    felt = [{"feeling": k, "seen": len(v), "responses": v[:5], "research": [x for n in sci if "names_the_feeling" in (n.get("tags") or []) for x in (n.get("for_the_teacher") or [])[:1]][:1]}
            for k, v in sorted(feelings.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
    mentor = {"voice": voice.most_common(),
              "moments": [{"moment": k, "title": MOMENTS[k], "seen": len(v), "teachers": len({x["teacher"] for x in v}), "examples": _spread(v, 6)} for k, v in moments.items()],
              "creed": [{"about": k, "title": ABOUT[k], "teachers": len(believers[k]), "beliefs": _spread([b for b in beliefs if b["about"] == k], 8)} for k in ABOUT],
              "beliefs": beliefs[:40], "feelings": felt, "what_stays": _spread(stays, 12),
              "meant_to_learners": [{"theme": t, "count": c} for t, c in meant.most_common(15)]}
    hard = Counter()
    for (tag, _), c in struggles.items():
        if tag in PRACTICES:
            hard[tag] += c
    limits = Counter(a["kind"] for a in adapt if a["kind"] in ("different_body", "no_partner", "small_space"))
    # What is hard, as the films themselves show it (23 December 2026). Until this day "when it is hard" was keyed on what learners wrote
    # under lessons, and nothing of that kind is asked for any more (pipeline/closed.py; VULNERABILITIES.md, J52). Measured that day on the
    # library: with the comments taken away 38 of 39 default rules still stood and none of the 14 answers to a difficulty did. A film holds
    # two things about a difficulty: the one a teacher names when offering another way (an adaptation), and what a teacher does at a hard
    # moment (before a hard part, after a mistake), each given a practice by the reader of the lesson. The count is of teachers, not moments.
    film = {}
    on_film = lambda tag, m: film.setdefault(tag, {"teachers": set(), "names": [], "moments": []})
    for m in oks:   # best-ranked teachers first
        who = m.get("teacher_key") or m["teacher"]
        for a in m["method"]["adaptations"]:
            tag = ADAPT_KINDS.get(a["kind"])
            if tag in PRACTICES and _described(a.get("difficulty")):
                f = on_film(tag, m); f["teachers"].add(who)
                f["names"].append({"difficulty": a["difficulty"], "teacher": m["teacher"], "dance": m.get("dance"), "url": _link(m, a["t"])})
        for x in block(m).get("moments") or []:
            if x.get("moment") in HARD_MOMENTS and x.get("tag") in PRACTICES and _described(x.get("says")):
                f = on_film(x["tag"], m); f["teachers"].add(who)
                f["moments"].append({"moment": x["moment"], "says": x["says"], "teacher": m["teacher"], "dance": m.get("dance"), "url": _link(m, x["t"])})
    met = lambda tag: len(film[tag]["teachers"]) if tag in film else 0
    # what a teacher who stays with one learner for years would keep in mind about them; the numbers say how often the evidence shows it
    learner_model = [
        {"remember": "what this learner finds hard", "seen_most": hard.most_common(5), "met_on_film": sorted(([t, met(t)] for t in film if met(t) >= FILM_MIN), key=lambda r: (-r[1], r[0]))[:5]},
        {"remember": "what made a step click for them", "seen_most": clicked.most_common(5)},
        {"remember": "which feeling comes up, and what answered it", "seen_most": [[f["feeling"], f["seen"]] for f in felt[:5]]},
        {"remember": "the way into a dance that works for them", "seen_most": Counter(x for m in oks for x in m["method"]["entry_points"]).most_common(4)},
        {"remember": "how much talk and how much movement they like", "seen_most": Counter(m["method"]["pace"]["talk_vs_move"] for m in oks if m["method"]["pace"]["talk_vs_move"]).most_common(3)},
        {"remember": "their body, their room and whether they have a partner", "seen_most": limits.most_common(3)}]
    # how BDF adjusts: what is hard (as teachers meet it on film, and as learners wrote it until 21 December) → what the teachers offer → what the research adds
    adjust = []
    weight = lambda tag: sum(c for (x, _), c in struggles.items() if x == tag)
    for tag in sorted({t for t, _ in struggles if t in by_tag} | {t for t in film if t in by_tag and met(t) >= FILM_MIN}, key=lambda t: (-met(t), -weight(t), t)):
        f = film.get(tag) or {"names": [], "moments": []}
        # what is offered: another way a teacher gives for a named difficulty; where none was named, what a teacher does at the hard moment itself;
        # and only then (a difficulty known from learners' comments alone) an example of the practice
        offers = ([a for a in adapt if a["tag"] == tag][:3]
                  or [{"difficulty": "", "adjustment": x["says"], "teacher": x["teacher"], "dance": x["dance"], "url": x["url"]} for x in _spread(f["moments"], 2)]
                  or [{"difficulty": "", "adjustment": e["what"], "teacher": e["teacher"], "dance": e["dance"], "url": e["url"]} for e in by_tag[tag]["examples"][:2]])
        named = list({re.sub(r"\W+", " ", x["difficulty"].lower()).strip(): x["difficulty"] for x in reversed(_spread(f["names"], len(f["names"])))}.values())[::-1]   # each difficulty once, the best-ranked teacher's wording first
        adjust.append({"tag": tag, "teachers": met(tag), "teachers_name": named[:3], "at_the_hard_moment": _spread(f["moments"], 3),
                       "comments": weight(tag), "learners_say": [th for (x, th), _ in struggles.most_common() if x == tag][:3],
                       "teachers_offer": [{k: o[k] for k in ("difficulty", "adjustment", "teacher", "dance", "url")} for o in offers],
                       "research": [x for n in by_tag[tag]["science"][:2] for x in n["for_the_teacher"][:1]],
                       "stands_on": [w for w, has in (("film", met(tag) >= FILM_MIN), ("comments", weight(tag))) if has]})
    dna = [{"theme": theme, "tag": t, "do": PRACTICE[t][1], "evidence_kinds": by_tag[t]["evidence_kinds"], "teachers": by_tag[t]["teachers"], "families": by_tag[t]["families"],
            "learner_comments": sum(by_tag[t]["learner_voice"].values()), "research_notes": by_tag[t]["science_notes"],
            "stands_without_comments": by_tag[t]["evidence_without_comments"] >= 2}
           for theme, tags in THEMES for t in tags if by_tag[t]["evidence_kinds"] >= 2]
    count = lambda field, allowed: [[k, c] for k, c in Counter(x for m in oks for x in (m["method"]["screen"][field] if field in ("views", "on_screen", "editing") else m["method"][field])).most_common() if k in allowed]
    waits = sorted(m["method"]["pace"]["seconds_before_first_movement"] for m in oks if m["method"]["pace"]["seconds_before_first_movement"] is not None)
    week = [m for m in oks if _days_since(m.get("analysed_at"), today) < 7]
    note_out = lambda n: {"key": n["key"], "topic": n.get("topic"), "tags": n.get("tags"), "principle": n.get("principle"), "findings": n.get("findings"),
                          "for_the_teacher": n.get("for_the_teacher"), "when_it_does_not_apply": n.get("when_it_does_not_apply"), "cited_by": cites(n),
                          "sources": [{k: s.get(k) for k in ("url", "title", "authors", "year", "journal")} for s in n.get("sources") or []],
                          **({"instructions_held": n["instructions_held"]} if n.get("instructions_held") else {})}
    topics = sorted((n for n in sci if not n["key"].startswith("paper-")), key=lambda n: n["key"])
    papers = sorted((n for n in sci if n["key"].startswith("paper-")), key=lambda n: (-cites(n), n["key"]))
    return {"contract": "da_bdf_teaching_v1", "generated_at": now_iso(),
            "counts": {"teachers_ranked": len(teachers), "teachers_studied": len(keys), "lessons_studied_for_method": len(oks),
                       "dances_covered": len({m.get("slug") for m in oks if not str(m.get("slug") or "").startswith(BASICS)}),
                       "basics_lessons_studied": sum(1 for m in oks if str(m.get("slug") or "").startswith(BASICS)),
                       "families_covered": len({fam(m) for m in oks}), "adaptations_seen": len(adapt),
                       "comments_read": sum(int(m.get("comments_read") or 0) for m in oks),
                       "talks_studied": sum(1 for m in oks if m.get("kind") in TALK_KINDS), "movement_talks_studied": sum(1 for m in oks if m.get("kind") == "movement_talk"),
                       "beliefs_recorded": len(beliefs),
                       "feelings_answered": sum(f["seen"] for f in felt), "lessons_with_mentor_reading": sum(1 for m in oks if int(m.get("schema") or 1) >= 2),
                       "lessons_with_mentor_look": sum(1 for m in oks if looked(m)), "mentor_moments": sum(len(v) for v in moments.values()),
                       "science_notes": len(topics), "science_topics_total": len(SCIENCE), "paper_notes": len(papers),
                       "science_findings_checked": sum(len(n.get("findings") or []) for n in sci),
                       "practices_total": len(PRACTICES), "practices_with_two_or_more_kinds": sum(1 for p in practices if p["evidence_kinds"] >= 2),
                       "practices_with_all_three": sum(1 for p in practices if p["evidence_kinds"] == 3),
                       # 23 December 2026: what stands on the films and the studies alone, counted beside what still leans on learners' comments
                       "default_rules": len(dna), "default_rules_standing_without_comments": sum(1 for d in dna if d["stands_without_comments"]),
                       "difficulties_named_on_film": sum(len(f["names"]) for f in film.values()), "hard_moments_on_film": sum(len(f["moments"]) for f in film.values()),
                       "answers_to_a_difficulty": len(adjust), "answers_standing_on_film": sum(1 for a in adjust if "film" in a["stands_on"]),
                       "answers_standing_on_comments_alone": sum(1 for a in adjust if a["stands_on"] == ["comments"])},
            "new_in_7_days": {"lessons": len(week), "teachers": sorted({m["teacher"] for m in week})[:12],
                              "research_notes": sum(1 for n in sci if _days_since(n.get("written_at"), today) < 7)},
            "how_to_use": ["dna: what the teacher does by default; a rule appears only where two or more kinds of evidence agree, and evidence_kinds says how strong it is",
                           "adjustments: when something is hard: how many teachers meet that difficulty on film (teachers), the difficulty as they name it (teachers_name), what they do "
                           "before a hard part and after a mistake (at_the_hard_moment), what they offer and what the research adds. learners_say and comments are what "
                           "learners wrote under lessons until 21 December 2026: nothing is added to them, and stands_on says which of the two an answer rests on",
                           "mentor.moments: what teachers say at the moments that decide whether a learner stays; mentor.creed: what they believe, sorted; "
                           "mentor.feelings: when a learner shows a feeling, how teachers have answered it; mentor.voice: how they sound",
                           "learner_model: what to keep in mind about one learner over time, so that the teaching fits them better the longer they stay",
                           "practices, adaptations, science, papers: the evidence behind every line, each with a link to the video moment or the source"],
            "dna": dna, "adjustments": adjust, "mentor": mentor, "learner_model": learner_model, "practices": practices, "adaptations": adapt[:400],
            "struggles": [{"tag": t, "theme": th, "count": c} for (t, th), c in struggles.most_common(40)],
            "screen": {"views": count("views", VIEWS), "on_screen": count("on_screen", ON_SCREEN), "editing": count("editing", EDITING)},
            "entry_points": count("entry_points", ENTRY),
            "pace": {"median_seconds_before_first_movement": waits[len(waits) // 2] if waits else None,
                     "talk_vs_move": Counter(m["method"]["pace"]["talk_vs_move"] for m in oks if m["method"]["pace"]["talk_vs_move"]).most_common()},
            "teachers": [{k: t[k] for k in ("rank", "teacher", "score", "praise", "complaints", "lessons_found", "methods_studied", "system", "signature")} | {"dances": t["dances"][:8]}
                         for t in teachers if t["methods_studied"]][:80],
            "science": [note_out(n) for n in topics], "papers": [note_out(n) for n in papers[:300]]}

def render(s):
    c, L = s["counts"], []
    stars = {0: "—", 1: "●", 2: "●●", 3: "●●●"}
    name = lambda tag: tag.replace("_", " ").capitalize()
    pl = lambda n, one, many=None: f"{n:,} {one if n == 1 else (many or one + 's')}"
    L += ["# How to teach anyone to dance — the evidence behind the Best Dance Friend", "",
          f"_Rebuilt {s['generated_at'][:10]} by `pipeline/teaching.py`. It grows every night at no cost. These are machine readings, not yet reviewed by a person: every line links to the moment in the video or to the source. Everything above the heading *The evidence* is the summary; everything below it is the proof._", "",
          "## Where the research stands", "", "| | |", "|---|---:|",
          f"| Teachers ranked by what learners wrote under their lessons | {c['teachers_ranked']:,} |",
          f"| Teachers whose method has been studied | {c['teachers_studied']:,} |",
          f"| Lessons watched for teaching method | {c['lessons_studied_for_method']:,} ({c['basics_lessons_studied']:,} of them teach the basics every dance shares) |",
          f"| Dances and dance families those lessons cover | {c['dances_covered']:,} dances, {c['families_covered']:,} families |",
          f"| Learner comments read (kept as themes, no names) | {c['comments_read']:,} |",
          f"| Moments where a teacher adapts to a difficulty | {c['adaptations_seen']:,} |",
          f"| Research notes with checked quotes | {c['science_notes']} of {c['science_topics_total']} topics, and {pl(c['paper_notes'], 'paper')} from the open search ({c['science_findings_checked']:,} findings) |",
          f"| Teaching practices backed by two or more kinds of evidence | {c['practices_with_two_or_more_kinds']} of {c['practices_total']} ({c['practices_with_all_three']} by all three) |",
          f"| Default rules that stand on teachers and studies alone, with nothing from learners' comments | {c['default_rules_standing_without_comments']} of {c['default_rules']} |",
          f"| Answers to a difficulty that stand on what the films show | {c['answers_standing_on_film']} of {c['answers_to_a_difficulty']} ({c['answers_standing_on_comments_alone']} on learners' comments alone) |",
          f"| On film: difficulties a teacher names when offering another way; moments before a hard part and after a mistake | {c['difficulties_named_on_film']:,}; {c['hard_moments_on_film']:,} |", "",
          "Three kinds of evidence are joined for every practice: **teachers** (at least three ranked teachers do it), **learners** (their comments speak of it) and **research** (a note with checked quotes). ●●● means all three.", ""]
    n7 = s["new_in_7_days"]
    L += [f"New in the last seven days: {n7['lessons']} lessons studied" + (f" ({', '.join(n7['teachers'][:8])})" if n7["teachers"] else "") + f", {n7['research_notes']} research notes.", ""]
    L += ["## The teaching DNA so far", "", "What a teacher does, wherever two or more kinds of evidence agree. This list grows and changes as the evidence does.", ""]
    if not s["dna"]:
        L += ["Nothing has two kinds of evidence yet. The first rules appear after a few nights of study.", ""]
    for theme, _ in THEMES:
        rows = [d for d in s["dna"] if d["theme"] == theme]
        if rows:
            L.append(f"**{theme}**")
            L += [f"- {d['do']} {stars[d['evidence_kinds']]} ({pl(d['teachers'], 'teacher')} in {pl(d['families'], 'dance family', 'dance families')}; {pl(d['learner_comments'], 'learner comment')}; {pl(d['research_notes'], 'research note')})" for d in rows]
            L.append("")
    L += ["## How the Best Dance Friend adjusts", "",
          "What is hard, what the teachers offer for it, and what the research adds. Built only from the evidence below. A difficulty is first what the films show: "
          "the one a teacher names when offering another way, and what a teacher does before a hard part and after a mistake. What learners wrote under lessons was "
          "read until 21 December 2026 and is not added to.", ""]
    if not s["adjustments"]:
        L += ["No difficulty has been matched to a teacher's answer yet.", ""]
    for a in s["adjustments"][:20]:
        L.append(f"**{name(a['tag'])}** ({pl(a['teachers'], 'teacher')} on film" + (f"; {pl(a['comments'], 'comment')}" if a["comments"] else "") + ")")
        if a["teachers_name"]:
            L.append("- Teachers name it: " + "; ".join(a["teachers_name"]))
        L += [f"- {MOMENTS[x['moment']]}: {x['says']} ([{x['teacher']}, {x['dance']}]({x['url']}))" for x in a["at_the_hard_moment"][:2]]
        if a["learners_say"]:
            L.append("- Learners wrote: " + "; ".join(a["learners_say"]))
        L += [f"- A teacher's answer: {(o['difficulty'] + ' → ') if o['difficulty'] else ''}{o['adjustment']} ([{o['teacher']}, {o['dance']}]({o['url']}))" for o in a["teachers_offer"][:2]]
        L += [f"- Research: {x}" for x in a["research"][:1]]
        L.append("")
    mt, show = s["mentor"], (lambda rows: ", ".join(f"{str(k).replace('_', ' ')} {n}" for k, n in rows) or "not seen yet")
    L += ["## The mentor: voice, beliefs and how feelings are met", "",
          "Who is teaching, beyond what is taught. " + (f"Read so far in {c['lessons_with_mentor_reading']} of {c['lessons_studied_for_method']} lessons studied; the earlier ones are watched once more for this." if c["lessons_with_mentor_reading"] < c["lessons_studied_for_method"] else f"Read in all {c['lessons_studied_for_method']} lessons and talks studied.")
          + f" A second, narrower look at the mentor alone has been taken at {pl(c['lessons_with_mentor_look'], 'lesson')}.", "",
          f"- The voice of the teachers studied: {show(mt['voice'])}"]
    for x in mt["moments"]:   # what is said at the moments that decide whether a learner stays
        if x["seen"]:
            L.append(f"- **{x['title']}** (seen {pl(x['seen'], 'time')} with {pl(x['teachers'], 'teacher')}): " + "; ".join(f"{e['says']} ([{e['teacher']}]({e['url']}))" for e in x["examples"][:3]))
    for x in mt["creed"]:
        if x["beliefs"]:
            L.append(f"- **{x['title']}** ({pl(x['teachers'], 'teacher')}): " + "; ".join(f"{b['belief']} ([{b['teacher']}]({b['url']}))" for b in x["beliefs"][:3]))
    for f in mt["feelings"][:8]:
        L.append(f"- When the learner feels **{f['feeling'].replace('_', ' ')}** (met {pl(f['seen'], 'time')}): " + "; ".join(f"{r['response']} ([{r['teacher']}]({r['url']}))" for r in f["responses"][:2]))
    L += [f"- A teacher's belief: {b['belief']} ([{b['teacher']}]({b['url']}))" for b in [b for b in mt["beliefs"] if not b.get("about")][:6]]
    if mt["what_stays"]:
        L.append("- How a learner is left feeling: " + "; ".join(f"{x['says']} ([{x['teacher']}]({x['url']}))" for x in mt["what_stays"][:3]))
    if mt["meant_to_learners"]:
        L.append("- What the lessons meant to learners: " + "; ".join(f"{x['theme']} ({x['count']})" for x in mt["meant_to_learners"][:6]))
    L += ["", "## What the Best Dance Friend should remember about each learner", "",
          "A teacher who stays with one learner for years adjusts through what they have learned about that person. The evidence so far says these are the things to keep; the numbers say how often each was seen.", ""]
    L += [f"- {x['remember'].capitalize()}: {show(x['seen_most'])}" for x in s["learner_model"]]
    L += ["", "---", "", "# The evidence", "", "## The teaching practices, strongest evidence first", ""]
    for p in s["practices"]:
        if not (p["lessons"] or p["science"] or sum(p["learner_voice"].values())):
            continue
        L.append(f"### {name(p['tag'])} {stars[p['evidence_kinds']]}")
        L.append(f"_{p['meaning']}._")
        bits = [f"{pl(p['show_it'], 'teacher')} show it in {pl(p['lessons'], 'lesson')} across {pl(p['families'], 'dance family', 'dance families')}" + (f", {pl(p['say_it'], 'teacher')} say it in talks" if p["say_it"] else "") + (f" ({p['share_of_lessons']:.0%} of lessons studied)" if p["share_of_lessons"] is not None else "")]
        if p["share_best_ranked"] is not None:
            bits.append(f"best-ranked third {p['share_best_ranked']:.0%}, the others {p['share_others']:.0%}")
        v = p["learner_voice"]
        if sum(v.values()):
            bits.append(f"learners: {v['clicked']} say it made the lesson work, {v['struggles']} struggle here, {v['requests']} ask for it")
        L.append("- Evidence: " + "; ".join(bits) + ".")
        L += [f"- {e['teacher']} ({e['dance']}, [{e['t']}]({e['url']})): {e['what']}" for e in p["examples"][:3]]
        L += [f"- Learners ({ {'struggles': 'find hard', 'clicked': 'say it clicked', 'requests': 'ask for'}[th['kind']] }, {th['count']}): {th['theme']}" for th in p["learner_themes"][:2]]
        L += [f"- Research ({str(n['topic'])[:70]}): {n['principle']}" + (" → " + n["for_the_teacher"][0] if n["for_the_teacher"] else "") for n in p["science"][:2]]
        L.append("")
    L += ["## When a learner struggles: what the teachers offer", "",
          "Only what a teacher actually says or shows as an alternative; the link opens the video at that moment.", ""]
    by = {}
    for a in s["adaptations"]:
        by.setdefault(a["kind"], []).append(a)
    for kind in ADAPT_KINDS:
        if by.get(kind):
            L.append(f"**{name(kind)}** ({len(by[kind])} seen)")
            L += [f"- When: {a['difficulty']} → {a['adjustment']} ([{a['teacher']}, {a['dance']}]({a['url']}))" for a in by[kind][:8]]
            L.append("")
    if s["struggles"]:
        L += ["## What learners say they find hard", ""] + [f"- {x['theme']} ({x['count']} comments; {x['tag'].replace('_', ' ')})" for x in s["struggles"][:20]] + [""]
    sc = s["screen"]
    if sc["views"] or s["entry_points"]:
        fmt = lambda rows: ", ".join(f"{k.replace('_', ' ')} {n}" for k, n in rows) or "nothing recorded yet"
        L += ["## The screen and the way in", "", f"- Views used (lessons): {fmt(sc['views'])}", f"- Written on screen: {fmt(sc['on_screen'])}", f"- Editing: {fmt(sc['editing'])}",
              f"- Ways into the dance: {fmt(s['entry_points'])}"]
        if s["pace"]["median_seconds_before_first_movement"] is not None:
            L.append(f"- Typical wait before the learner first moves: {s['pace']['median_seconds_before_first_movement']} seconds; talk and movement: {fmt(s['pace']['talk_vs_move'])}")
        L.append("")
    if s["teachers"]:
        L += ["## The teachers studied so far, by learners' praise", "", "The score is how sure and how plentiful the praise in the comments is (0 to 100). It ranks who to study next; it is not a verdict.", ""]
        for t in s["teachers"][:40]:
            L.append(f"**{t['rank']}. {t['teacher']}** (score {t['score']}; {t['lessons_found']} lessons found; {', '.join(d.replace(BASICS, 'basics: ').replace('-', ' ') for d in t['dances'][:4])})")
            if t["system"]:
                L.append(f"- System: {t['system']}")
            if t["signature"]:
                L.append(f"- What stands out: {t['signature']}")
            L.append("")
    def notes(rows, limit):
        out = []
        for n in rows[:limit]:
            out.append(f"### {str(n['topic']).capitalize()[:110]}")
            out.append(n["principle"] or "")
            out += [f"- {f['finding']} — \"{f['quote']}\" ([source]({f['source']}))" for f in (n["findings"] or [])[:4]]
            out += [f"- For the teacher: {x}" for x in (n["for_the_teacher"] or [])[:3]]
            if n["when_it_does_not_apply"]:
                out.append(f"- Limits: {n['when_it_does_not_apply']}")
            out.append("")
        return out
    if s["science"] or s["papers"]:
        L += ["## What the research says", "", "Each finding stands on words copied from the source and checked against it. Most studies are about learning movement in general, not dance.", ""]
        L += notes(s["science"], 80)
        if s["papers"]:
            L += [f"## Papers found by the open search ({len(s['papers'])}; the most cited first)", ""] + notes(s["papers"], 40)
    L += ["## How to read this", "",
          "- The ranking uses learners' comments only. Views and likes are not used.",
          "- A machine watched the first ten minutes of each lesson at low resolution. It can miss or misread a moment: open the link before relying on a line.",
          "- Nothing here is medical or safety advice, and nothing here has been tested on learners by Dance Atlas yet.", ""]
    return "\n".join(L)

# ------------------------------------------------------------------ the stage
def run(budget=8, science=None, only=None, looks=None):
    rep = Report("teaching")
    for d in (METHODS_DIR, SCIENCE_DIR):
        os.makedirs(d, exist_ok=True)
    env = lambda k, v: int(os.environ.get(k, v))
    state, store = jload(STATE, {}) or {}, jload(FOUNDATION_LESSONS, {}) or {}
    studied, methods, notes = _records(os.path.join(PED, "videos")), _records(METHODS_DIR), _records(SCIENCE_DIR)
    llm = LLM()
    cat = (jload(os.path.join("public", "catalog", "dances.app.json"), {}) or {}).get("styles") or {}
    deadline = time.time() + 60 * env("TEACHING_MAX_MINUTES", "40")
    live = bool(llm.enabled and llm.gemini_key)
    why = lambda *kinds: sum((getattr(llm, "why", None) or {}).get(k, 0) for k in kinds)
    nobody = lambda: why("no_model_available")                      # no model could be asked at all
    gone = lambda: why("no_model_available", "day_quota_used_up", "rate_limited")   # a model was refused its quota during the question: the engine's trouble, not the lesson's
    if live and not only:
        try:
            rep.inc("talks_named_by_the_owner_added", discover_named(store, state))
            rep.inc("basics_lessons_found", discover_foundations(store, state, env("FOUNDATION_SEARCHES", "3")))
            try:
                rep.inc("lessons_for_a_kind_of_person_found", discover_people(store, state, env("PERSON_SEARCHES", "4")))
            except Exception as e:   # these searches failing does not lose what the night's other searches found
                rep.note("the search for lessons made for a kind of person failed: %s" % type(e).__name__)
            jsave(FOUNDATION_LESSONS, store); jsave(STATE, state)
        except Exception as e:
            rep.error(f"foundation search: {e}")
    # The reading of research comes first. These are text questions that any free model answers, and they are what the owner
    # asked for first (21 November 2026). That night they came last and were never asked: on the tenth lesson one model answered
    # 429 and the next refused the video, the stage read that as "nobody can be asked", and it stopped before reading one topic.
    todo, unread, dead, away, away_tonight, want, asked, fell = [], 0, False, {}, set(), 0, 0, []
    if live:
        want = env("SCIENCE_BUDGET", "3") if science is None else science
        # Every subject that is due is taken, in its order, and the night stops at the number it asks about. 17 December 2026
        # (atlas_daily 129): the first index had been away since the evening before, the six subjects due were five that only it holds and one that did
        # not stand without it, and behind them stood eight subjects the second index could have given. A subject left for an index that
        # is away costs nothing and must not stand in the way of the next. (Four times the night's number were taken at first; since the
        # subjects that lean on the field are read last, that window could end before them.)
        todo = [(item, None, None) for item in pick_science(notes, len(SCIENCE) if want else 0)]
        try:
            todo += [((paper_key(p), "", "", []), [p], p["title"]) for p in discover_papers(state, notes, env("PAPER_BUDGET", "2") if science is None else 0)]
            jsave(STATE, state)
        except Exception as e:
            if index_away(e):                        # 16 December 2026: the index answered 503 and the night was marked with an error that was not ours
                rep.inc("open_paper_search_not_answered"); away["Europe PMC"] = away.get("Europe PMC", 0); away_tonight.add("Europe PMC")
            else:
                rep.error(f"open paper search: {e}")
    for item, sources, topic in todo:
        if time.time() > deadline or unread >= 3:   # three questions in a row without an answer: the models are away, the topics are not to blame
            rep.inc("stopped_early"); break
        if sources is None and asked >= want:        # the night's subjects were asked about: the rest of those taken wait their turn
            continue
        try:
            before = nobody()
            note = science_note(item, llm, sources=sources, topic=topic, away_tonight=away_tonight)
            if note["status"] == "index_away":       # nothing is written against the subject: it is asked again tomorrow, when the index may answer
                rep.inc("science_left_for_a_night_the_index_answers")
                for name in note.get("indexes_that_did_not_answer") or []:
                    away[name] = away.get(name, 0) + 1
                if note.get("model_asked"):          # a question was spent on it and it did not stand on the index that answered: it counts as one of the night's
                    asked += 1; rep.inc("science_asked_and_did_not_stand_with_an_index_away")
                    # nothing is written against it, so why it fell is said here: on 17 December (atlas_daily 130) three fell and nothing told why
                    fell.append("%s (%d of %d quotes found in %d sources%s)" % (item[0], len(note.get("findings") or []), int(note.get("quotes_offered") or 0), len(note.get("sources") or []),
                                                                                 "; the reader said they are not about it" if note.get("said_not_about_it") else ""))
                    log(f"SCIENCE {fell[-1]}: asked about, did not stand with an index away, not written")
                continue
            asked += 0 if sources else 1
            if note["status"] == "failed":
                unread += 1
                if sources:   # a paper nobody answered about is free to be found again by its search
                    state["papers_seen"] = [k for k in state.get("papers_seen") or [] if k != item[0]]
                    jsave(STATE, state)
                if nobody() > before:   # no model could be asked at all: nothing is written against the topic, and nothing else is asked tonight
                    rep.inc("stopped_early"); dead = True; break
                if sources:
                    rep.inc("paper_unanswered"); continue
            else:
                unread = 0
            prev = notes.get(item[0]) or {}
            if note["status"] != "ok" and prev.get("status") == "ok":   # a failed refresh never replaces a good note
                rep.inc("science_kept")
                if note.get("eric_search") and note["status"] != "failed" and not eric_search_stands(item[0], prev):
                    # 23 December 2026 (atlas_daily 153): a note that stood was read again because its search had been changed, the new search
                    # did not stand, and the note was kept with no word of it: it would have been asked again every night, one question a
                    # night, for nothing. The note that stood is kept, says what the newer search brought, and waits its usual time.
                    prev["eric_search"] = note["eric_search"]
                    prev["newer_search_did_not_stand"] = {"read_at": note["written_at"], "status": note["status"], "said_not_about_it": bool(note.get("said_not_about_it")),
                                                          "quotes_offered": int(note.get("quotes_offered") or 0), "findings": len(note.get("findings") or []),
                                                          "sources": [x["url"] for x in note.get("sources") or []]}
                    jsave(os.path.join(SCIENCE_DIR, item[0] + ".json"), prev)
                    rep.inc("science_kept_and_its_newer_search_did_not_stand")
                continue
            jsave(os.path.join(SCIENCE_DIR, item[0] + ".json"), note)
            if note.get("indexes_that_did_not_answer"):     # it stood on the index that answered: read again in a week, with both
                rep.inc("science_stood_with_an_index_away")
            rep.inc(("paper_" if sources else "science_") + ("unanswered" if note["status"] == "failed" else note["status"]))
            log(f"SCIENCE {item[0]}: {note['status']} ({len(note.get('findings') or [])} checked of {note.get('quotes_offered', 0)} quotes)")
        except Exception as e:
            rep.error(f"science {item[0]}: {e}")
    if away:
        left = rep.counters.get("science_left_for_a_night_the_index_answers", 0)
        rep.note("an open index of papers did not answer tonight (%s): %s" % (", ".join(sorted(away)),
                 "%d subject%s left unread; nothing was written against them and they are asked again tomorrow" % (left, "" if left == 1 else "s") if left
                 else "the open search was not made and keeps its turn"))
    if fell:
        rep.note("asked about and did not stand while an index was away, nothing written: " + "; ".join(fell))
    lessons = all_lessons(jload(LESSONS, {}) or {}, store)
    teachers = build_teachers(lessons, studied, methods)
    per, n = env("METHOD_PER_TEACHER", "3"), (budget if live and not dead else 0)
    targets, n_basics, n_talks = tonight(teachers, methods, n, per, env("BASICS_SHARE", "3"), env("TALK_SHARE", "1"))
    again = refresh(teachers, methods, env("REFRESH_A_NIGHT", str(REFRESH_A_NIGHT)) if n else 0, skip={l["youtube_id"] for _, l in targets})
    waiting = sum(1 for m in methods.values() if m.get("status") == "ok" and str(m.get("analysed_at") or "9") < WIDENED)
    targets = targets + again   # after the night's new lessons: a reading once more never takes a new teacher's place
    if only:
        targets = [(t, l) for t, l in targets if l["slug"] in only or l["youtube_id"] in only]
    rep.note(f"teachers ranked: {len(teachers)}; lessons to study for method: {len(targets)} (budget {budget}, {n_basics} on the basics, {n_talks} of them a teacher's talk; "
             f"{len(again)} read once more for the practices added since they were read, {waiting} such lessons waiting); engine {'on' if live else 'off: tables only'}")
    misses = 0
    for t, l in targets:
        if time.time() > deadline or misses >= 3:   # three videos in a row without a reading: the models are away, the lessons are not to blame
            rep.inc("stopped_early"); break
        try:
            name = basics_name(l["slug"]) if l["slug"].startswith(BASICS) else ((cat.get(l["slug"]) or {}).get("name") or l["slug"].replace("-", " "))
            before, asked = gone(), nobody()
            rec = study(t, l, name, llm, fetch_comments(l["youtube_id"]))
            if rec["status"] == "failed" and nobody() > asked:   # no model could be asked at all: the lesson is not to blame, and asking on is pointless
                rep.inc("stopped_early"); misses = 3; break
            if rec["status"] == "failed" and gone() > before:
                # A model was refused its quota during this question and the others gave nothing usable. The lesson is not to
                # blame and nothing is written against it, and the next lesson may well be answered: on 21 November 2026 this
                # was read as "nobody can be asked" and the stage stopped before its looks and its reading; on 22 November the
                # same work ran whole.
                rep.inc("method_unanswered"); misses += 1; continue
            rep.inc("method_" + save_method(rec))
            misses = misses + 1 if rec["status"] == "failed" else 0
            log(f"TEACHING {t['teacher']} / {l['slug']} {l['youtube_id']}: {rec['status']}" + (f" practices={len(rec['method']['practices'])} adaptations={len(rec['method']['adaptations'])}" if rec["status"] == "ok" else ""))
        except Exception as e:
            rep.error(f"teaching {l.get('youtube_id')}: {e}")
    if live and not dead and misses < 3:   # the mentor look, best-ranked teachers first
        methods = _records(METHODS_DIR)
        due = pick_looks(teachers, methods, env("MENTOR_LOOK_BUDGET", "12") if looks is None else looks)
        for m in [m for m in due if not only or m.get("slug") in only or m["youtube_id"] in only]:
            if time.time() > deadline or misses >= 3:
                rep.inc("stopped_early"); break
            try:
                before, asked = gone(), nobody()
                st = look(m, llm)
                if st == "failed" and nobody() > asked:
                    rep.inc("stopped_early"); misses = 3; break
                if st == "failed" and gone() > before:   # as above: a model was refused during this look; nothing is written against the lesson
                    rep.inc("mentor_look_unanswered"); misses += 1; continue
                jsave(os.path.join(METHODS_DIR, m["youtube_id"] + ".json"), m)
                rep.inc("mentor_look_" + st)
                misses = misses + 1 if st == "failed" else 0
                log(f"MENTOR LOOK {m.get('teacher')} / {m.get('slug')} {m['youtube_id']}: {st}" + (f" moments={m['mentor_look']['moments']} beliefs={m['mentor_look']['beliefs']} feelings={m['mentor_look']['feelings']}" if st == "ok" else ""))
            except Exception as e:
                rep.error(f"mentor look {m.get('youtube_id')}: {e}")
    methods, notes = _records(METHODS_DIR), _records(SCIENCE_DIR)
    teachers = build_teachers(lessons, studied, methods)
    jsave(TEACHERS, {"generated_at": now_iso(), "ranked_by": "learners' comments under the lessons (praise and complaints counted in the comments)", "teachers": teachers[:400]})
    s = fuse(teachers, methods, notes, family_of={k: v.get("family") for k, v in cat.items() if isinstance(v, dict)})
    jsave(SYSTEM_JSON, s)
    os.makedirs(os.path.dirname(PUBLIC_JSON), exist_ok=True)
    jsave(PUBLIC_JSON, s)
    with open(DOC, "w", encoding="utf-8") as f:
        f.write(render(s))
    llm.record(rep)
    c = s["counts"]
    rep.note(f"teaching research: {c['lessons_studied_for_method']} lessons of {c['teachers_studied']} teachers studied ({c['lessons_with_mentor_look']} with the mentor look), {c['science_notes']} topic notes and {c['paper_notes']} paper notes, "
             f"{c['practices_with_two_or_more_kinds']} practices with two or more kinds of evidence")
    return rep.finish()
