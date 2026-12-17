"""Knowledge base for disease advice (written by hand, general guidance only)."""


def _d(name_en, name_mr, sym, prev, treat):
    return {
        "name": {"en": name_en, "mr": name_mr},
        "symptoms": {"en": sym[0], "mr": sym[1]},
        "prevention": {"en": prev[0], "mr": prev[1]},
        "treatment": {"en": treat[0], "mr": treat[1]},
    }


INFO = {
    "Tomato___Early_blight": _d(
        "Tomato – Early blight", "टोमॅटो – अर्ली ब्लाइट (लवकर येणारा करपा)",
        (["Brown spots with ring-like marks on older leaves", "Yellowing around spots; leaves may drop"],
         ["जुन्या पानांवर वर्तुळाकार रेषांचे तपकिरी ठिपके", "ठिपक्यांभोवती पिवळसरपणा; पाने गळू शकतात"]),
        (["Rotate crops every season; do not plant tomato/potato in the same plot again", "Remove infected leaves; water at the base, not on leaves"],
         ["दर हंगामात पीक फेरपालट करा; त्याच प्लॉटमध्ये पुन्हा टोमॅटो/बटाटा लावू नका", "बाधित पाने काढा; पानांवर नाही तर बुडाशी पाणी द्या"]),
        (["A protective fungicide (e.g. copper- or mancozeb-based) may be advised – ask your agriculture officer for the right product and dose", "Improve spacing and airflow"],
         ["संरक्षक बुरशीनाशक (उदा. तांबे- किंवा मॅन्कोझेब-आधारित) सुचवले जाऊ शकते – योग्य औषध व मात्रेसाठी कृषी अधिकाऱ्यांना विचारा", "झाडांमधील अंतर व हवा खेळती ठेवा"]),
    ),
    "Tomato___Late_blight": _d(
        "Tomato – Late blight", "टोमॅटो – लेट ब्लाइट (उशिरा येणारा करपा)",
        (["Large dark, water-soaked patches on leaves and stems", "White fuzzy growth under leaves in humid weather; firm brown patches on fruit"],
         ["पाने व खोडावर मोठे गडद, पाणथळ डाग", "दमट हवामानात पानांखाली पांढरी बुरशी; फळांवर कडक तपकिरी डाग"]),
        (["Avoid overhead irrigation; do not leave the field waterlogged", "Destroy badly infected plants away from the field"],
         ["वरून सिंचन टाळा; शेतात पाणी साचू देऊ नका", "जास्त बाधित झाडे शेतापासून दूर नष्ट करा"]),
        (["This disease spreads fast in cool, wet weather – contact an agriculture officer / KVK quickly for a recommended fungicide and dose"],
         ["थंड व ओल्या हवामानात हा रोग झपाट्याने पसरतो – शिफारस केलेले बुरशीनाशक व मात्रेसाठी लगेच कृषी अधिकारी / KVK शी संपर्क साधा"]),
    ),
    "Potato___Late_blight": _d(
        "Potato – Late blight", "बटाटा – लेट ब्लाइट (उशिरा येणारा करपा)",
        (["Dark brown patches on leaf edges that spread quickly", "Tubers may show brown, dry rot"],
         ["पानांच्या कडांवर गडद तपकिरी डाग जे वेगाने पसरतात", "कंदांवर तपकिरी, कोरडी कूज दिसू शकते"]),
        (["Use healthy certified seed tubers", "Earth up the plants well; avoid waterlogging"],
         ["निरोगी प्रमाणित बियाणे कंद वापरा", "झाडांना चांगली भर द्या; पाणी साचू देऊ नका"]),
        (["Show the crop to an agriculture officer / KVK for a recommended spray schedule; do not wait, spread can be quick"],
         ["शिफारस केलेल्या फवारणी वेळापत्रकासाठी पीक कृषी अधिकारी / KVK ला दाखवा; थांबू नका, प्रसार वेगाने होऊ शकतो"]),
    ),
    "Tomato___healthy": _d(
        "Tomato – looks healthy", "टोमॅटो – निरोगी दिसते",
        (["No clear disease signs seen in this photo"], ["या फोटोत रोगाची स्पष्ट लक्षणे दिसत नाहीत"]),
        (["Keep checking leaves weekly; keep the field clean", "Balanced fertilizer and proper watering"],
         ["दर आठवड्याला पाने तपासा; शेत स्वच्छ ठेवा", "संतुलित खत व योग्य पाणी द्या"]),
        (["No treatment needed. If you still see problems, consult an expert"], ["उपचार आवश्यक नाही. तरीही अडचण दिसल्यास तज्ज्ञांचा सल्ला घ्या"]),
    ),
}

GENERIC = _d(
    "Unknown / not in guide", "अज्ञात / मार्गदर्शिकेत नाही",
    (["Spots, yellowing or wilting can have many causes: fungus, bacteria, virus, pests or nutrient shortage"],
     ["ठिपके, पिवळसरपणा किंवा सुकणे यांची अनेक कारणे असू शकतात: बुरशी, जिवाणू, विषाणू, कीड किंवा अन्नद्रव्यांची कमतरता"]),
    (["Remove badly affected leaves, keep the field clean, avoid waterlogging"],
     ["जास्त बाधित पाने काढा, शेत स्वच्छ ठेवा, पाणी साचू देऊ नका"]),
    (["Take the plant or a clear photo to your nearest KVK / agriculture officer before spraying"],
     ["फवारणीपूर्वी रोपटे किंवा स्पष्ट फोटो जवळच्या KVK / कृषी अधिकाऱ्याकडे घेऊन जा"]),
)


def get_info(label, lang="en"):
    entry = INFO.get(label, GENERIC)
    if label not in INFO:
        pretty = label.replace("___", " – ").replace("_", " ")
        name = pretty
    else:
        name = entry["name"][lang]
    return {
        "name": name,
        "symptoms": entry["symptoms"][lang],
        "prevention": entry["prevention"][lang],
        "treatment": entry["treatment"][lang],
        "known": label in INFO,
    }
