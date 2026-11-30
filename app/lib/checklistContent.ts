export interface ChecklistSection {
  key: "home" | "vehicle" | "documents" | "power" | "water";
  items_en: string[];
  items_ta: string[];
}

// General monsoon/flood preparedness guidance, consistent with standard
// public advice from India's National Disaster Management Authority (NDMA)
// and state disaster management authorities. Not a verbatim quote of any
// single document -- treat as general guidance, not an official notice.
export const CHECKLIST_SOURCE_NOTE_EN =
  "General guidance consistent with NDMA (National Disaster Management Authority) flood preparedness advice. Not a verbatim official notice -- check www.ndma.gov.in for current official guidance.";
export const CHECKLIST_SOURCE_NOTE_TA =
  "தேசிய பேரிடர் மேலாண்மை ஆணையத்தின் (NDMA) வெள்ள தயார்நிலை வழிகாட்டுதலுடன் ஒத்துப்போகும் பொதுவான வழிகாட்டுதல். இது ஒரு அதிகாரப்பூர்வ அறிவிப்பின் சொல்லுக்கு சொல் மேற்கோள் அல்ல -- தற்போதைய வழிகாட்டுதலுக்கு www.ndma.gov.in ஐப் பார்க்கவும்.";

export const CHECKLISTS: ChecklistSection[] = [
  {
    key: "home",
    items_en: [
      "Clear roof drains, balcony outlets, and the area around your main door before the monsoon starts.",
      "Keep sandbags or cloth bundles ready to block water at door thresholds.",
      "Move valuables, electrical switchboards, and stored grain above likely flood height if your ground floor has flooded before.",
      "Know your building's highest safe point and the fastest route to it.",
      "Keep a basic first-aid kit, torch, and spare batteries accessible, not stored at floor level.",
    ],
    items_ta: [
      "மழைக்காலம் தொடங்குவதற்கு முன் கூரை வடிகால்கள், பால்கனி வெளியேற்றங்கள், முன் கதவு சுற்றுப்புறத்தை சுத்தம் செய்யவும்.",
      "கதவு வாசல்களில் நீரைத் தடுக்க மணல் பைகள் அல்லது துணி மூட்டைகளை தயாராக வைக்கவும்.",
      "உங்கள் தரைத் தளம் முன்பு வெள்ளத்தில் மூழ்கியிருந்தால், மதிப்புமிக்க பொருட்கள், மின் சுவிட்ச் போர்டுகள், சேமித்த உணவு தானியங்களை சாத்தியமான வெள்ள உயரத்திற்கு மேல் நகர்த்தவும்.",
      "உங்கள் கட்டிடத்தின் மிக உயரமான பாதுகாப்பான இடத்தையும் அதற்கான வேகமான வழியையும் தெரிந்து கொள்ளுங்கள்.",
      "அடிப்படை முதலுதவி பெட்டி, டார்ச் லைட், கூடுதல் பேட்டரிகளை தரை மட்டத்தில் வைக்காமல் எளிதில் எடுக்கும் இடத்தில் வைக்கவும்.",
    ],
  },
  {
    key: "vehicle",
    items_en: [
      "Avoid driving or riding through flowing or standing water more than a few centimetres deep -- it is often deeper than it looks and can hide open drains.",
      "Keep your vehicle's fuel tank reasonably full during heavy-rain warnings.",
      "If your vehicle stalls in water, do not restart the engine -- get it towed and inspected.",
      "Park on higher ground when heavy rain is forecast, away from low-lying roads and underpasses.",
    ],
    items_ta: [
      "சில சென்டிமீட்டர்களுக்கு மேல் ஆழமுள்ள ஓடும் அல்லது தேங்கிய நீரில் வண்டி ஓட்டுவதை தவிர்க்கவும் -- இது பார்ப்பதை விட ஆழமாக இருக்கலாம், திறந்த வடிகால்களை மறைக்கலாம்.",
      "கனமழை எச்சரிக்கையின் போது உங்கள் வாகனத்தின் எரிபொருள் தொட்டியை நியாயமான அளவு நிரப்பி வைக்கவும்.",
      "உங்கள் வாகனம் நீரில் நின்றுவிட்டால், இயந்திரத்தை மீண்டும் தொடங்க வேண்டாம் -- அதை இழுத்துச் சென்று பரிசோதிக்கவும்.",
      "கனமழை முன்னறிவிக்கப்பட்டால், தாழ்வான சாலைகள் மற்றும் அடிப்பாதைகளுக்கு விலகி உயரமான இடத்தில் வாகனத்தை நிற்கவும்.",
    ],
  },
  {
    key: "documents",
    items_en: [
      "Keep photocopies or phone photos of ID, property, and insurance documents in a separate, water-safe location (e.g. a cloud folder or a relative's house).",
      "Store originals in a sealed waterproof bag or box, raised off the floor.",
      "Note your insurance policy numbers and claim helpline separately from the documents themselves.",
    ],
    items_ta: [
      "அடையாள, சொத்து, காப்பீட்டு ஆவணங்களின் நகல்கள் அல்லது புகைப்படங்களை ஒரு தனி, நீர்பாதிப்பில்லாத இடத்தில் (எ.கா. கிளவுட் கோப்புறை அல்லது உறவினர் வீடு) வைக்கவும்.",
      "மூலப் பிரதிகளை தரையிலிருந்து உயரத்தில், சீல் செய்யப்பட்ட நீர்ப்புகா பையில் அல்லது பெட்டியில் வைக்கவும்.",
      "உங்கள் காப்பீட்டு பாலிசி எண்களையும் கோரிக்கை உதவி எண்ணையும் ஆவணங்களிலிருந்து தனியாக குறித்து வைக்கவும்.",
    ],
  },
  {
    key: "power",
    items_en: [
      "Switch off the main electrical supply if water enters your home -- water and electricity together are a serious shock/fire risk.",
      "Keep a charged power bank and, if possible, a torch that doesn't rely on mains power.",
      "Do not touch switchboards, wires, or electrical appliances with wet hands or while standing in water.",
    ],
    items_ta: [
      "உங்கள் வீட்டில் நீர் நுழைந்தால் முதன்மை மின்சாரத்தை துண்டிக்கவும் -- நீரும் மின்சாரமும் சேர்ந்தால் மிகக் கடுமையான ஷாக்/தீ ஆபத்து.",
      "சார்ஜ் செய்யப்பட்ட பவர் பேங்க், முடிந்தால் மின்சாரம் தேவையில்லாத டார்ச் லைட்டை வைத்திருங்கள்.",
      "ஈரமான கைகளுடன் அல்லது நீரில் நின்றபடி சுவிட்ச் போர்டுகள், வயர்கள், மின் சாதனங்களைத் தொடவேண்டாம்.",
    ],
  },
  {
    key: "water",
    items_en: [
      "Store at least a few days of drinking water in clean, covered containers before heavy rain is forecast.",
      "Treat any water that may have mixed with floodwater as unsafe -- boil or use a certified purification method before drinking.",
      "Avoid wading through floodwater barefoot or with open wounds; it often carries sewage and contaminants.",
    ],
    items_ta: [
      "கனமழை முன்னறிவிக்கப்படுவதற்கு முன் சுத்தமான, மூடிய பாத்திரங்களில் குறைந்தது சில நாட்களுக்கான குடிநீரை சேமித்து வைக்கவும்.",
      "வெள்ள நீருடன் கலந்திருக்கக்கூடிய எந்த நீரையும் பாதுகாப்பற்றதாகக் கருதி -- குடிப்பதற்கு முன் கொதிக்க வைக்கவும் அல்லது அங்கீகரிக்கப்பட்ட சுத்திகரிப்பு முறையைப் பயன்படுத்தவும்.",
      "காலணி இல்லாமல் அல்லது திறந்த காயங்களுடன் வெள்ள நீரில் நடப்பதை தவிர்க்கவும்; இதில் பெரும்பாலும் கழிவுநீரும் கலப்படங்களும் இருக்கும்.",
    ],
  },
];
