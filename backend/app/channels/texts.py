"""What the bot says, in each language. Only fixed wording lives here: every amount, date, name

and bill number is filled in by code. The ta, kn and hi wording is not yet checked by a native
speaker. Nothing here may say that credit is or is not allowed (non-negotiable 6)."""

# ruff: noqa: E501
# (sentences in four languages, one per line)

LANGUAGES = {"en": "English", "ta": "தமிழ்", "kn": "ಕನ್ನಡ", "hi": "हिन्दी"}

# key: (en, ta, kn, hi)
_T: dict[str, tuple[str, str, str, str]] = {
    "link_first": (
        "Link your account first: open the LedgerGuard app and choose Connect Telegram.",
        "முதலில் உங்கள் கணக்கை இணைக்கவும்: LedgerGuard செயலியைத் திறந்து Connect Telegram என்பதைத் தேர்ந்தெடுக்கவும்.",
        "ಮೊದಲು ನಿಮ್ಮ ಖಾತೆಯನ್ನು ಜೋಡಿಸಿ: LedgerGuard ಆ್ಯಪ್ ತೆರೆದು Connect Telegram ಆಯ್ಕೆಮಾಡಿ.",
        "पहले अपना खाता जोड़ें: LedgerGuard ऐप खोलें और Connect Telegram चुनें।",
    ),
    "bad_code": (
        "That link has expired or was already used. Get a new one from the app.",
        "அந்த இணைப்பு காலாவதியானது அல்லது ஏற்கனவே பயன்படுத்தப்பட்டது. செயலியில் புதியதைப் பெறவும்.",
        "ಆ ಲಿಂಕ್ ಅವಧಿ ಮುಗಿದಿದೆ ಅಥವಾ ಈಗಾಗಲೇ ಬಳಸಲಾಗಿದೆ. ಆ್ಯಪ್‌ನಿಂದ ಹೊಸದನ್ನು ಪಡೆಯಿರಿ.",
        "वह लिंक पुराना हो गया है या इस्तेमाल हो चुका है। ऐप से नया लिंक लें।",
    ),
    "linked": (
        "Linked: {name}, {business}. This is sample data.",
        "இணைக்கப்பட்டது: {name}, {business}. இது மாதிரித் தரவு.",
        "ಜೋಡಿಸಲಾಗಿದೆ: {name}, {business}. ಇದು ಮಾದರಿ ದತ್ತಾಂಶ.",
        "जुड़ गया: {name}, {business}। यह नमूना डेटा है।",
    ),
    "unlinked": (
        "Disconnected. I will not send anything more.",
        "துண்டிக்கப்பட்டது. இனி எதுவும் அனுப்ப மாட்டேன்.",
        "ಸಂಪರ್ಕ ಕಡಿತಗೊಂಡಿದೆ. ಇನ್ನು ಏನನ್ನೂ ಕಳುಹಿಸುವುದಿಲ್ಲ.",
        "अलग कर दिया। अब मैं कुछ नहीं भेजूँगा।",
    ),
    "help": (
        "/numbers – this month's four numbers\n/needs – what needs you\n/bills – latest bills\n/why 0457 – why, for a bill (or /why 1 after /needs)\n/ask – ask about your records\n/lang – language\n/day 14 Dec – look at another date (this chat only)\n/stop – disconnect\n\nSend a photo or PDF of a bill to add it. Sending it as a file reads better.",
        "/numbers – இந்த மாதத்தின் நான்கு எண்கள்\n/needs – உங்கள் கவனம் தேவை\n/bills – சமீபத்திய பில்கள்\n/why 0457 – ஒரு பில் பற்றி ஏன் (அல்லது /needs பிறகு /why 1)\n/ask – உங்கள் பதிவுகள் பற்றிக் கேளுங்கள்\n/lang – மொழி\n/day 14 Dec – வேறு தேதியைப் பார்க்க (இந்த உரையாடலில் மட்டும்)\n/stop – துண்டிக்க\n\nபில்லைச் சேர்க்க அதன் புகைப்படம் அல்லது PDF அனுப்பவும். கோப்பாக அனுப்பினால் நன்றாகப் படிக்க முடியும்.",
        "/numbers – ಈ ತಿಂಗಳ ನಾಲ್ಕು ಸಂಖ್ಯೆಗಳು\n/needs – ನೀವು ನೋಡಬೇಕಾದವು\n/bills – ಇತ್ತೀಚಿನ ಬಿಲ್‌ಗಳು\n/why 0457 – ಒಂದು ಬಿಲ್ ಬಗ್ಗೆ ಏಕೆ (ಅಥವಾ /needs ನಂತರ /why 1)\n/ask – ನಿಮ್ಮ ದಾಖಲೆಗಳ ಬಗ್ಗೆ ಕೇಳಿ\n/lang – ಭಾಷೆ\n/day 14 Dec – ಬೇರೆ ದಿನಾಂಕ ನೋಡಿ (ಈ ಚಾಟ್‌ಗೆ ಮಾತ್ರ)\n/stop – ಸಂಪರ್ಕ ಕಡಿತ\n\nಬಿಲ್ ಸೇರಿಸಲು ಅದರ ಫೋಟೋ ಅಥವಾ PDF ಕಳುಹಿಸಿ. ಫೈಲ್ ಆಗಿ ಕಳುಹಿಸಿದರೆ ಚೆನ್ನಾಗಿ ಓದಬಹುದು.",
        "/numbers – इस महीने की चार संख्याएँ\n/needs – आपके लिए काम\n/bills – हाल के बिल\n/why 0457 – किसी बिल का कारण (या /needs के बाद /why 1)\n/ask – अपने रिकॉर्ड के बारे में पूछें\n/lang – भाषा\n/day 14 Dec – दूसरी तारीख देखें (सिर्फ़ इस चैट में)\n/stop – अलग करें\n\nबिल जोड़ने के लिए उसकी फ़ोटो या PDF भेजें। फ़ाइल के रूप में भेजें तो बेहतर पढ़ा जाता है।",
    ),
    "header": (
        "{business} · as of {date} · sample data",
        "{business} · {date} நிலவரம் · மாதிரித் தரவு",
        "{business} · {date} ರಂತೆ · ಮಾದರಿ ದತ್ತಾಂಶ",
        "{business} · {date} तक · नमूना डेटा",
    ),
    "not_run": (
        "Kaaval has not run its checks up to this date yet. Open this date in the web demo to see them.",
        "Kaaval இந்தத் தேதி வரையிலான சோதனைகளை இன்னும் செய்யவில்லை. அவற்றைக் காண இணைய டெமோவில் இந்தத் தேதியைத் திறக்கவும்.",
        "Kaaval ಈ ದಿನಾಂಕದವರೆಗಿನ ಪರಿಶೀಲನೆಗಳನ್ನು ಇನ್ನೂ ನಡೆಸಿಲ್ಲ. ಅವುಗಳನ್ನು ನೋಡಲು ವೆಬ್ ಡೆಮೊದಲ್ಲಿ ಈ ದಿನಾಂಕ ತೆರೆಯಿರಿ.",
        "Kaaval ने इस तारीख तक की जाँच अभी नहीं की है। उन्हें देखने के लिए वेब डेमो में यह तारीख खोलें।",
    ),
    "numbers": (
        "Month {period}\nTax collected on sales: {collected}\nCredit confirmed: {credit}\nStuck: {stuck}\nTo pay by {pay_by}: {to_pay}\n{basis}",
        "மாதம் {period}\nவிற்பனையில் வசூலித்த வரி: {collected}\nஉறுதியான கிரெடிட்: {credit}\nசிக்கியுள்ளது: {stuck}\n{pay_by}-க்குள் செலுத்த வேண்டியது: {to_pay}\n{basis}",
        "ತಿಂಗಳು {period}\nಮಾರಾಟದಲ್ಲಿ ಸಂಗ್ರಹಿಸಿದ ತೆರಿಗೆ: {collected}\nದೃಢಪಟ್ಟ ಕ್ರೆಡಿಟ್: {credit}\nಸಿಲುಕಿರುವುದು: {stuck}\n{pay_by} ಒಳಗೆ ಪಾವತಿಸಬೇಕಾದದ್ದು: {to_pay}\n{basis}",
        "महीना {period}\nबिक्री पर लिया गया टैक्स: {collected}\nपक्का क्रेडिट: {credit}\nअटका हुआ: {stuck}\n{pay_by} तक देना है: {to_pay}\n{basis}",
    ),
    "basis_estimate": (
        "Estimate: the final government list (GSTR-2B) is not in yet.",
        "மதிப்பீடு: இறுதி அரசுப் பட்டியல் (GSTR-2B) இன்னும் வரவில்லை.",
        "ಅಂದಾಜು: ಅಂತಿಮ ಸರ್ಕಾರಿ ಪಟ್ಟಿ (GSTR-2B) ಇನ್ನೂ ಬಂದಿಲ್ಲ.",
        "अनुमान: अंतिम सरकारी सूची (GSTR-2B) अभी नहीं आई है।",
    ),
    "basis_final": (
        "Based on the final government list (GSTR-2B).",
        "இறுதி அரசுப் பட்டியலின் (GSTR-2B) அடிப்படையில்.",
        "ಅಂತಿಮ ಸರ್ಕಾರಿ ಪಟ್ಟಿ (GSTR-2B) ಆಧರಿಸಿ.",
        "अंतिम सरकारी सूची (GSTR-2B) के आधार पर।",
    ),
    "nothing_needed": (
        "Nothing needs you right now.",
        "இப்போது உங்கள் கவனம் தேவைப்படுவது எதுவும் இல்லை.",
        "ಈಗ ನೀವು ಮಾಡಬೇಕಾದದ್ದು ಏನೂ ಇಲ್ಲ.",
        "अभी आपके लिए कोई काम नहीं है।",
    ),
    "send_chase": (
        "A reminder to the supplier is ready. Approve it?",
        "சப்ளையருக்கு நினைவூட்டல் தயார். ஒப்புதல் அளிக்கவா?",
        "ಪೂರೈಕೆದಾರರಿಗೆ ನೆನಪೋಲೆ ಸಿದ್ಧವಾಗಿದೆ. ಒಪ್ಪುತ್ತೀರಾ?",
        "सप्लायर को याद दिलाने का संदेश तैयार है। मंज़ूर करें?",
    ),
    "ims_action": (
        "A record in the government list needs your decision.",
        "அரசுப் பட்டியலில் உள்ள ஒரு பதிவுக்கு உங்கள் முடிவு தேவை.",
        "ಸರ್ಕಾರಿ ಪಟ್ಟಿಯ ಒಂದು ದಾಖಲೆಗೆ ನಿಮ್ಮ ನಿರ್ಧಾರ ಬೇಕು.",
        "सरकारी सूची की एक प्रविष्टि पर आपका फ़ैसला चाहिए।",
    ),
    "upload_needed": (
        "A government file needs to be uploaded in the app.",
        "ஒரு அரசுக் கோப்பைச் செயலியில் பதிவேற்ற வேண்டும்.",
        "ಒಂದು ಸರ್ಕಾರಿ ಫೈಲ್ ಅನ್ನು ಆ್ಯಪ್‌ನಲ್ಲಿ ಅಪ್‌ಲೋಡ್ ಮಾಡಬೇಕು.",
        "एक सरकारी फ़ाइल ऐप में अपलोड करनी है।",
    ),
    "remember_rule": (
        "Shall Kaaval remember this rule?",
        "Kaaval இந்த விதியை நினைவில் வைக்கட்டுமா?",
        "Kaaval ಈ ನಿಯಮವನ್ನು ನೆನಪಿಟ್ಟುಕೊಳ್ಳಲೇ?",
        "क्या Kaaval यह नियम याद रखे?",
    ),
    "close_case": (
        "A case is ready to close in the app.",
        "ஒரு வழக்கு செயலியில் முடிக்கத் தயாராக உள்ளது.",
        "ಒಂದು ಪ್ರಕರಣ ಆ್ಯಪ್‌ನಲ್ಲಿ ಮುಚ್ಚಲು ಸಿದ್ಧವಾಗಿದೆ.",
        "एक मामला ऐप में बंद करने के लिए तैयार है।",
    ),
    "q_use": (
        "Are these goods for sale, or for the shop floor?",
        "இந்தப் பொருட்கள் விற்பனைக்கா, கடைத் தரைக்கா?",
        "ಈ ಸರಕು ಮಾರಾಟಕ್ಕೋ, ಅಂಗಡಿಯ ನೆಲಕ್ಕೋ?",
        "यह सामान बेचने के लिए है, या दुकान के फ़र्श के लिए?",
    ),
    "q_gstin": (
        "The GSTIN on this bill fails its check. Is it printed wrong, or was it read wrong?",
        "இந்த பில்லின் GSTIN சரிபார்ப்பில் தோல்வியடைகிறது. அது தவறாக அச்சிடப்பட்டதா, தவறாகப் படிக்கப்பட்டதா?",
        "ಈ ಬಿಲ್‌ನ GSTIN ಪರಿಶೀಲನೆಯಲ್ಲಿ ವಿಫಲವಾಗಿದೆ. ಅದು ತಪ್ಪಾಗಿ ಮುದ್ರಿತವಾಗಿದೆಯೇ, ತಪ್ಪಾಗಿ ಓದಲಾಗಿದೆಯೇ?",
        "इस बिल का GSTIN जाँच में गलत निकला। यह गलत छपा है, या गलत पढ़ा गया?",
    ),
    "confirm_match": (
        "Is the government record the same purchase as this bill?",
        "அரசுப் பதிவும் இந்த பில்லும் ஒரே கொள்முதலா?",
        "ಸರ್ಕಾರಿ ದಾಖಲೆಯೂ ಈ ಬಿಲ್ಲೂ ಒಂದೇ ಖರೀದಿಯೇ?",
        "क्या सरकारी प्रविष्टि और यह बिल एक ही खरीद हैं?",
    ),
    "a_for_sale": ("For sale", "விற்பனைக்கு", "ಮಾರಾಟಕ್ಕೆ", "बेचने के लिए"),
    "a_shop_floor": ("Shop floor", "கடைத் தரைக்கு", "ಅಂಗಡಿ ನೆಲಕ್ಕೆ", "दुकान के फ़र्श के लिए"),
    "a_printed_wrong": ("Printed wrong", "தவறாக அச்சு", "ತಪ್ಪು ಮುದ್ರಣ", "गलत छपा"),
    "a_read_wrong": ("Read wrong", "தவறாகப் படிப்பு", "ತಪ್ಪಾಗಿ ಓದಿದೆ", "गलत पढ़ा"),
    "a_same": ("Same", "ஒன்றே", "ಒಂದೇ", "एक ही"),
    "a_different": ("Different", "வேறு", "ಬೇರೆ", "अलग"),
    "approve": ("Approve", "ஒப்புதல்", "ಒಪ್ಪಿಗೆ", "मंज़ूर"),
    "skip": ("Skip", "தவிர்", "ಬಿಡಿ", "छोड़ें"),
    "why": ("Why?", "ஏன்?", "ಏಕೆ?", "क्यों?"),
    "recorded": (
        "Recorded: {name}, {date} at {time}.",
        "பதிவானது: {name}, {date}, {time}.",
        "ದಾಖಲಾಗಿದೆ: {name}, {date}, {time}.",
        "दर्ज हुआ: {name}, {date}, {time}।",
    ),
    "refused": (
        "Not done: {reason}",
        "செய்யப்படவில்லை: {reason}",
        "ಮಾಡಲಾಗಿಲ್ಲ: {reason}",
        "नहीं हुआ: {reason}",
    ),
    "gone": (
        "That is no longer open. Send /needs for the current list.",
        "அது இனி நிலுவையில் இல்லை. தற்போதைய பட்டியலுக்கு /needs அனுப்பவும்.",
        "ಅದು ಈಗ ಬಾಕಿಯಿಲ್ಲ. ಈಗಿನ ಪಟ್ಟಿಗೆ /needs ಕಳುಹಿಸಿ.",
        "वह अब बाकी नहीं है। ताज़ा सूची के लिए /needs भेजें।",
    ),
    "bills": ("Latest bills", "சமீபத்திய பில்கள்", "ಇತ್ತೀಚಿನ ಬಿಲ್‌ಗಳು", "हाल के बिल"),
    "no_bills": ("No bills yet.", "இன்னும் பில்கள் இல்லை.", "ಇನ್ನೂ ಬಿಲ್‌ಗಳಿಲ್ಲ.", "अभी कोई बिल नहीं।"),
    "attention": ("needs attention", "கவனம் தேவை", "ಗಮನ ಬೇಕು", "ध्यान चाहिए"),
    "why_usage": (
        "Send /why with a bill number, like /why 0457. Or send /needs, then /why 1.",
        "/why உடன் பில் எண்ணை அனுப்பவும், எ.கா. /why 0457. அல்லது /needs, பிறகு /why 1.",
        "/why ಜೊತೆ ಬಿಲ್ ಸಂಖ್ಯೆ ಕಳುಹಿಸಿ, ಉದಾ. /why 0457. ಅಥವಾ /needs, ನಂತರ /why 1.",
        "/why के साथ बिल नंबर भेजें, जैसे /why 0457। या /needs, फिर /why 1।",
    ),
    "why_nothing": (
        "Nothing has been flagged or done about bill {number} as of this date.",
        "இந்தத் தேதி வரை பில் {number} பற்றி எதுவும் குறிக்கப்படவோ செய்யப்படவோ இல்லை.",
        "ಈ ದಿನಾಂಕದವರೆಗೆ ಬಿಲ್ {number} ಬಗ್ಗೆ ಏನನ್ನೂ ಗುರುತಿಸಿಲ್ಲ ಅಥವಾ ಮಾಡಿಲ್ಲ.",
        "इस तारीख तक बिल {number} के बारे में कुछ चिह्नित या किया नहीं गया है।",
    ),
    "send_it": (
        "Approved. Send it from your own WhatsApp with the link below, then tap the button.",
        "ஒப்புதல் ஆனது. கீழே உள்ள இணைப்பில் உங்கள் WhatsApp-இலிருந்து அனுப்பி, பொத்தானை அழுத்தவும்.",
        "ಒಪ್ಪಿಗೆಯಾಗಿದೆ. ಕೆಳಗಿನ ಲಿಂಕ್‌ನಿಂದ ನಿಮ್ಮ WhatsApp ಮೂಲಕ ಕಳುಹಿಸಿ, ನಂತರ ಬಟನ್ ಒತ್ತಿ.",
        "मंज़ूर हो गया। नीचे के लिंक से अपने WhatsApp से भेजें, फिर बटन दबाएँ।",
    ),
    "i_sent_it": ("I sent it", "அனுப்பிவிட்டேன்", "ಕಳುಹಿಸಿದೆ", "भेज दिया"),
    "ask_usage": (
        "Send your question after /ask, for example: /ask how much tax do I have to pay?",
        "/ask என்பதற்குப் பிறகு உங்கள் கேள்வியை அனுப்பவும், எ.கா. /ask எவ்வளவு வரி கட்ட வேண்டும்?",
        "/ask ನಂತರ ನಿಮ್ಮ ಪ್ರಶ್ನೆ ಕಳುಹಿಸಿ, ಉದಾ. /ask ಎಷ್ಟು ತೆರಿಗೆ ಕಟ್ಟಬೇಕು?",
        "/ask के बाद अपना सवाल भेजें, जैसे: /ask कितना टैक्स भरना है?",
    ),
    "ai_written": ("(Written by AI. The figures come from your records.)", "(AI எழுதியது. எண்கள் உங்கள் பதிவுகளில் இருந்து.)", "(AI ಬರೆದದ್ದು. ಅಂಕಿಗಳು ನಿಮ್ಮ ದಾಖಲೆಗಳಿಂದ.)", "(AI ने लिखा है। आँकड़े आपके रिकॉर्ड से हैं।)"),
    "from_records": ("From your records:", "உங்கள் பதிவுகளில் இருந்து:", "ನಿಮ್ಮ ದಾಖಲೆಗಳಿಂದ:", "आपके रिकॉर्ड से:"),
    "waiting_more": (
        "{count} more waiting: /needs",
        "இன்னும் {count} காத்திருக்கின்றன: /needs",
        "ಇನ್ನೂ {count} ಕಾಯುತ್ತಿವೆ: /needs",
        "{count} और बाकी: /needs",
    ),
    "means_p-chase-r1-01": (
        "What it says: asks {supplier} to add bill {number} ({total}) to their GSTR-1 by {date}.",
        "இதன் பொருள்: பில் {number} ({total})-ஐ {date}-க்குள் GSTR-1-இல் சேர்க்கும்படி {supplier}-இடம் கேட்கிறது.",
        "ಇದರ ಅರ್ಥ: ಬಿಲ್ {number} ({total}) ಅನ್ನು {date} ರೊಳಗೆ GSTR-1 ನಲ್ಲಿ ಸೇರಿಸಲು {supplier} ಅವರನ್ನು ಕೇಳುತ್ತದೆ.",
        "इसका मतलब: {supplier} से कहा गया है कि बिल {number} ({total}) को {date} तक GSTR-1 में जोड़ें।",
    ),
    "means_p-chase-r2-01": (
        "What it says: a second reminder asking {supplier} to add bill {number} ({total}) to their GSTR-1 by {date}.",
        "இதன் பொருள்: இரண்டாவது நினைவூட்டல். பில் {number} ({total})-ஐ {date}-க்குள் GSTR-1-இல் சேர்க்கும்படி {supplier}-இடம் கேட்கிறது.",
        "ಇದರ ಅರ್ಥ: ಎರಡನೇ ನೆನಪೋಲೆ. ಬಿಲ್ {number} ({total}) ಅನ್ನು {date} ರೊಳಗೆ GSTR-1 ನಲ್ಲಿ ಸೇರಿಸಲು {supplier} ಅವರನ್ನು ಕೇಳುತ್ತದೆ.",
        "इसका मतलब: दूसरी याद दिलाने वाली चिट्ठी। {supplier} से कहा गया है कि बिल {number} ({total}) को {date} तक GSTR-1 में जोड़ें।",
    ),
    "means_p-corrected-bill-01": (
        "What it says: asks {supplier} for a corrected bill {number}, because the GSTIN printed on it fails its check.",
        "இதன் பொருள்: பில் {number}-இல் அச்சிடப்பட்ட GSTIN தவறாக இருப்பதால், {supplier}-இடம் திருத்திய பில் கேட்கிறது.",
        "ಇದರ ಅರ್ಥ: ಬಿಲ್ {number} ನಲ್ಲಿ ಮುದ್ರಿಸಿದ GSTIN ತಪ್ಪಾಗಿರುವುದರಿಂದ, {supplier} ಅವರಿಂದ ಸರಿಪಡಿಸಿದ ಬಿಲ್ ಕೇಳುತ್ತದೆ.",
        "इसका मतलब: बिल {number} पर छपा GSTIN गलत होने से {supplier} से सही बिल माँगा गया है।",
    ),
    "means_p-corrected-bill-02": (
        "What it says: asks {supplier} to check the tax rate on bill {number} and send a corrected bill or credit note.",
        "இதன் பொருள்: பில் {number}-இல் உள்ள வரி விகிதத்தைச் சரிபார்த்து, திருத்திய பில் அல்லது கிரெடிட் நோட் அனுப்பும்படி {supplier}-இடம் கேட்கிறது.",
        "ಇದರ ಅರ್ಥ: ಬಿಲ್ {number} ನ ತೆರಿಗೆ ದರ ಪರಿಶೀಲಿಸಿ, ಸರಿಪಡಿಸಿದ ಬಿಲ್ ಅಥವಾ ಕ್ರೆಡಿಟ್ ನೋಟ್ ಕಳುಹಿಸಲು {supplier} ಅವರನ್ನು ಕೇಳುತ್ತದೆ.",
        "इसका मतलब: {supplier} से कहा गया है कि बिल {number} की टैक्स दर जाँचें और सही बिल या क्रेडिट नोट भेजें।",
    ),
    "rule": ("Rule: {rule}", "விதி: {rule}", "ನಿಯಮ: {rule}", "नियम: {rule}"),
    "choose_lang": ("Choose a language:", "மொழியைத் தேர்ந்தெடுக்கவும்:", "ಭಾಷೆ ಆಯ್ಕೆಮಾಡಿ:", "भाषा चुनें:"),
    "lang_set": ("I will reply in English.", "இனி தமிழில் பதிலளிப்பேன்.", "ಇನ್ನು ಕನ್ನಡದಲ್ಲಿ ಉತ್ತರಿಸುತ್ತೇನೆ.", "अब मैं हिन्दी में जवाब दूँगा।"),
    "day_set": (
        "This chat now shows {date}. Nobody else's view changes. /day today goes back.",
        "இந்த உரையாடல் இப்போது {date}-ஐக் காட்டுகிறது. மற்றவர்களுக்கு எதுவும் மாறாது. திரும்ப /day today.",
        "ಈ ಚಾಟ್ ಈಗ {date} ತೋರಿಸುತ್ತದೆ. ಬೇರೆಯವರಿಗೆ ಏನೂ ಬದಲಾಗುವುದಿಲ್ಲ. ಹಿಂತಿರುಗಲು /day today.",
        "यह चैट अब {date} दिखाती है। किसी और के लिए कुछ नहीं बदलता। लौटने के लिए /day today।",
    ),
    "day_usage": (
        "Send a date between {first} and {last}, for example /day 14 Dec.",
        "{first} முதல் {last} வரையிலான தேதியை அனுப்பவும், எ.கா. /day 14 Dec.",
        "{first} ರಿಂದ {last} ನಡುವಿನ ದಿನಾಂಕ ಕಳುಹಿಸಿ, ಉದಾ. /day 14 Dec.",
        "{first} और {last} के बीच की तारीख भेजें, जैसे /day 14 Dec।",
    ),
    "no_data": (
        "There is no month to show yet.",
        "காட்டுவதற்கு இன்னும் மாதத் தரவு இல்லை.",
        "ತೋರಿಸಲು ಇನ್ನೂ ತಿಂಗಳ ದತ್ತಾಂಶವಿಲ್ಲ.",
        "दिखाने के लिए अभी कोई महीना नहीं है।",
    ),
    "got_file": ("Got it. Reading the bill…", "கிடைத்தது. பில்லைப் படிக்கிறேன்…", "ಸಿಕ್ಕಿತು. ಬಿಲ್ ಓದುತ್ತಿದ್ದೇನೆ…", "मिल गया। बिल पढ़ रहा हूँ…"),
    "too_big": (
        "That file is larger than 5 MB. Please send a smaller one.",
        "அந்தக் கோப்பு 5 MB-ஐ விடப் பெரியது. சிறியதை அனுப்பவும்.",
        "ಆ ಫೈಲ್ 5 MB ಗಿಂತ ದೊಡ್ಡದು. ಚಿಕ್ಕದನ್ನು ಕಳುಹಿಸಿ.",
        "वह फ़ाइल 5 MB से बड़ी है। छोटी फ़ाइल भेजें।",
    ),
    "wrong_type": (
        "I can read a photo, or a PDF, JPEG or PNG file.",
        "புகைப்படம், அல்லது PDF, JPEG, PNG கோப்பை என்னால் படிக்க முடியும்.",
        "ಫೋಟೋ, ಅಥವಾ PDF, JPEG, PNG ಫೈಲ್ ಓದಬಲ್ಲೆ.",
        "मैं फ़ोटो, या PDF, JPEG, PNG फ़ाइल पढ़ सकता हूँ।",
    ),
    "duplicate": (
        "DUPLICATE: you already sent this file. Nothing new was added.",
        "DUPLICATE: இந்தக் கோப்பை ஏற்கனவே அனுப்பியுள்ளீர்கள். புதிதாக எதுவும் சேர்க்கப்படவில்லை.",
        "DUPLICATE: ಈ ಫೈಲ್ ಅನ್ನು ನೀವು ಈಗಾಗಲೇ ಕಳುಹಿಸಿದ್ದೀರಿ. ಹೊಸದೇನೂ ಸೇರಿಸಿಲ್ಲ.",
        "DUPLICATE: यह फ़ाइल आप पहले भेज चुके हैं। कुछ नया नहीं जोड़ा गया।",
    ),
    "practice": (
        "Practice upload: read and checked, not added to {business}'s numbers.",
        "பயிற்சிப் பதிவேற்றம்: படித்துச் சரிபார்த்தேன், {business} கணக்கில் சேர்க்கவில்லை.",
        "ಅಭ್ಯಾಸ ಅಪ್‌ಲೋಡ್: ಓದಿ ಪರಿಶೀಲಿಸಿದ್ದೇನೆ, {business} ಲೆಕ್ಕಕ್ಕೆ ಸೇರಿಸಿಲ್ಲ.",
        "अभ्यास अपलोड: पढ़कर जाँच लिया, {business} के हिसाब में नहीं जोड़ा।",
    ),
    "read_later": (
        "Saved. I will read it later.",
        "சேமித்தேன். பிறகு படிக்கிறேன்.",
        "ಉಳಿಸಿದ್ದೇನೆ. ನಂತರ ಓದುತ್ತೇನೆ.",
        "सहेज लिया। बाद में पढ़ूँगा।",
    ),
    "bill_summary": (
        "Bill {number} from {supplier}\nDate: {date} · Total: {total} · Tax: {tax}",
        "{supplier} அனுப்பிய பில் {number}\nதேதி: {date} · மொத்தம்: {total} · வரி: {tax}",
        "{supplier} ಅವರ ಬಿಲ್ {number}\nದಿನಾಂಕ: {date} · ಒಟ್ಟು: {total} · ತೆರಿಗೆ: {tax}",
        "{supplier} का बिल {number}\nतारीख: {date} · कुल: {total} · टैक्स: {tax}",
    ),
    "all_passed": (
        "✅ All {count} checks passed.",
        "✅ {count} சோதனைகளும் சரி.",
        "✅ ಎಲ್ಲಾ {count} ಪರಿಶೀಲನೆಗಳು ಸರಿಯಾಗಿವೆ.",
        "✅ सभी {count} जाँचें सही रहीं।",
    ),
    "some_passed": (
        "{passed} of {count} checks passed.",
        "{count} சோதனைகளில் {passed} சரி.",
        "{count} ಪರಿಶೀಲನೆಗಳಲ್ಲಿ {passed} ಸರಿ.",
        "{count} में से {passed} जाँचें सही रहीं।",
    ),
    "problems": (
        "⚠ Potential issues:",
        "⚠ சாத்தியமான சிக்கல்கள்:",
        "⚠ ಸಂಭವನೀಯ ಸಮಸ್ಯೆಗಳು:",
        "⚠ संभावित समस्याएँ:",
    ),
    "unchecked": (
        "Could not check: {what}.",
        "சோதிக்க முடியவில்லை: {what}.",
        "ಪರಿಶೀಲಿಸಲಾಗಲಿಲ್ಲ: {what}.",
        "जाँच नहीं हो पाई: {what}।",
    ),
    "see_why": (
        "Send /why {number} for the reason.",
        "காரணத்துக்கு /why {number} அனுப்பவும்.",
        "ಕಾರಣಕ್ಕಾಗಿ /why {number} ಕಳುಹಿಸಿ.",
        "कारण के लिए /why {number} भेजें।",
    ),
    "problem_gstin": (
        "the GSTIN printed on the bill fails the check",
        "பில்லில் அச்சிடப்பட்ட GSTIN சோதனையில் தவறுகிறது",
        "ಬಿಲ್‌ನಲ್ಲಿ ಮುದ್ರಿಸಿದ GSTIN ಪರಿಶೀಲನೆಯಲ್ಲಿ ವಿಫಲವಾಗಿದೆ",
        "बिल पर छपा GSTIN जाँच में सही नहीं है",
    ),
    "problem_arithmetic": (
        "the amounts on the bill do not add up",
        "பில்லில் உள்ள தொகைகள் கூட்டலில் பொருந்தவில்லை",
        "ಬಿಲ್‌ನ ಮೊತ್ತಗಳು ಕೂಡಿಕೆಗೆ ಹೊಂದುವುದಿಲ್ಲ",
        "बिल की रकमें जोड़ में मेल नहीं खातीं",
    ),
    "problem_tax_type": (
        "the kind of GST charged does not fit the two states",
        "விதிக்கப்பட்ட GST வகை இரு மாநிலங்களுக்குப் பொருந்தவில்லை",
        "ವಿಧಿಸಿದ GST ಬಗೆ ಎರಡು ರಾಜ್ಯಗಳಿಗೆ ಹೊಂದುವುದಿಲ್ಲ",
        "लगाया गया GST का प्रकार दोनों राज्यों से मेल नहीं खाता",
    ),
    "problem_rate": (
        "the rate charged differs from the rate list",
        "விதிக்கப்பட்ட விகிதம் விகிதப் பட்டியலில் இருந்து வேறுபடுகிறது",
        "ವಿಧಿಸಿದ ದರ ದರ ಪಟ್ಟಿಗಿಂತ ಭಿನ್ನವಾಗಿದೆ",
        "लगाई गई दर, दर सूची से अलग है",
    ),
    "problem_amount": (
        "the tax amount does not match the rate on the bill",
        "வரித் தொகை பில்லில் உள்ள விகிதத்துடன் பொருந்தவில்லை",
        "ತೆರಿಗೆ ಮೊತ್ತ ಬಿಲ್‌ನ ದರಕ್ಕೆ ಹೊಂದುವುದಿಲ್ಲ",
        "टैक्स की रकम बिल की दर से मेल नहीं खाती",
    ),
    "problem_duplicate": (
        "DUPLICATE: a bill from this supplier with this number was already uploaded",
        "DUPLICATE: இந்தச் சப்ளையரின் இதே எண் கொண்ட பில் ஏற்கனவே பதிவேற்றப்பட்டுள்ளது",
        "DUPLICATE: ಈ ಪೂರೈಕೆದಾರರ ಇದೇ ಸಂಖ್ಯೆಯ ಬಿಲ್ ಈಗಾಗಲೇ ಅಪ್‌ಲೋಡ್ ಆಗಿದೆ",
        "DUPLICATE: इस सप्लायर का इसी नंबर का बिल पहले ही अपलोड हो चुका है",
    ),
    "problem_missing": (
        "something the bill must show is missing",
        "பில்லில் கட்டாயம் இருக்க வேண்டிய விவரம் இல்லை",
        "ಬಿಲ್‌ನಲ್ಲಿ ಇರಲೇಬೇಕಾದ ವಿವರ ಇಲ್ಲ",
        "बिल में ज़रूरी जानकारी नहीं है",
    ),
    "check_gstin": (
        "GSTIN",
        "GSTIN",
        "GSTIN",
        "GSTIN",
    ),
    "check_arithmetic": (
        "the totals",
        "கூட்டல்",
        "ಕೂಡಿಕೆ",
        "जोड़",
    ),
    "check_tax_type": (
        "the type of GST",
        "GST வகை",
        "GST ಬಗೆ",
        "GST का प्रकार",
    ),
    "check_rate": (
        "the tax rate",
        "வரி விகிதம்",
        "ತೆರಿಗೆ ದರ",
        "टैक्स दर",
    ),
    "check_duplicate": (
        "whether it was sent before",
        "முன்பே அனுப்பப்பட்டதா",
        "ಮೊದಲೇ ಕಳುಹಿಸಲಾಗಿದೆಯೇ",
        "क्या पहले भेजा गया था",
    ),
    "check_missing": (
        "the required details",
        "கட்டாய விவரங்கள்",
        "ಅಗತ್ಯ ವಿವರಗಳು",
        "ज़रूरी जानकारी",
    ),
    "read_failed": (
        "Saved, but I could not read it. Try a clearer photo.",
        "சேமித்தேன், ஆனால் படிக்க முடியவில்லை. தெளிவான புகைப்படம் அனுப்பவும்.",
        "ಉಳಿಸಿದ್ದೇನೆ, ಆದರೆ ಓದಲಾಗಲಿಲ್ಲ. ಸ್ಪಷ್ಟವಾದ ಫೋಟೋ ಕಳುಹಿಸಿ.",
        "सहेज लिया, पर पढ़ नहीं पाया। साफ़ फ़ोटो भेजें।",
    ),
    "slow_down": (
        "Too many for now. Please try again later.",
        "இப்போதைக்கு அதிகம். பிறகு முயலவும்.",
        "ಸದ್ಯಕ್ಕೆ ಹೆಚ್ಚಾಯಿತು. ನಂತರ ಪ್ರಯತ್ನಿಸಿ.",
        "अभी बहुत ज़्यादा हो गए। थोड़ी देर बाद कोशिश करें।",
    ),
    "more": (
        "{count} more. Send /needs.",
        "இன்னும் {count}. /needs அனுப்பவும்.",
        "ಇನ್ನೂ {count}. /needs ಕಳುಹಿಸಿ.",
        "{count} और। /needs भेजें।",
    ),
    "failed": (
        "Something went wrong. Please try again.",
        "ஏதோ தவறு ஏற்பட்டது. மீண்டும் முயலவும்.",
        "ಏನೋ ತಪ್ಪಾಗಿದೆ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "कुछ गड़बड़ हुई। दोबारा कोशिश करें।",
    ),
}  # fmt: skip

_COLUMN = {"en": 0, "ta": 1, "kn": 2, "hi": 3}
KEYS = tuple(_T)


def say(lang: str, key: str, **values: object) -> str:
    return _T[key][_COLUMN.get(lang, 0)].format(**values)
