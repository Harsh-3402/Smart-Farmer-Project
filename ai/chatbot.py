"""AI Farmer Assistant (English / Marathi / Hindi).

Two modes:
 1. LLM mode   - used only if ANTHROPIC_API_KEY is set and the `anthropic`
                 package is installed.  Real generative AI.
 2. Built-in mode - keyword matching over a hand-written farming guide.
                 This is NOT machine learning; it is a rule-based fallback
                 so the demo works offline.  The UI shows which mode answered.
Safety warnings are always appended for fertilizer / pesticide topics.
"""
import os
import re
from datetime import date

LANGS = ("en", "mr", "hi")

WARN = {
    "en": "⚠ Safety: read the product label, wear gloves and a mask, never mix chemicals on your own, keep them away from children and food, and confirm the dose with your local agriculture officer / KVK before use.",
    "mr": "⚠ सुरक्षितता: औषधाचे लेबल वाचा, हातमोजे व मास्क वापरा, स्वतःहून रसायने मिसळू नका, ती मुले व अन्नापासून दूर ठेवा आणि वापरण्यापूर्वी मात्रा स्थानिक कृषी अधिकारी / KVK कडून निश्चित करा.",
    "hi": "⚠ सुरक्षा: दवा का लेबल पढ़ें, दस्ताने व मास्क पहनें, खुद से रसायन न मिलाएं, उन्हें बच्चों और भोजन से दूर रखें और उपयोग से पहले मात्रा स्थानीय कृषि अधिकारी / KVK से पक्की करें.",
}

FALLBACK = {
    "en": "I can help with crops, fertilizers, irrigation, pests, diseases, soil and the farming season. Please ask in simple words, for example: \"When to sow soybean?\"",
    "mr": "मी पिके, खते, सिंचन, कीड, रोग, माती आणि हंगामाबद्दल मदत करू शकतो. कृपया सोप्या शब्दांत विचारा, उदा.: \"सोयाबीन कधी पेरावे?\"",
    "hi": "मैं फसलों, खाद, सिंचाई, कीट, रोग, मिट्टी और मौसम के बारे में मदद कर सकता हूं. कृपया आसान शब्दों में पूछें, जैसे: \"सोयाबीन कब बोएं?\"",
}

KB = [
    {
        "id": "greeting", "warn": False,
        "kw": ["hello", "hi", "hey", "namaste", "नमस्कार", "नमस्ते", "राम राम"],
        "a": {
            "en": "Namaste! How can I help with your farm today?",
            "mr": "नमस्कार! आज तुमच्या शेतीसाठी मी कशी मदत करू?",
            "hi": "नमस्ते! आज मैं आपके खेत में कैसे मदद करूं?",
        },
    },
    {
        "id": "fertilizer", "warn": True,
        "kw": ["fertilizer", "fertiliser", "urea", "dap", "npk", "manure", "compost", "खत", "युरिया", "शेणखत", "खाद", "उर्वरक", "यूरिया"],
        "a": {
            "en": "Apply fertilizer based on a soil test. Nitrogen (urea), phosphorus (DAP/SSP) and potash (MOP) needs differ by crop. Give nitrogen in 2–3 split doses instead of all at once, add farmyard manure/compost to improve the soil, and avoid applying just before heavy rain. Ask your KVK for a recommendation based on your Soil Health Card.",
            "mr": "खत मातीच्या चाचणीनुसार द्या. नत्र (युरिया), स्फुरद (डीएपी/एसएसपी) आणि पालाश (एमओपी) यांची गरज पिकानुसार वेगळी असते. नत्र एकदम न देता २-३ हप्त्यांत विभागून द्या, माती सुधारण्यासाठी शेणखत/कंपोस्ट वापरा आणि मोठ्या पावसापूर्वी खत देणे टाळा. मृदा आरोग्य पत्रिकेनुसार शिफारशीसाठी जवळच्या कृषी विज्ञान केंद्राशी (KVK) संपर्क साधा.",
            "hi": "मिट्टी की जांच के आधार पर खाद डालें. नाइट्रोजन (यूरिया), फॉस्फोरस (डीएपी/एसएसपी) और पोटाश (एमओपी) की जरूरत फसल के अनुसार अलग होती है. नाइट्रोजन को एक साथ न देकर 2-3 बार में बांटकर दें, मिट्टी सुधारने के लिए गोबर की खाद/कम्पोस्ट डालें और भारी बारिश से ठीक पहले खाद डालने से बचें. मृदा स्वास्थ्य कार्ड के अनुसार सलाह के लिए नजदीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें.",
        },
    },
    {
        "id": "irrigation", "warn": False,
        "kw": ["irrigation", "water", "drip", "watering", "सिंचन", "पाणी", "ठिबक", "पानी", "सिंचाई", "ड्रिप"],
        "a": {
            "en": "Water according to crop stage, not a fixed routine. Flowering and fruit/pod filling need the most water. Drip irrigation can save roughly 30–50% water in vegetables, cotton and sugarcane. Water early morning or evening, use mulch to cut evaporation, and never let water stand in the field because it rots roots.",
            "mr": "पाण्याची गरज पिकाच्या अवस्थेनुसार ठरवा, ठराविक वेळापत्रकानुसार नाही. फुलोरा आणि फळ/शेंगा भरण्याच्या काळात सर्वाधिक पाणी लागते. भाजीपाला, कापूस आणि ऊस यांमध्ये ठिबक सिंचनाने सुमारे ३०–५०% पाणी वाचू शकते. सकाळी लवकर किंवा संध्याकाळी पाणी द्या, बाष्पीभवन कमी करण्यासाठी आच्छादन (मल्चिंग) करा आणि शेतात पाणी साचू देऊ नका, कारण मुळे कुजतात.",
            "hi": "पानी फसल की अवस्था के अनुसार दें, तय रूटीन से नहीं. फूल आने और फल/फली भरने के समय सबसे ज्यादा पानी चाहिए. सब्जियों, कपास और गन्ने में ड्रिप सिंचाई से लगभग 30–50% पानी बच सकता है. सुबह जल्दी या शाम को सिंचाई करें, नमी बचाने के लिए मल्चिंग करें और खेत में पानी जमा न होने दें, इससे जड़ें सड़ती हैं.",
        },
    },
    {
        "id": "pest", "warn": True,
        "kw": ["pest", "insect", "pesticide", "aphid", "worm", "bollworm", "spray", "कीड", "किडी", "कीटकनाशक", "फवारणी", "अळी", "कीट", "कीटनाशक", "इल्ली", "छिड़काव"],
        "a": {
            "en": "First identify the pest and check how widespread it is. Start with yellow/blue sticky traps, pheromone traps and a 5% neem seed extract spray. Use chemical pesticides only when damage crosses the economic threshold, and only products recommended for your crop.",
            "mr": "आधी कीड ओळखा आणि प्रादुर्भाव किती आहे ते तपासा. सुरुवातीला पिवळे/निळे चिकट सापळे, कामगंध सापळे आणि ५% निंबोळी अर्काची फवारणी वापरा. रासायनिक कीटकनाशके फक्त नुकसान आर्थिक नुकसान पातळीच्या वर गेल्यावरच आणि तुमच्या पिकासाठी शिफारस केलेलीच वापरा.",
            "hi": "पहले कीट की पहचान करें और प्रकोप कितना है यह देखें. शुरुआत में पीले/नीले चिपचिपे ट्रैप, फेरोमोन ट्रैप और 5% नीम बीज अर्क का छिड़काव करें. रासायनिक कीटनाशक तभी इस्तेमाल करें जब नुकसान आर्थिक हानि स्तर से ऊपर हो और केवल अपनी फसल के लिए अनुशंसित दवा ही लें.",
        },
    },
    {
        "id": "disease", "warn": True,
        "kw": ["disease", "blight", "fungus", "fungal", "wilt", "leaf spot", "रोग", "बुरशी", "करपा", "मर", "फफूंद", "झुलसा", "बीमारी"],
        "a": {
            "en": "Spots, yellowing or wilting can come from fungus, bacteria, virus, pests or nutrient shortage. Remove badly affected leaves, avoid watering the leaves, rotate crops and keep the field clean. You can use the Crop Disease Detection page for a photo-based hint, but confirm with an agriculture officer before spraying.",
            "mr": "ठिपके, पिवळसरपणा किंवा सुकणे हे बुरशी, जिवाणू, विषाणू, कीड किंवा अन्नद्रव्यांच्या कमतरतेमुळे होऊ शकते. जास्त बाधित पाने काढा, पानांवर पाणी देणे टाळा, पीक फेरपालट करा आणि शेत स्वच्छ ठेवा. फोटोवरून अंदाजासाठी 'पीक रोग निदान' पान वापरू शकता, पण फवारणीपूर्वी कृषी अधिकाऱ्यांकडून खात्री करा.",
            "hi": "धब्बे, पीलापन या मुरझाना फफूंद, जीवाणु, विषाणु, कीट या पोषक तत्वों की कमी से हो सकता है. ज्यादा प्रभावित पत्ते हटाएं, पत्तों पर पानी देने से बचें, फसल चक्र अपनाएं और खेत साफ रखें. फोटो से अंदाजे के लिए 'फसल रोग पहचान' पेज देख सकते हैं, पर छिड़काव से पहले कृषि अधिकारी से पुष्टि करें.",
        },
    },
    {
        "id": "season", "warn": False,
        "kw": ["season", "kharif", "rabi", "sow", "sowing", "plant", "हंगाम", "खरीप", "रब्बी", "पेरणी", "पेरावे", "लागवड", "बुवाई", "मौसम"],
        "a": {
            "en": "Kharif (June–Oct, with the monsoon): soybean, cotton, tur, rice, maize. Rabi (Nov–Mar, cooler months): wheat, gram, jowar, onion. Summer (Apr–May, needs assured water): vegetables, watermelon, moong. Exact dates depend on rainfall and your area, so check with your local KVK.",
            "mr": "खरीप (जून–ऑक्टोबर, पावसाळ्यात): सोयाबीन, कापूस, तूर, भात, मका. रब्बी (नोव्हेंबर–मार्च, थंड हंगाम): गहू, हरभरा, ज्वारी, कांदा. उन्हाळी (एप्रिल–मे, खात्रीशीर पाणी हवे): भाजीपाला, टरबूज, मूग. नेमक्या तारखा पाऊस व तुमच्या भागावर अवलंबून असतात, म्हणून स्थानिक KVK कडून खात्री करा.",
            "hi": "खरीफ (जून–अक्टूबर, मानसून में): सोयाबीन, कपास, तुअर, धान, मक्का. रबी (नवंबर–मार्च, ठंडा मौसम): गेहूं, चना, ज्वार, प्याज. जायद/गर्मी (अप्रैल–मई, पक्का पानी चाहिए): सब्जियां, तरबूज, मूंग. सही तारीख बारिश और आपके क्षेत्र पर निर्भर है, इसलिए स्थानीय KVK से पूछें.",
        },
    },
    {
        "id": "soil", "warn": False,
        "kw": ["soil", "ph", "soil test", "माती", "मृदा", "मिट्टी", "जमीन"],
        "a": {
            "en": "Get your soil tested once every 2–3 years (free through the Soil Health Card scheme). Most crops grow well at pH 6–7.5. Add farmyard manure or compost every year, grow legumes in rotation, and avoid burning crop residue.",
            "mr": "२–३ वर्षांतून एकदा माती तपासून घ्या (मृदा आरोग्य पत्रिका योजनेतून मोफत). बहुतेक पिकांना pH ६–७.५ योग्य असतो. दरवर्षी शेणखत किंवा कंपोस्ट घाला, फेरपालटीत कडधान्ये घ्या आणि पिकाचे अवशेष जाळू नका.",
            "hi": "हर 2–3 साल में मिट्टी की जांच कराएं (मृदा स्वास्थ्य कार्ड योजना में निःशुल्क). ज्यादातर फसलें pH 6–7.5 पर अच्छी होती हैं. हर साल गोबर की खाद या कम्पोस्ट डालें, फसल चक्र में दलहन लें और फसल अवशेष न जलाएं.",
        },
    },
    {
        "id": "soybean_cotton", "warn": False,
        "kw": ["soybean", "cotton", "tur", "सोयाबीन", "कापूस", "तूर", "कपास", "तुअर"],
        "a": {
            "en": "Soybean and cotton are Kharif crops: sow only after good, steady monsoon rain (soil moist about 10 cm deep). Treat soybean seed before sowing, keep weeds down in the first 30–40 days, and watch for pink bollworm in cotton. Varieties and dates differ by region – confirm with your KVK.",
            "mr": "सोयाबीन आणि कापूस ही खरीप पिके आहेत: चांगला, सलग पाऊस झाल्यानंतरच (सुमारे १० सेमी खोल ओलावा) पेरणी करा. सोयाबीनला पेरणीपूर्वी बीजप्रक्रिया करा, पहिले ३०–४० दिवस तण नियंत्रित ठेवा आणि कापसात गुलाबी बोंडअळीवर लक्ष ठेवा. वाण व तारखा भागानुसार बदलतात – KVK कडून खात्री करा.",
            "hi": "सोयाबीन और कपास खरीफ फसलें हैं: अच्छी, लगातार बारिश के बाद ही बुवाई करें (लगभग 10 सेमी गहराई तक नमी). सोयाबीन का बीज उपचार करें, पहले 30–40 दिन खरपतवार रोकें और कपास में गुलाबी सुंडी पर नजर रखें. किस्में और तारीखें क्षेत्र अनुसार बदलती हैं – KVK से पूछें.",
        },
    },
    {
        "id": "vegetables", "warn": False,
        "kw": ["tomato", "onion", "potato", "brinjal", "vegetable", "टोमॅटो", "कांदा", "बटाटा", "वांगी", "भाजीपाला", "टमाटर", "प्याज", "आलू", "सब्जी"],
        "a": {
            "en": "Vegetables need well-drained soil and regular, even watering. Tomato: stake the plants and watch for blight in humid weather. Onion: stop watering 10–15 days before harvest and dry (cure) the bulbs well before storing. Rotate crops to reduce disease. Use the Market Price page to time your sale.",
            "mr": "भाजीपाल्याला पाण्याचा निचरा होणारी जमीन आणि नियमित, समान पाणी लागते. टोमॅटो: झाडांना आधार द्या आणि दमट हवेत करप्यावर लक्ष ठेवा. कांदा: काढणीच्या १०–१५ दिवस आधी पाणी थांबवा आणि साठवणीपूर्वी कांदा नीट वाळवा. रोग कमी करण्यासाठी पीक फेरपालट करा. विक्रीची वेळ ठरवण्यासाठी 'बाजारभाव अंदाज' पान वापरा.",
            "hi": "सब्जियों को जल निकास वाली मिट्टी और नियमित, समान पानी चाहिए. टमाटर: पौधों को सहारा दें और नमी वाले मौसम में झुलसा पर नजर रखें. प्याज: कटाई से 10–15 दिन पहले पानी बंद करें और भंडारण से पहले अच्छी तरह सुखाएं. रोग घटाने के लिए फसल चक्र अपनाएं. बिक्री का समय तय करने के लिए 'बाजार भाव अनुमान' पेज देखें.",
        },
    },
    {
        "id": "price", "warn": False,
        "kw": ["price", "market", "mandi", "rate", "sell", "भाव", "बाजार", "मंडी", "दर", "विक्री", "दाम", "बेच"],
        "a": {
            "en": "Open the Market Price Prediction page: pick the crop and market to see the recent trend and a 7-day estimate. Compare at least two nearby markets and subtract transport cost before deciding where to sell.",
            "mr": "'बाजारभाव अंदाज' पान उघडा: पीक व बाजार निवडून अलीकडील कल आणि ७ दिवसांचा अंदाज पहा. विक्रीचे ठिकाण ठरवण्यापूर्वी किमान दोन जवळच्या बाजारांची तुलना करा आणि वाहतूक खर्च वजा करा.",
            "hi": "'बाजार भाव अनुमान' पेज खोलें: फसल और बाजार चुनकर हाल का रुझान और 7 दिन का अनुमान देखें. बेचने की जगह तय करने से पहले कम से कम दो पास के बाजारों की तुलना करें और परिवहन खर्च घटाएं.",
        },
    },
]

_SPLIT = re.compile(r"[\s,.!?;:()\"'।]+")


def current_season(lang):
    m = date.today().month
    key = "kharif" if 6 <= m <= 10 else "rabi" if m >= 11 or m <= 3 else "summer"
    names = {
        "kharif": {"en": "Kharif", "mr": "खरीप", "hi": "खरीफ"},
        "rabi": {"en": "Rabi", "mr": "रब्बी", "hi": "रबी"},
        "summer": {"en": "Summer", "mr": "उन्हाळी", "hi": "जायद"},
    }
    return names[key][lang]


def _match(message):
    text = message.lower()
    tokens = set(t for t in _SPLIT.split(text) if t)
    best, best_score = None, 0
    for topic in KB:
        score = 0
        for kw in topic["kw"]:
            if " " in kw:
                hit = kw in text
            elif len(kw) <= 3:
                hit = kw in tokens
            else:
                hit = kw in text
            if hit:
                score += 1
        if score and topic["id"] in ("soybean_cotton", "vegetables"):
            score += 0.1  # crop-specific answers win ties
        if topic["id"] == "greeting" and score:
            score = 0.5  # only wins if nothing else matches
        if score > best_score:
            best, best_score = topic, score
    return best


def _llm_answer(message, lang, history):
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=key)
        names = {"en": "English", "mr": "Marathi", "hi": "Hindi"}
        system = (
            "You are a helpful farming assistant for small Indian farmers. Reply ONLY in "
            f"{names[lang]}, in simple short sentences. Give practical, region-aware advice about crops, "
            "fertilizers, irrigation, pests, diseases and seasons. Never give exact pesticide doses; "
            "tell the farmer to read the label and ask a local agriculture officer / KVK. "
            "If unsure, say so. Do not claim to diagnose diseases."
        )
        msgs = []
        for h in history[-6:]:
            msgs.append({"role": "user", "content": h["user_message"]})
            msgs.append({"role": "assistant", "content": h["bot_reply"]})
        msgs.append({"role": "user", "content": message})
        resp = client.messages.create(
            model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"),
            max_tokens=600, system=system, messages=msgs,
        )
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip() or None
    except Exception:
        return None


def answer(message, lang="en", history=None):
    """Returns (reply_text, source) where source is 'llm' or 'knowledge_base'."""
    lang = lang if lang in LANGS else "en"
    history = history or []
    topic = _match(message)

    reply = _llm_answer(message, lang, history)
    source = "llm"
    if reply is None:
        source = "knowledge_base"
        if topic is None:
            return FALLBACK[lang], source
        reply = topic["a"][lang]
        if topic["id"] == "season":
            labels = {"en": "Right now it is the", "mr": "सध्या सुरू असलेला हंगाम:", "hi": "अभी चल रहा मौसम:"}
            reply += f"\n\n{labels[lang]} {current_season(lang)}."
    needs_warn = (topic and topic["warn"]) or re.search(
        r"pesticide|fertili[sz]er|urea|spray|कीटकनाशक|फवारणी|खत|खाद|छिड़काव", message.lower())
    if needs_warn:
        reply += "\n\n" + WARN[lang]
    return reply, source
