"""10.4 🌍 Which language is this line in? The free voice (voices.py) reads 31 of them, but it was only ever told Arabic, French or English: a Spanish or a German line
was read with a French mouth. The letters say most of it, then the small words that every sentence has. No model, no network."""
import re

NAMES = {"en": "English", "fr": "French", "es": "Spanish", "pt": "Portuguese", "it": "Italian", "de": "German", "nl": "Dutch", "sv": "Swedish", "da": "Danish", "fi": "Finnish", "et": "Estonian", "lt": "Lithuanian", "lv": "Latvian", "pl": "Polish",
         "cs": "Czech", "sk": "Slovak", "sl": "Slovenian", "hr": "Croatian", "ro": "Romanian", "hu": "Hungarian", "tr": "Turkish", "id": "Indonesian", "vi": "Vietnamese", "ar": "Arabic", "ru": "Russian", "uk": "Ukrainian", "bg": "Bulgarian", "el": "Greek", "hi": "Hindi", "ja": "Japanese", "ko": "Korean"}
# the small words of each language (those that two languages share count for both, and then the letters decide)
_W = {
    "en": "the you and is are was were my your this that of to in on for with we it he she they not have has had but from what who will would there his her one all can do does did been their if when so out about into very just",
    "fr": "le la les un une des du de et est sont était dans sur pour avec nous vous ils elle elles je tu il ne pas que qui ce cette ces mon ma mes son sa ses au aux mais ou où plus comme tout très être avoir fait a y en se leur quand",
    "es": "quién ahí no tengas miedo aquí sola estoy abrió el la los las un una unos y es son era en de del al para con por que no se su sus mi tu nos yo él ella ellos pero más como todo muy está este esta esto hay ya lo le cuando porque sin sobre fue ser tiene hoy",
    "pt": "sozinha aqui estou uma pela o a os as um uma uns e é são era em do da dos das no na nos nas para com por que não se seu sua meu minha nós eu ele ela eles mas mais como tudo muito está este esta isto há já lhe quando porque sem sobre foi ser tem você hoje ao",
    "it": "il lo la i gli le un uno una e è sono era in di del della dei delle al alla per con che non si suo sua mio mia noi io lui lei loro ma più come tutto molto sta questo questa c'è già quando perché senza su fu essere ha hai oggi ci nel nella",
    "de": "dir bin durch bei allein der die das ein eine einen einem und ist sind war waren in im an am auf für mit von zu zum zur dass nicht ich du er sie es wir ihr mein sein aber mehr wie alles sehr dieser diese wenn weil ohne über hat haben wird werden auch noch heute den dem des",
    "nl": "de het een en is zijn was waren in op aan voor met van te dat niet ik jij je hij zij ze wij we mijn maar meer als alles zeer deze dit wanneer omdat zonder over heeft hebben wordt worden ook nog vandaag er naar uit bij hun",
    "sv": "den ensam genom gick natt finns och att det är en ett som på för med av inte jag du han hon vi de den till var har hade men mer när eller från om alla mycket denna detta utan över också idag sin sitt kan ska blir så här",
    "da": "og at det er en et som på for med af ikke jeg du han hun vi de den til var har havde men mere når eller fra om alle meget denne dette uden over også i dag sin sit kan skal bliver så her hvad",
    "fi": "älä yksin täällä täna yönä ja on ei se hän me te he minä sinä oli ovat että kun jos niin mutta kuin tämä tuo mitä joka kaikki hyvin vain myös nyt tänään sen hänen olen olla ole voi vielä kanssa",
    "et": "olen siin läbi üksi ja on ei see ta me te nad mina sina oli et kui aga nagu mis kes kõik väga ainult ka nüüd täna selle tema olen olla ole võib veel koos ning oma",
    "lt": "esu čia tavimi yra ir yra ne tai jis ji mes jūs jie aš tu buvo kad kai jei bet kaip kas kuris visi labai tik taip pat dabar šiandien jo jos savo su be apie iš į ant po per už",
    "lv": "un ir nav tas tā viņš viņa mēs jūs viņi es tu bija ka kad ja bet kā kas kurš visi ļoti tikai arī tagad šodien viņu savu ar bez par no uz pie pēc",
    "pl": "i jest nie to on ona my wy oni ja ty był była było że gdy jeśli ale jak co kto wszystko bardzo tylko też teraz dzisiaj jego jej swój z bez o od do na w po przez za się są ten ta dla",
    "cs": "jsem tady tebou sama a je není to on ona my vy oni já ty byl byla bylo že když jestli ale jak co kdo všechno velmi jen také teď dnes jeho její svůj s bez o od do na v po přes za se jsou ten ta pro jsem který",
    "sk": "som sama tu tebou dievča a je nie to on ona my vy oni ja ty bol bola bolo že keď ak ale ako čo kto všetko veľmi len tiež teraz dnes jeho jej svoj s bez o od do na v po cez za sa sú ten tá pre som ktorý",
    "sl": "sem tukaj skozi sama nocoj s teboj in je ni to on ona mi vi oni jaz ti bil bila bilo da ko če ampak kot kaj kdo vse zelo samo tudi zdaj danes njegov njen svoj z brez o od do na v po čez za se so ta sem ki pa",
    "hr": "sam sama kroz ovdje tobom večeras i je nije to on ona mi vi oni ja ti bio bila bilo da kada ako ali kao što tko sve vrlo samo također sada danas njegov njezin svoj s bez o od do na u po preko za se su ovaj sam koji",
    "ro": "sunt aici tine și este nu el ea noi voi ei eu tu era că când dacă dar ca ce cine tot foarte doar acum astăzi lui său cu fără despre de la în pe prin pentru un o sunt acest această care au a fost mai",
    "hu": "itt ott veled vagyok nekem át és a az nem ő mi ti ők én te volt hogy amikor ha de mint mi ki minden nagyon csak is most ma egy van vannak ez ezt azt meg el fel ki be már még aki ami lesz",
    "tr": "ve bir bu o ben sen biz siz onlar değil var yok ama gibi ne kim her çok sadece da de şimdi bugün onun kendi ile için kadar daha en mi mı idi olan olarak sonra önce diye",
    "id": "dan yang di ke dari ini itu adalah tidak dia kami kita mereka saya aku kamu akan sudah tetapi tapi seperti apa siapa semua sangat hanya juga sekarang hari dengan tanpa untuk pada oleh ada bisa lebih seorang sebuah",
    "vi": "và là của không có người tôi bạn anh em chúng ta họ này đó một những các đã đang sẽ nhưng như gì ai tất cả rất chỉ cũng bây giờ hôm nay với cho trong trên được đến khi nó",
}
WORDS = {k: frozenset(v.split()) for k, v in _W.items()}
# letters that hardly any other language has
LETTERS = {"es": "ñ¿¡", "pt": "ãõ", "de": "ßäöü", "sv": "åäö", "da": "æøå", "fi": "äö", "et": "õäöü", "lt": "ėęįųūšž", "lv": "āēīūļņķģšž", "pl": "łąęśźżćńó", "cs": "řěůčšžýáíé", "sk": "ľĺŕôäčšžýáíé", "sl": "čšž", "hr": "čćđšž", "ro": "ăâîșțşţ", "hu": "őűáéíóöüú", "tr": "ğışçöü",
           "vi": "đơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ", "fr": "éèêàçùœîôûëï", "it": "àèéìòù"}


# a single one of these says it nearly alone
SURE = {"es": "ñ¿¡", "pt": "ãõ", "de": "ß", "sv": "å", "da": "æø", "et": "õ", "lt": "ėęįų", "lv": "āēīūļņķģ", "pl": "łąęśźż", "cs": "řěů", "sk": "ľĺŕô", "hr": "đć", "ro": "ășțţ", "hu": "őű", "tr": "ğış", "vi": "đơưạảấầẩậắằặẹẻếềểễệỉịọỏốồổỗộớờởợụủứừửữự", "fr": "œ"}


def of(text, hint="") -> str:
    """the code of the language, '' when nothing can be read in it. hint: what the film is in, taken when the line itself could be that"""
    t = str(text or "").lower()
    n = lambda r: len(re.findall(r, t))  # noqa: E731
    many = {"ko": n(r"[\uac00-\ud7af\u1100-\u11ff]"), "ja": n(r"[\u3040-\u30ff]") * 2, "zh": n(r"[\u4e00-\u9fff]"), "hi": n(r"[\u0900-\u097f]"), "el": n(r"[\u0370-\u03ff\u1f00-\u1fff]"), "cy": n(r"[\u0400-\u04ff]"), "ar": n(r"[\u0600-\u06ff]"), "he": n(r"[\u0590-\u05ff]"), "th": n(r"[\u0e00-\u0e7f]"), "la": n(r"[a-zà-ɏḀ-ỿ]")}
    if many["ja"]:
        many["ja"] += many["zh"]
    k = max(many, key=many.get)
    if not many[k]:
        return ""
    if k == "cy":
        if hint in ("ru", "uk", "bg"):
            return hint
        return "uk" if n("[іїєґ]") else "ru" if n("[ыэё]") else "bg" if n("ъ") or n(r"\b(?:да|се|са|е|че|като|има|тази|този|това|беше|към|ще|аз)\b") > n(r"\b(?:что|он|она|это|как|был|была|его|ее|мы|вы|с|я|есть|нет)\b") else "ru"
    if k != "la":
        return k
    ws = re.findall(r"[a-zà-ɏḀ-ỿ']+", t)
    got = {}
    for q, l in WORDS.items():
        s = sum((1 if len(w) > 1 else .3) * (1 + .15 * min(len(w), 6)) for w in ws if w in l) / max(1, len(ws))
        own, sure = sum(t.count(c) for c in LETTERS.get(q, "")), sum(t.count(c) for c in SURE.get(q, ""))
        strange = sum(1 for c in t if c > "\x7f" and c.isalpha() and c not in LETTERS.get(q, "") and unmarked(c) != c)
        got[q] = s + min(.35, own * .06) + min(.7, sure * .3) - min(.8, strange * .16) + (.12 if q == hint else 0)
    best = max(got, key=lambda q: (got[q], q == "en"))
    if got[best] < .12:                                                  # a name, a brand, one word: the film's own language, else French or English like before
        return hint if hint in WORDS else "fr" if re.search(r"[éèêàçùœ]", t) else "en" if len(ws) < 3 else "fr"
    return best


def unmarked(c) -> str:
    from unicodedata import normalize
    return normalize("NFKD", c)[0]
