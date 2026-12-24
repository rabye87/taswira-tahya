"""📚 4.5 the library grows: thousands of real recordings of FSD50K (Freesound), one row each. Only the clips whose own licence is CC0 (any
use, no credit asked), rated as clearly present by people, and not too long. The sounds stay where they are published
(huggingface.co/datasets/Fhrozen/FSD50k, one fixed revision); this writes the index and the words they are asked with.
Run: python3 library/build_more.py ROWS.json <revision>     ROWS = [[file, [labels], seconds, [ratings], title, tags], ...]"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

# label = category : the name shown, other ways to say it | English words to find it with (the label's own words are added)
NAMES = """Laughter=funny:ضحك,ضحكة,يضحك,يضحكو,تضحك,قهقهة|laugh
Giggle=funny:ضحكة خفيفة|laugh
Chuckle_and_chortle=funny:ضحكة راجل|laugh
Coin_(dropping)=life:فلس طايح,فلوس,دينار|coin money drop
Squeak=life:صرير,يصرصر|squeak
Walk_and_footsteps=life:خطوات,يمشي,ساقين,تمشي|footstep steps walk
Run=life:جري,يجري,تجري|running run
Gunshot_and_gunfire=impact:كرطوشة,رصاص,سلاح|gun shot
Knock=life:دقدق,يدقدق,طرقان الباب|knock door
Tools=life:ادوات,حدادة,عدة|tool tools
Thump_and_thud=impact:خبطة طايحة,طاح,طيحة|thud hit
Chirp_and_tweet=nature:زقزقة,تزقزق,عصافير|bird chirp
Bird=nature:عصفور,طير,طيور|bird
Bird_vocalization_and_bird_call_and_bird_song=nature:غناء عصافير|bird song
Engine=life:موتور,محرك|engine motor
Engine_starting=life:كرهبة تدور,تشعل الكرهبة,ديماراج|engine start car
Idling=life:كرهبة واقفة تخدم|engine idle car
Accelerating_and_revving_and_vroom=life:كرهبة تسارع,فروم,تسارع|engine car accelerate
Telephone=life:تلفون,هاتف|phone telephone
Ringtone=ding:رنة تلفون,رنين,يصوني|ringtone phone ring
Writing=life:كتابة بالستيلو,ستيلو,يكتب|writing pencil
Alarm=ding:منبه,انذار|alarm
Siren=life:سيرينا,بوليس,اسعاف,امبولانس|siren police ambulance
Cutlery_and_silverware=life:فرشيطة وسكينة,مغارف,مغرفة|cutlery fork spoon
Dishes_and_pots_and_pans=life:صحون,ماعون,طناجر,كوجينة|dishes kitchen pots
Clapping=win:تصفيق,صفقو,يصفقو,يصفق|clap clapping
Applause=win:تصفيق جمهور,تصفيق كبير|applause crowd
Cheering=win:هتاف,يهتفو,تشجيع|cheer crowd
Crowd=life:جمهور,ناس برشا,زحمة|crowd people
Chatter=life:ناس تحكي,قهوة عامرة,همهمة|chatter people crowd
Breathing=life:تنفس,يتنفس|breath breathing
Gasp=horror:شهقة,يشهق|gasp breath
Sigh=life:تنهيدة,يتنهد|sigh breath
Wind=nature:ريح,رياح,عاصفة|wind
Zipper_(clothing)=life:سحاب,زيب|zipper zip
Fireworks=win:فوشيك,العاب نارية,مفرقعات|firework fireworks
Thunder=nature:رعد|thunder
Thunderstorm=nature:عاصفة رعد|thunder storm rain
Sink_(filling_or_washing)=life:لافابو,غسيل|sink water
Tap=click:طقطقة صبع|tap
Fire=nature:نار,حريق,تشعل|fire
Crackle=nature:نار تطقطق,طقطقة النار|crackle fire
Slam=life:باب يتسكر,تسكير باب,يتسكر|slam door
Door=life:باب|door
Sliding_door=life:باب يتجر|door sliding
Drawer_open_or_close=life:درج,تيروار|drawer
Cupboard_open_or_close=life:خزانة,بلاكار|cupboard
Doorbell=ding:سونيت,جرس الباب,سونات|doorbell bell door
Burping_and_eructation=funny:تكريعة,يتكرع|burp
Fart=funny:ضرطة,غازات|fart
Whoosh_and_swoosh_and_swish=whoosh:ووش,هوا|whoosh swoosh
Crumpling_and_crinkling=life:ورق يتكمش,كياسة|crumple paper
Tearing=life:تمزيق,ورق يتقطع|tear paper
Bell=ding:جرس,ناقوس|bell
Bicycle_bell=ding:جرس بسكلات|bicycle bell
Bicycle=life:بسكلات,دراجة|bicycle
Church_bell=ding:ناقوس كبير,كنيسة|bell church
Cowbell=ding:جرس بقرة|cowbell bell
Wind_chime=win:رنانات,كاريون|chime wind
Chime=ding:رنة|chime
Splash_and_splatter=nature:طرطشة,غطسة,ماء يطرش|splash water
Shatter=impact:تكسير,قزاز يتكسر,كسر,يتكسر|shatter glass break
Glass=life:كاس,قزاز|glass
Chink_and_clink=life:كيسان تتقارع,شنشنة|clink glass
Camera=click:كاميرا|camera shutter
Screaming=horror:صرخة,صراخ,يصرخ,تصرخ,عياط,يعيط|scream
Yell=horror:عيطة,يعيط بالقوي|yell scream shout
Shout=horror:صيحة,يصيح|shout yell
Crying_and_sobbing=life:بكاء,يبكي,تبكي,بكي,بيبي يبكي|crying cry baby
Whispering=horror:وشوشة,يوشوش,همس|whisper
Rattle=life:خشخشة|rattle
Bark=nature:نباح,ينبح,كلب ينبح|bark dog
Dog=nature:كلب|dog
Growling=horror:زمجرة,يزمجر|growl dog
Meow=nature:مياو,قطوس,قطوسة,قطة|meow cat
Cat=nature:قطوس يعيط|cat
Purr=nature:قطوس يخرخر,خرخرة|purr cat
Stream=nature:واد,نهر,عين ماء|stream river water
Water=nature:ماء,ما|water
Water_tap_and_faucet=life:سبالة,روبيني,صنبور|tap water faucet
Trickle_and_dribble=nature:ماء يسيل,يسيل|trickle water
Drip=nature:قطرة,تقطر,قطرات|drip water drop
Raindrop=nature:قطرات مطر|raindrop rain
Rain=nature:مطر,شتا,امطار|rain
Ocean=nature:بحر,محيط|sea ocean
Waves_and_surf=nature:موج,امواج,بحر يهيج|sea waves ocean
Boat_and_Water_vehicle=life:فلوكة,باخرة,بابور|boat ship
Gull_and_seagull=nature:نورس,طير بحر|seagull bird sea
Bathtub_(filling_or_washing)=life:بانو,دوش,حمام|bath water
Fill_(with_liquid)=life:يصب,تعبية كاس,صب|fill water pour
Pour=life:صب ماء|pour water
Liquid=nature:سائل|liquid water
Gurgling=funny:قرقرة,بلبلة|gurgle water
Boiling=life:ماء يغلي,يغلي|boiling water kettle
Frying_(food)=life:يقلي,قلي,مقلاة|frying food
Toilet_flush=funny:توالات,شاس دو|toilet flush
Microwave_oven=life:ميكروند,ميكرو وند|microwave
Mechanical_fan=life:مروحة,فنتلاتور|fan
Computer_keyboard=click:كلافيي,يكتب عالكلافيي|keyboard typing
Typing=click:دكتيلو,يطبع|typing keyboard
Typewriter=click:الة كاتبة|typewriter typing
Explosion=impact:انفجار,تفجير,انفجرت,قنبلة|explosion
Boom=impact:بوم,دوي|boom
Crushing=impact:دهس,سحق|crush
Crack=impact:طقة,تطق|crack
Livestock_and_farm_animals_and_working_animals=nature:بهايم,فرم,حيوانات|farm animal
Chicken_and_rooster=nature:دجاج,دجاجة,سردوك,ديك|chicken rooster
Fowl=nature:طيور الدار|poultry bird
Crow=nature:غراب|crow bird
Frog=nature:جرانة,ضفدعة,جران|frog
Cricket=nature:وزواز الليل,صرصار|cricket night
Insect=nature:حشرات|insect
Buzz=nature:نحلة,نحل,يزن,طنين|buzz bee
Wild_animals=nature:حيوانات الغابة,غابة|animal wild
Animal=nature:حيوان|animal
Chewing_and_mastication=funny:ياكل,ماكلة,يمضغ,تاكل|eating chewing eat
Cough=life:كحة,يكح,سعال|cough
Sneeze=funny:عطسة,يعطس|sneeze
Keys_jangling=life:مفاتيح,مفتاح|keys
Mechanisms=life:ماكينة,الة|machine mechanism
Train=life:ترينو,تران,قطار|train
Subway_and_metro_and_underground=life:ميترو,مترو|metro subway train
Bus=life:كار,حافلة|bus
Truck=life:كميون,شاحنة|truck
Car=life:كرهبة,سيارة,كراهب|car
Car_passing_by=life:كرهبة تتعدى|car passing
Race_car_and_auto_racing=life:سباق,كورسة,فورمولا|race car
Motor_vehicle_(road)=life:كياس|car road
Traffic_noise_and_roadway_noise=life:شارع,زحمة كراهب,سيركيلاسيون|traffic street city
Vehicle_horn_and_car_horn_and_honking=life:كلاكسون,تزمر,كرهبة تزمر,يزمر,زمارة|horn car
Motorcycle=life:موطو,دراجة نارية|motorcycle
Skateboard=life:سكايت|skateboard
Aircraft=life:طيارة تتعدى|plane aircraft
Fixed-wing_aircraft_and_airplane=life:طيارة,طيارات|plane airplane
Screech=impact:فران,فرينة,كرهبة تفرن,تفرن|screech brake car
Finger_snapping=click:فرقعة صوابع,يفرقع|snap finger
Hiss=life:فحيح,بخار|hiss steam
Drill=life:برسوز,حفارة|drill
Sawing=life:منشار,نجار|saw
Hammer=life:مطرقة,مطارق|hammer
Scissors=life:مقص|scissors
Printer=life:ايمبريمانت,طابعة|printer
Packing_tape_and_duct_tape=life:سكوتش|tape
Wood=life:لوح,خشب|wood
Clock=life:ساعة,منقالة|clock
Tick-tock=life:تيك تاك,ساعة تدق|clock tick
Tick=click:تيك|tick
Ratchet_and_pawl=life:ترتارة|ratchet
Gong=ding:غونغ|gong
Singing=music:غناء,يغني,تغني|singing song
Female_singing=music:مراة تغني|singing woman
Male_singing=music:راجل يغني|singing man
Hands=life:حكة يدين|hands rub
Domestic_sounds_and_home_sounds=life:صوت الدار|home
Snare_drum=drums:سنير|snare drum
Hi-hat=drums:هاي هات|hihat cymbal
Bass_drum=drums:طبل كبير,كيك|kick drum
Drum=drums:طبل|drum
Drum_kit=drums:باتري,درامز|drums drum
Crash_cymbal=drums:صنج|cymbal crash
Tambourine=drums:طار,بندير,رق|tambourine
Tabla=drums:طبلة,دربوكة هندية|tabla drum
Rattle_(instrument)=drums:ماراكاس|maracas shaker
Marimba_and_xylophone=ding:زيلوفون|xylophone marimba
Glockenspiel=ding:غلوكن|glockenspiel bell
Piano=music:بيانو|piano
Organ=music:اورغ|organ
Guitar=music:قيتارة,غيتار|guitar
Electric_guitar=music:قيتارة كهربائية|guitar electric
Acoustic_guitar=music:قيتارة خشب|guitar acoustic
Bass_guitar=music:باص|bass guitar
Harp=music:هارب,قيثارة|harp
Bowed_string_instrument=music:كمنجة,كمان,فيولون|violin strings
Trumpet=music:ترومبيت,بوق|trumpet
Brass_instrument=music:نحاس,كلارون|brass horn
Wind_instrument_and_woodwind_instrument=music:ناي,زكرة,فلوت,قصبة|flute clarinet
Harmonica=music:هارمونيكا|harmonica
Accordion=music:اكورديون|accordion
Scratching_(performance_technique)=digital:سكراتش,ديجي,دي جي|scratch dj
Human_group_actions=life:ناس مع بعضها|people group"""
# quiet beds and places may last longer; one stroke of an instrument is enough in a few takes
LONG = {"Rain", "Wind", "Ocean", "Waves_and_surf", "Stream", "Crowd", "Chatter", "Traffic_noise_and_roadway_noise", "Cricket", "Fire", "Thunderstorm", "Thunder", "Train", "Applause", "Cheering", "Subway_and_metro_and_underground", "Fireworks"}
STOP = set("sound sounds effect effects wav mp3 aif aiff ogg flac audio recording record recorded zoom foley sfx field sample samples noise mono stereo file loop the and with from freesound mix raw take short long various note test high low quality multisample "
           "single velocity one shot oneshot owi tascam rode h4n h2n h1 h5 h6 khz bit owl loud soft pack version edit final new old my for on in of at to by is it".split())

# what an animal says is as good as its name
CALLS = {"moo": "cow", "mooing": "cow", "cows": "cow", "cattle": "cow", "calf": "cow", "baa": "sheep", "lamb": "sheep", "bleat": "sheep", "bleating": "sheep", "oink": "pig", "pigs": "pig", "goats": "goat", "quack": "duck", "ducks": "duck",
         "hen": "chicken", "hens": "chicken", "cluck": "chicken", "clucking": "chicken", "cockerel": "rooster", "cock": "rooster", "crowing": "rooster", "neigh": "horse", "whinny": "horse", "mosquitoes": "mosquito", "bees": "bee", "flies": "fly", "roar": "lion", "howl": "wolf"}
rows, rev = json.load(open(sys.argv[1])), sys.argv[2]
labels, said, by = [], [], defaultdict(list)
for l in NAMES.split("\n"):
    k, v = l.split("=", 1)
    cat, v = v.split(":", 1)
    ar, en = v.split("|")
    labels.append((k, cat, ar.split(","), en.split()))
pos = {k: i for i, (k, *_) in enumerate(labels)}
ANIMALS = {pos[k] for k in ("Livestock_and_farm_animals_and_working_animals", "Chicken_and_rooster", "Fowl", "Insect", "Buzz", "Wild_animals", "Animal", "Growling")}
for f, ls, d, marks, title, tags in rows:
    tags = tags if isinstance(tags, str) else " ".join(tags)
    # the first label is the most exact one; people heard it clearly (or nobody was asked), and nobody said it isn't there
    if ls[0] not in pos or any(m == -1 for m in marks) or (marks and sum(m > 0 for m in marks) and max(marks) < 1):
        continue
    top = 22 if ls[0] in LONG else 10
    if d < .25 or d > top:
        continue
    words = [w for w in re.findall(r"[a-z]{3,}", (re.sub(r"\.\w+$", "", title) + " " + tags).lower()) if w not in STOP and len(w) < 14]
    own = set(re.findall(r"[a-z]+", ls[0].lower())) | set(labels[pos[ls[0]]][3])
    calls = [CALLS[w] for w in words if w in CALLS] if pos[ls[0]] in ANIMALS else []
    extra = list(dict.fromkeys(calls + [w for w in words if w not in own or w in CALLS.values()]))[:4]
    ok = len(marks) >= 2 and all(m >= .99 for m in marks if m != 0)
    ideal = 9 if ls[0] in LONG else 2.5
    by[ls[0]].append((not ok, len(ls) > 4, abs(d - ideal) / ideal, f, round(d, 1), " ".join(extra)))
many, music = int(sys.argv[3]) if len(sys.argv) > 3 else 30, {k for k, c, *_ in labels if c in ("music", "drums")}
out, rest = [], []
for k, l in by.items():
    n, l = many // 3 if k in music else many, sorted(l)
    out += [[f, pos[k], d, x] for _, _, _, f, d, x in l[:n]]
    rest += [[f, pos[k], d, x] for bad, _, _, f, d, x in l[n:] if not bad]        # these come in little by little (server/shelf.py)
out.sort(key=lambda r: (r[1], r[2]))
here = Path(__file__).parent
kinds = [[c, ar[0], " ".join(dict.fromkeys(en + re.findall(r"[a-z]{3,}", k.lower())))] for k, c, ar, en in labels]
(here / "more.json").write_text(json.dumps({"rev": rev, "labels": kinds, "sounds": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
say = "; ".join(f"{en[0]}={' '.join(a for a in ar if ' ' not in a)}" for k, c, ar, en in labels if any(' ' not in a for a in ar))
(here.parent / "js" / "words.js").write_text("// written by library/build_more.py: how the sounds of library/more.json are asked for here. English word = Tunisian words\nexport const MORE = `" + say + "`;\n", encoding="utf-8")
print(len(out), "sounds,", len(by), "kinds,", round(sum(r[2] for r in out) / 60), "minutes;", Counter(labels[r[1]][1] for r in out).most_common())
# what the server needs to copy all of it to Telegram and to go on growing: the first library's files with their names here, these, and the rest
first, said, n, old = json.loads((here / "sounds.json").read_text(encoding="utf-8")), {}, Counter(), []
for e in re.split(r"[;\n]+", re.search(r"const SAY = `(.*?)`", (here.parent / "js" / "library.js").read_text(encoding="utf-8"), re.S)[1]):
    k, _, v = e.strip().partition("=")
    if v:
        said.setdefault(k, v.split(" ")[0])
for path, c, _, tags in first["sounds"]:
    w = re.split(r"[^a-z]+", (re.sub(r"([a-z])([A-Z])", r"\1 \2", Path(path).stem) + " " + tags).lower())
    ar = " ".join(list(dict.fromkeys(said.get(x) or said.get(x.removesuffix("s")) or "" for x in w if x and (x in said or x.removesuffix("s") in said)))[:2])
    name = ar if ar and first["cats"][c] != "music" else re.sub(r"[-_]+", " ", Path(path).stem)
    n[name] += 1
    old.append([path, f"{name} {n[name]}", first["cats"][c]])
(here.parent / "server" / "pool.json").write_text(json.dumps({"rev": rev, "labels": kinds, "base": len(out), "sounds": out + rest, "old": {"commit": first["commit"], "sounds": old}}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("left to grow with:", len(rest))
