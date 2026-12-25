"""
Multilingual natural-language explanations for MEIKANN.
Supports English ('en'), Tamil ('ta'), and Hindi ('hi').
Translates actual explanations, scam descriptions, phrase meanings, safety advice,
and India cybercrime helpline guidance — without altering the technical detection result.
"""

from typing import Dict

RISK_LABELS = {
    "en": {
        "high": "Scam / High Risk",
        "medium": "Suspicious / Medium Risk",
        "low": "Genuine / Low Risk",
        "uncertain": "Uncertain / Needs Review",
    },
    "ta": {
        "high": "மோசடி / அதிக ஆபத்து",
        "medium": "சந்தேகத்திற்குரியது / நடுத்தர ஆபத்து",
        "low": "நம்பகமானது / குறைந்த ஆபத்து",
        "uncertain": "உறுதியற்றது / சரிபார்ப்பு தேவை",
    },
    "hi": {
        "high": "धोखाधड़ी / उच्च जोखिम",
        "medium": "संदिग्ध / मध्यम जोखिम",
        "low": "वास्तविक / कम जोखिम",
        "uncertain": "अनिश्चित / समीक्षा आवश्यक",
    },
}

SENDER_STATUS_LABELS = {
    "en": {
        "Verified Match": "Verified Match",
        "Reported": "Reported",
        "Unverified": "Unverified",
        "Unable to Check": "Unable to Check",
    },
    "ta": {
        "Verified Match": "சரிபார்க்கப்பட்ட அதிகாரப்பூர்வ பொருத்தம்",
        "Reported": "புகாரளிக்கப்பட்ட எண்/மின்னஞ்சல்",
        "Unverified": "சரிபார்க்கப்படாதது",
        "Unable to Check": "சரிபார்க்க இயலவில்லை",
    },
    "hi": {
        "Verified Match": "सत्यापित आधिकारिक मिलान",
        "Reported": "रिपोर्ट किया गया",
        "Unverified": "असत्यापित",
        "Unable to Check": "जाँच असंभव",
    },
}

PHRASE_EXPLANATIONS = {
    "otp_request": {
        "en": "Asking for an OTP or verification code is a classic tactic to take over bank accounts, cards, or messaging apps. Genuine banks never ask for your OTP.",
        "ta": "OTP அல்லது சரிபார்ப்புக் குறியீட்டைக் கேட்பது உங்கள் வங்கி கணக்கு அல்லது செயலிகளைக் கைப்பற்றுவதற்கான பொதுவான மோசடி முறையாகும். உண்மையான வங்கிகள் எப்போதும் OTP கேட்காது.",
        "hi": "OTP या सत्यापन कोड मांगना आपके बैंक खाते या ऐप पर कब्ज़ा करने की एक आम धोखाधड़ी तकनीक है। असली बैंक कभी OTP नहीं मांगते।",
    },
    "credential_request": {
        "en": "Requests for UPI PIN, ATM PIN, CVV, or passwords put your money and identity at immediate risk. You never need a PIN to receive money.",
        "ta": "UPI PIN, ATM PIN, CVV அல்லது கடவுச்சொல் கேட்பது உங்கள் பணத்திற்கு உடனடி ஆபத்தை ஏற்படுத்தும். பணத்தைப் பெற எப்போதும் PIN தேவையில்லை.",
        "hi": "UPI PIN, ATM PIN, CVV या पासवर्ड मांगना आपके पैसों के लिए तुरंत खतरा है। पैसे प्राप्त करने के लिए कभी PIN की ज़रूरत नहीं होती।",
    },
    "prize_claim": {
        "en": "Unsolicited lottery, cashback, or prize claims are often used to lure victims into paying fake fees or sharing personal information.",
        "ta": "நீங்கள் பங்கேற்காமலேயே பரிசு, லாட்டரி அல்லது கேஷ்பேக் வென்றதாகக் கூறுவது, போலி கட்டணம் வசூலிக்க அல்லது உங்கள் தகவலைத் திருட பயன்படுத்தப்படும் தந்திரமாகும்.",
        "hi": "बिना किसी भागीदारी के लॉटरी, इनाम या कैशबैक जीतने का दावा अक्सर नकली शुल्क वसूलने या निजी जानकारी चुराने का लालच होता है।",
    },
    "account_threat": {
        "en": "Threatening to block or disconnect an account/utility creates panic so you act quickly without verifying the sender.",
        "ta": "உங்கள் கணக்கு அல்லது மின்சாரம்/சிம் முடக்கப்படும் என்று பயமுறுத்துவது, நீங்கள் யோசிக்காமல் உடனடியாக செயல்பட வைப்பதற்கான உத்தி.",
        "hi": "खाता, सिम या बिजली बंद करने की धमकी देना आपको डराकर बिना सोचे-समझे कदम उठाने के लिए मजबूर करने की चाल है।",
    },
    "urgency_pressure": {
        "en": "Urgent countdowns or pressure words push you to act fast before checking whether the request is genuine.",
        "ta": "'உடனே', 'இன்றே', 'இறுதி எச்சரிக்கை' போன்ற அவசர வார்த்தைகள் நீங்கள் சரிபார்க்கும் முன்பே நடவடிக்கை எடுக்கத் தூண்டுகின்றன.",
        "hi": "'तुरंत', 'अभी' या समय सीमा का दबाव आपको जाँच किए बिना जल्दबाज़ी में कदम उठाने पर मजबूर करता है।",
    },
    "kyc_lure": {
        "en": "Fake KYC, PAN, or Aadhaar update requests are among the most common scams used to steal banking credentials.",
        "ta": "போலி KYC, PAN அல்லது Aadhaar புதுப்பிப்பு செய்திகள் வங்கித் தகவல்களைத் திருட அதிகம் பயன்படுத்தப்படுகின்றன.",
        "hi": "नकली KYC, PAN या आधार अपडेट संदेश बैंकिंग जानकारी चुराने के लिए सबसे ज़्यादा इस्तेमाल होने वाली ठगी हैं।",
    },
    "upfront_fee": {
        "en": "Being asked to pay a 'processing', 'tax', 'courier', or 'refundable deposit' fee to receive money or a job is a major scam red flag.",
        "ta": "பணம், பரிசு அல்லது வேலை கிடைக்க 'வரி', 'கட்டணம்' அல்லது 'வைப்புத்தொகை' முன்பணமாக செலுத்தச் சொல்வது பெரிய மோசடி அறிகுறியாகும்.",
        "hi": "पैसे, इनाम या नौकरी पाने के लिए पहले से 'प्रोसेसिंग', 'टैक्स' या 'सिक्योरिटी फीस' मांगना धोखाधड़ी का बड़ा संकेत है।",
    },
    "qr_trap": {
        "en": "Scanning a QR code and entering your UPI PIN SENDS money from your account—it never receives money.",
        "ta": "QR குறியீட்டை ஸ்கேன் செய்து UPI PIN உள்ளிட்டால் உங்கள் கணக்கிலிருந்து பணம் வெளியேறும்; பணம் வராது.",
        "hi": "QR कोड स्कैन करके UPI पिन डालने से आपके खाते से पैसे कटते हैं, पैसे मिलते नहीं हैं।",
    },
    "investment_lure": {
        "en": "Promises of 'guaranteed returns' or 'double your money' in a short time are hallmarks of financial and crypto scams.",
        "ta": "குறுகிய காலத்தில் 'பணத்தை இரட்டிப்பாக்கலாம்' அல்லது 'உறுதியான லாபம்' என்பது நிதி மோசடியின் முக்கிய அறிகுறியாகும்.",
        "hi": "कम समय में 'पैसे दोगुना करने' या 'गारंटीड रिटर्न' के वादे निवेश धोखाधड़ी की पहचान हैं।",
    },
    "fake_job_lure": {
        "en": "High daily pay for simple tasks like liking videos or rating hotels via WhatsApp/Telegram is a widespread task-scam pattern.",
        "ta": "வீடியோ லைக் செய்வது போன்ற எளிய வேலைகளுக்கு அதிக தினசரி சம்பளம் தருவதாகக் கூறுவது பரவலான ஆன்லைன் வேலை மோசடியாகும்.",
        "hi": "वीडियो लाइक करने या होटल रेटिंग जैसे आसान काम के लिए रोज़ाना मोटी कमाई का दावा एक आम ऑनलाइन जॉब स्कैम है।",
    },
    "remote_access_app": {
        "en": "Apps like AnyDesk, TeamViewer, or QuickSupport allow strangers to control your phone or computer and steal banking OTPs.",
        "ta": "AnyDesk, TeamViewer அல்லது QuickSupport போன்ற செயலிகள் உங்கள் மொபைலை மற்றவர்கள் கட்டுப்படுத்த அனுமதித்து வங்கிப் பணத்தைத் திருட உதவும்.",
        "hi": "AnyDesk, TeamViewer या QuickSupport जैसे ऐप किसी अनजान व्यक्ति को आपका फोन कंट्रोल करने और OTP देखने की अनुमति देते हैं।",
    },
    "apk_lure": {
        "en": "Downloading unknown APK files outside official app stores can install malware capable of stealing messages and passwords.",
        "ta": "அதிகாரப்பூர்வ ஆப் ஸ்டோருக்கு வெளியே APK கோப்புகளைப் பதிவிறக்குவது உங்கள் தகவல்களைத் திருடும் தீங்கு விளைவிக்கும் செயலிகளை நிறுவலாம்.",
        "hi": "आधिकारिक ऐप स्टोर के बाहर से APK फ़ाइल डाउनलोड करने से आपके फोन में मालवेयर आ सकता है जो संदेश और पासवर्ड चुरा सकता है।",
    },
    "authority_impersonation": {
        "en": "Scammers frequently pretend to be police, CBI, customs, or TRAI officers to threaten 'digital arrest' and demand money. Real authorities do not demand transfers over video calls.",
        "ta": "போலீஸ், CBI, சுங்கத்துறை அல்லது TRAI அதிகாரிகள் போல் நடித்து 'டிஜிட்டல் கைது' என்று மிரட்டுவது மோசடியாகும். உண்மையான அதிகாரிகள் வீடியோ காலில் பணம் கேட்கமாட்டார்கள்.",
        "hi": "ठग अक्सर पुलिस, CBI, कस्टम या TRAI अधिकारी बनकर 'डिजिटल अरेस्ट' की धमकी देते हैं। असली अधिकारी वीडियो कॉल पर पैसे नहीं मांगते।",
    },
    "gift_card_lure": {
        "en": "Urgent requests to buy gift cards and share the codes are almost always impersonation scams because gift cards are hard to trace.",
        "ta": "கிஃப்ட் கார்டு வாங்கி குறியீடுகளை அனுப்பச் சொல்வது, அடையாளத்தை மறைத்து பணம் திருடும் ஆள்மாறாட்ட மோசடியாகும்.",
        "hi": "तुरंत गिफ्ट कार्ड खरीदकर कोड भेजने की मांग लगभग हमेशा प्रतिरूपण (impersonation) धोखाधड़ी होती है।",
    },
    "click_lure": {
        "en": "Messages pushing you to click an unexpected link to 'verify' or 'restore' your account often lead to fake phishing login pages.",
        "ta": "கணக்கைச் சரிபார்க்கவோ மீட்கவோ தெரியாத லிங்கை கிளிக் செய்யச் சொல்வது போலி இணையதளத்திற்கு அழைத்துச் செல்லும் முயற்சியாக இருக்கலாம்.",
        "hi": "खाता सत्यापित करने या बहाल करने के लिए किसी अनजान लिंक पर क्लिक करने को कहना अक्सर नकली फ़िशिंग पेज की ओर ले जाता है।",
    },
}

CATEGORY_INFO: Dict[str, Dict] = {
    "otp_scam": {
        "en": {
            "title": "Possible OTP Scam",
            "scenario": "A sender may be pretending to be a bank, courier, or support representative to trick you into sharing a one-time password (OTP) so they can access your account or approve a payment.",
            "consequence": "Sharing an OTP can result in immediate unauthorized money transfers, account takeover, or fraudulent card purchases.",
            "actions": [
                "Never share any OTP, PIN, or verification code with anyone over call, SMS, or WhatsApp.",
                "Disconnect or stop replying immediately.",
                "Check your account directly inside the official bank app or website.",
            ],
        },
        "ta": {
            "title": "சாத்தியமான OTP மோசடி",
            "scenario": "வங்கி, கூரியர் அல்லது வாடிக்கையாளர் சேவை அதிகாரி போல் நடித்து உங்கள் OTP எண்ணைப் பெற்று உங்கள் கணக்கில் அனுமதியின்றி நுழைய முயற்சி செய்யப்படலாம்.",
            "consequence": "OTP ஐ பகிர்ந்தால் உடனடியாக பணம் திருடப்படலாம், கணக்கு முடக்கப்படலாம் அல்லது உங்கள் பெயரில் மோசடி பரிவர்த்தனை நடக்கலாம்.",
            "actions": [
                "எந்தவொரு OTP, PIN அல்லது சரிபார்ப்புக் குறியீட்டையும் யாருக்கும் சொல்ல வேண்டாம்.",
                "உடனே உரையாடலை நிறுத்துங்கள் அல்லது அழைப்பைத் துண்டியுங்கள்.",
                "அதிகாரப்பூர்வ வங்கி செயலி அல்லது இணையதளத்தின் மூலம் மட்டும் கணக்கைச் சரிபார்க்கவும்.",
            ],
        },
        "hi": {
            "title": "संभावित OTP धोखाधड़ी",
            "scenario": "कोई व्यक्ति बैंक, कूरियर या सहायता अधिकारी बनकर आपसे OTP लेने की कोशिश कर सकता है ताकि वह आपके खाते तक पहुँच सके या भुगतान कर सके।",
            "consequence": "OTP शेयर करने से तुरंत खाते से पैसे निकल सकते हैं या आपका खाता हैक हो सकता है।",
            "actions": [
                "किसी को भी कॉल, SMS या व्हाट्सएप पर OTP या पिन कभी न बताएं।",
                "तुरंत बातचीत बंद करें।",
                "सीधे आधिकारिक बैंक ऐप या वेबसाइट पर जाकर अपना खाता जांचें।",
            ],
        },
    },
    "phishing": {
        "en": {
            "title": "Possible Phishing Attack",
            "scenario": "The message may be trying to lead you to a fake look-alike website designed to steal your login password, card details, or personal identity documents.",
            "consequence": "Entering credentials on a phishing link can compromise your banking, email, or social media accounts.",
            "actions": [
                "Do not click any link inside the suspicious message.",
                "Go directly to the official website by typing its known address yourself.",
                "If you already entered details, change your passwords immediately and contact your bank.",
            ],
        },
        "ta": {
            "title": "சாத்தியமான ஃபிஷிங் (போலி இணைப்பு) தாக்குதல்",
            "scenario": "உங்கள் கடவுச்சொல், அட்டை எண் அல்லது தனிப்பட்ட விவரங்களைத் திருடுவதற்காக உருவாக்கப்பட்ட போலி இணையதளத்திற்கு இந்தச் செய்தி உங்களை அழைத்துச் செல்ல முயற்சிக்கலாம்.",
            "consequence": "போலி லிங்கில் தகவல்களை உள்ளிட்டால் உங்கள் வங்கி, மின்னஞ்சல் அல்லது சமூக வலைதளக் கணக்குகள் திருடப்படலாம்.",
            "actions": [
                "சந்தேகத்திற்குரிய செய்தியில் உள்ள எந்த லிங்கையும் கிளிக் செய்ய வேண்டாம்.",
                "அதிகாரப்பூர்வ இணையதள முகவரியை நீங்களே நேரடியாகத் தட்டச்சு செய்து திறக்கவும்.",
                "ஏற்கனவே தகவல்களை உள்ளிட்டிருந்தால் உடனே கடவுச்சொல்லை மாற்றி வங்கியைத் தொடர்பு கொள்ளவும்.",
            ],
        },
        "hi": {
            "title": "संभावित फ़िशिंग हमला",
            "scenario": "यह संदेश आपको एक नकली वेबसाइट पर ले जाकर आपका पासवर्ड, कार्ड विवरण या निजी पहचान जानकारी चुराने की कोशिश कर सकता है।",
            "consequence": "नकली लिंक पर जानकारी डालने से आपका बैंक, ईमेल या सोशल मीडिया खाता खतरे में पड़ सकता है।",
            "actions": [
                "संदिग्ध संदेश में दिए गए किसी भी लिंक पर क्लिक न करें।",
                "आधिकारिक वेबसाइट का पता खुद ब्राउज़र में टाइप करके खोलें।",
                "यदि जानकारी दर्ज कर दी है, तो तुरंत पासवर्ड बदलें और बैंक को सूचित करें।",
            ],
        },
    },
    "fake_job": {
        "en": {
            "title": "Possible Fake Job / Task Scam",
            "scenario": "Scammers often offer easy work-from-home tasks with unusually high daily pay via WhatsApp or Telegram, then demand upfront deposits or prepaid task fees.",
            "consequence": "You may lose registration fees or larger sums transferred in fake 'task upgrade' rounds, and your personal ID documents could be misused.",
            "actions": [
                "Never pay a registration, deposit, or upgrade fee for a job offer.",
                "Verify hiring directly on the company's official careers webpage.",
                "Block and report unsolicited task-job groups on WhatsApp/Telegram.",
            ],
        },
        "ta": {
            "title": "சாத்தியமான போலி வேலை மோசடி",
            "scenario": "வாட்ஸ்அப் அல்லது டெலிகிராம் மூலம் எளிய வேலைக்கு அதிக தினசரி சம்பளம் தருவதாகக் கூறி, முன்பணம் அல்லது டாஸ்க் கட்டணம் வசூலிக்கும் மோசடியாக இருக்கலாம்.",
            "consequence": "பதிவு கட்டணம் அல்லது 'முதலீடு' என்ற பெயரில் பெரிய தொகையை இழக்க நேரிடலாம்; அடையாள ஆவணங்களும் தவறாகப் பயன்படுத்தப்படலாம்.",
            "actions": [
                "வேலைக்காக எந்த முன்பணமோ வைப்புத்தொகையோ செலுத்த வேண்டாம்.",
                "நிறுவனத்தின் அதிகாரப்பூர்வ வேலைவாய்ப்பு இணையதளத்தில் நேரடியாகச் சரிபார்க்கவும்.",
                "அழைக்கப்படாத டாஸ்க் வேலை குழுக்களை உடனே பிளாக் செய்து புகாரளிக்கவும்.",
            ],
        },
        "hi": {
            "title": "संभावित नकली नौकरी / टास्क धोखाधड़ी",
            "scenario": "ठग अक्सर व्हाट्सएप या टेलीग्राम पर आसान काम के लिए अधिक कमाई का लालच देकर पहले फीस या प्रीपेड टास्क के नाम पर पैसे मांगते हैं।",
            "consequence": "रजिस्ट्रेशन फीस या टास्क अपग्रेड के नाम पर बड़ा आर्थिक नुकसान हो सकता है।",
            "actions": [
                "किसी भी नौकरी के लिए रजिस्ट्रेशन या सिक्योरिटी फीस कभी न दें।",
                "कंपनी की आधिकारिक वेबसाइट पर जाकर वैकेंसी की पुष्टि करें।",
                "अजनबी व्हाट्सएप/टेलीग्राम जॉब ग्रुप को ब्लॉक और रिपोर्ट करें।",
            ],
        },
    },
    "lottery_prize": {
        "en": {
            "title": "Possible Lottery / Prize Scam",
            "scenario": "The message may be falsely claiming you won money, a car, or a gift to convince you to pay fake taxes/shipping charges or share bank details.",
            "consequence": "Paying 'claim fees' leads to direct financial loss, and no prize is ever sent.",
            "actions": [
                "Remember: you cannot win a lottery or prize you never entered.",
                "Never pay GST, shipping, or release fees to claim a prize.",
                "Do not share your bank account or ID proof with unknown prize agents.",
            ],
        },
        "ta": {
            "title": "சாத்தியமான லாட்டரி / பரிசு மோசடி",
            "scenario": "நீங்கள் பணம், கார் அல்லது பரிசு வென்றுள்ளதாகப் பொய்யாகக் கூறி, வரி அல்லது கூரியர் கட்டணம் வசூலிக்க முயற்சி செய்யப்படலாம்.",
            "consequence": "பரிசு பெறுவதற்காக செலுத்தும் கட்டணம் முழுமையாக இழக்கப்படும்; எந்தப் பரிசும் வழங்கப்படாது.",
            "actions": [
                "நீங்கள் பங்கேற்காத எந்த லாட்டரியிலும் பரிசு வெல்ல முடியாது என்பதை நினைவில் கொள்ளுங்கள்.",
                "பரிசு பெற GST, கூரியர் அல்லது செயல்முறை கட்டணம் செலுத்த வேண்டாம்.",
                "அடையாளம் தெரியாத நபர்களுக்கு வங்கி கணக்கு அல்லது அடையாள அட்டை நகலை அனுப்ப வேண்டாம்.",
            ],
        },
        "hi": {
            "title": "संभावित लॉटरी / इनाम धोखाधड़ी",
            "scenario": "यह संदेश आपको झूठा इनाम, कार या नकद जीतने का दावा करके टैक्स या शिपिंग फीस वसूलने की कोशिश कर सकता है।",
            "consequence": "इनाम लेने के नाम पर दिया गया पैसा वापस नहीं मिलता और कोई इनाम नहीं आता।",
            "actions": [
                "जिस लॉटरी में आपने भाग ही नहीं लिया, वह आप नहीं जीत सकते।",
                "इनाम पाने के लिए GST, टैक्स या डिलीवरी शुल्क कभी न दें।",
                "अजनबियों के साथ बैंक विवरण या पहचान पत्र शेयर न करें।",
            ],
        },
    },
    "fake_bank": {
        "en": {
            "title": "Possible Fake Bank / KYC Message",
            "scenario": "The sender may be impersonating a bank to scare you into believing your account or card will be blocked unless you urgently update KYC or click a link.",
            "consequence": "Complying could expose your NetBanking login, card numbers, or OTPs to criminals.",
            "actions": [
                "Do not call phone numbers or click links inside unexpected bank SMS messages.",
                "Check your account status directly via your bank's official app or nearest branch.",
                "Use only the official helpline printed on the back of your debit/credit card.",
            ],
        },
        "ta": {
            "title": "சாத்தியமான போலி வங்கி / KYC செய்தி",
            "scenario": "உங்கள் வங்கி கணக்கு அல்லது அட்டை முடக்கப்படும் என்று பயமுறுத்தி KYC புதுப்பிக்கச் சொல்லி வங்கி போல் நடிக்கப்படலாம்.",
            "consequence": "இதை நம்பி செயல்பட்டால் உங்கள் நெட்பேங்கிங், அட்டை எண் அல்லது OTP திருடப்படலாம்.",
            "actions": [
                "சந்தேகத்திற்குரிய SMS-ல் உள்ள எண்களுக்கோ லிங்குகளுக்கோ செல்ல வேண்டாம்.",
                "வங்கியின் அதிகாரப்பூர்வ செயலி அல்லது நேரடி கிளை மூலம் நிலையைச் சரிபார்க்கவும்.",
                "உங்கள் வங்கி அட்டையின் பின்புறம் உள்ள அதிகாரப்பூர்வ எண்ணையே அழைக்கவும்.",
            ],
        },
        "hi": {
            "title": "संभावित नकली बैंक / KYC संदेश",
            "scenario": "भेजने वाला बैंक बनकर यह डरा सकता है कि यदि तुरंत KYC अपडेट नहीं किया गया तो आपका खाता या कार्ड ब्लॉक हो जाएगा।",
            "consequence": "इस पर भरोसा करने से आपका नेटबैंकिंग लॉगिन, कार्ड विवरण या OTP चोरी हो सकता है।",
            "actions": [
                "अजनबी बैंक SMS में दिए नंबर पर कॉल या लिंक पर क्लिक न करें।",
                "अपने बैंक के आधिकारिक ऐप या नज़दीकी शाखा से स्थिति जांचें।",
                "केवल अपने डेबिट/क्रेडिट कार्ड के पीछे लिखे आधिकारिक नंबर का उपयोग करें।",
            ],
        },
    },
    "payment_fraud": {
        "en": {
            "title": "Possible Payment / UPI Fraud",
            "scenario": "This message may be trying to trick you into scanning a QR code, approving a UPI collect request, or paying a personal UPI ID under a false promise of receiving money or avoiding disconnection.",
            "consequence": "Money will be deducted immediately from your bank account once you enter your UPI PIN.",
            "actions": [
                "Remember: you NEVER need to enter your UPI PIN or scan a QR code to receive money.",
                "Decline unexpected collect requests immediately.",
                "If money was debited fraudulently, call 1930 immediately to maximize recovery chances.",
            ],
        },
        "ta": {
            "title": "சாத்தியமான பணப்பரிவர்த்தனை / UPI மோசடி",
            "scenario": "பணம் அனுப்புவதாகவோ ரீஃபண்ட் தருவதாகவோ கூறி QR குறியீட்டை ஸ்கேன் செய்ய அல்லது UPI PIN உள்ளிடச் சொல்லி ஏமாற்ற முயற்சிக்கப்படலாம்.",
            "consequence": "UPI PIN உள்ளிட்ட உடனேயே உங்கள் வங்கி கணக்கிலிருந்து பணம் எடுக்கப்பட்டுவிடும்.",
            "actions": [
                "பணத்தைப் பெற எப்போதும் QR ஸ்கேன் செய்யவோ UPI PIN உள்ளிடவோ தேவையில்லை.",
                "தெரியாத collect request-களை உடனடியாக நிராகரியுங்கள்.",
                "மோசடியால் பணம் போனால் உடனே 1930 எண்ணை அழைத்து புகாரளிக்கவும்.",
            ],
        },
        "hi": {
            "title": "संभावित भुगतान / UPI धोखाधड़ी",
            "scenario": "यह संदेश आपको पैसे मिलने या रिफंड के नाम पर QR कोड स्कैन करने या UPI कलेक्ट रिक्वेस्ट स्वीकार करने के लिए फँसाने की कोशिश कर सकता है।",
            "consequence": "UPI पिन डालते ही आपके खाते से पैसे तुरंत कट जाएंगे।",
            "actions": [
                "पैसे प्राप्त करने के लिए कभी QR कोड स्कैन या UPI पिन डालने की आवश्यकता नहीं होती।",
                "अजनबी कलेक्ट रिक्वेस्ट को तुरंत अस्वीकार करें।",
                "यदि धोखाधड़ी से पैसा कट गया है, तो तुरंत 1930 पर कॉल करें।",
            ],
        },
    },
    "impersonation": {
        "en": {
            "title": "Possible Impersonation / Digital Arrest Scam",
            "scenario": "The sender may be pretending to be a police/government officer, boss, or family member in distress to pressure you into transferring money or buying gift cards urgently.",
            "consequence": "Victims can lose large savings due to fear, embarrassment, or urgency.",
            "actions": [
                "Pause and verify the person's identity using a previously saved phone number.",
                "Remember: real police, CBI, or courts never conduct 'digital arrest' over video calls or demand money transfers.",
                "Do not buy gift cards or send money to unverified accounts under pressure.",
            ],
        },
        "ta": {
            "title": "சாத்தியமான ஆள்மாறாட்ட / டிஜிட்டல் கைது மோசடி",
            "scenario": "போலீஸ், அரசு அதிகாரி, மேலதிகாரி அல்லது உறவினர் போல் நடித்து பயமுறுத்தி அவசரமாக பணம் அல்லது கிஃப்ட் கார்டு கேட்க முயற்சிக்கப்படலாம்.",
            "consequence": "பயம் மற்றும் அவசரத்தால் பெரிய அளவில் பண இழப்பு ஏற்படலாம்.",
            "actions": [
                "அமைதியாக இருந்து, ஏற்கனவே உங்களிடம் சேமிக்கப்பட்டுள்ள எண்ணில் நேரடியாகத் தொடர்பு கொண்டு உறுதி செய்யவும்.",
                "உண்மையான போலீஸ் அல்லது நீதிமன்றம் வீடியோ காலில் 'டிஜிட்டல் கைது' செய்து பணம் கேட்காது.",
                "அழுத்தத்தின் கீழ் கிஃப்ட் கார்டுகளோ பணமோ அனுப்ப வேண்டாம்.",
            ],
        },
        "hi": {
            "title": "संभावित प्रतिरूपण / डिजिटल अरेस्ट धोखाधड़ी",
            "scenario": "भेजने वाला पुलिस, सरकारी अधिकारी, बॉस या परिवार के सदस्य के रूप में नकल करके डर या आपातकाल के ज़रिए तुरंत पैसे मांग सकता है।",
            "consequence": "डर और दबाव के कारण बड़ी बचत का नुकसान हो सकता है।",
            "actions": [
                "रुकें और पहले से सहेजे गए असली नंबर पर कॉल करके पहचान की पुष्टि करें।",
                "असली पुलिस, CBI या अदालत वीडियो कॉल पर 'डिजिटल अरेस्ट' करके पैसे नहीं मांगती।",
                "दबाव में आकर गिफ्ट कार्ड न खरीदें और न ही अज्ञात खाते में पैसे भेजें।",
            ],
        },
    },
    "money_transfer": {
        "en": {
            "title": "Possible Suspicious Money Transfer Request",
            "scenario": "The message asks for an urgent transfer or upfront release fee to unlock larger funds, settle a warning, or claim a refund.",
            "consequence": "Direct bank/UPI transfers to scammers are difficult to reverse if not reported immediately.",
            "actions": [
                "Do not send money to unlock locked funds, remittances, or prizes.",
                "Independently verify any claimed legal or financial notice through official channels.",
                "If you already transferred money, call 1930 immediately.",
            ],
        },
        "ta": {
            "title": "சாத்தியமான சந்தேகத்திற்குரிய பண பரிமாற்ற கோரிக்கை",
            "scenario": "பெரிய தொகையை விடுவிக்கவோ, அபராதத்தைத் தவிர்க்கவோ அல்லது ரீஃபண்ட் பெறவோ அவசரமாக பணம் அனுப்பச் சொல்லப்படுகிறது.",
            "consequence": "மோசடியாளர்களுக்கு அனுப்பப்பட்ட பணத்தை உடனடியாகப் புகாரளிக்காவிட்டால் மீட்பது கடினம்.",
            "actions": [
                "முடக்கப்பட்ட பணத்தையோ பரிசையோ விடுவிக்க முன்பணம் அனுப்ப வேண்டாம்.",
                "எந்தவொரு சட்ட அல்லது நிதி அறிவிப்பையும் அதிகாரப்பூர்வ வழிகளில் சரிபார்க்கவும்.",
                "ஏற்கனவே பணம் அனுப்பியிருந்தால் உடனே 1930 ஐ அழைக்கவும்.",
            ],
        },
        "hi": {
            "title": "संभावित संदिग्ध धन हस्तांतरण अनुरोध",
            "scenario": "यह संदेश बड़ी रकम निकालने, कानूनी नोटिस रोकने या रिफंड पाने के नाम पर तुरंत पैसे ट्रांसफर करने के लिए कह रहा है।",
            "consequence": "ठगों को भेजे गए पैसे की वसूली तुरंत शिकायत न करने पर मुश्किल होती है।",
            "actions": [
                "फंसी हुई रकम या इनाम निकालने के नाम पर पहले से पैसे न भेजें।",
                "किसी भी कानूनी या वित्तीय नोटिस की स्वतंत्र रूप से पुष्टि करें।",
                "पैसे भेज दिए हैं तो तुरंत 1930 पर कॉल करें।",
            ],
        },
    },
    "fake_customer_care": {
        "en": {
            "title": "Possible Fake Customer Care Scam",
            "scenario": "Scammers may pose as customer support and ask you to call a private mobile number, install a remote-access app (like AnyDesk), or download an unknown APK.",
            "consequence": "Remote access allows fraudsters to view your screen, capture OTPs, and drain bank accounts.",
            "actions": [
                "Never install screen-sharing apps (AnyDesk, TeamViewer, QuickSupport) at a caller's request.",
                "Do not install APK files sent over WhatsApp or SMS.",
                "Find customer care numbers only on the company's official website or app.",
            ],
        },
        "ta": {
            "title": "சாத்தியமான போலி வாடிக்கையாளர் சேவை மோசடி",
            "scenario": "வாடிக்கையாளர் சேவை அதிகாரி போல் நடித்து தனிப்பட்ட எண்ணுக்கு அழைக்கவோ, AnyDesk போன்ற திரை பகிர்வு செயலியை நிறுவவோ அல்லது APK பதிவிறக்கவோ கேட்கப்படலாம்.",
            "consequence": "திரை பகிர்வு மூலம் உங்கள் OTP-களைப் பார்த்து வங்கிப் பணத்தைத் திருட வாய்ப்புள்ளது.",
            "actions": [
                "அழைப்பவரின் பேச்சைக் கேட்டு AnyDesk, TeamViewer, QuickSupport செயலிகளை நிறுவ வேண்டாம்.",
                "வாட்ஸ்அப் அல்லது SMS மூலம் வரும் APK கோப்புகளை நிறுவ வேண்டாம்.",
                "நிறுவனத்தின் அதிகாரப்பூர்வ இணையதளம் அல்லது செயலியில் உள்ள உதவி எண்களை மட்டுமே பயன்படுத்துங்கள்.",
            ],
        },
        "hi": {
            "title": "संभावित नकली कस्टमर केयर धोखाधड़ी",
            "scenario": "ठग ग्राहक सेवा अधिकारी बनकर किसी निजी मोबाइल नंबर पर कॉल करने, AnyDesk जैसे स्क्रीन-शेयरिंग ऐप इंस्टॉल करने या APK डाउनलोड करने को कह सकते हैं।",
            "consequence": "स्क्रीन शेयर करने से ठग आपके OTP देख सकते हैं और बैंक खाते से पैसे निकाल सकते हैं।",
            "actions": [
                "किसी कॉलर के कहने पर AnyDesk, TeamViewer या QuickSupport इंस्टॉल न करें।",
                "व्हाट्सएप या SMS पर भेजी गई APK फ़ाइलें डाउनलोड न करें।",
                "कस्टमर केयर नंबर केवल कंपनी की आधिकारिक वेबसाइट या ऐप से ही लें।",
            ],
        },
    },
    "malicious_url": {
        "en": {
            "title": "Suspicious / Potentially Malicious URL",
            "scenario": "The submitted link shows structural patterns commonly associated with phishing pages, brand impersonation, or malware downloads.",
            "consequence": "Opening unknown malicious links can lead to credential theft or device infection.",
            "actions": [
                "Do not open or forward this link.",
                "Type the official website address directly into your browser instead.",
                "Run a security scan if you accidentally downloaded a file from it.",
            ],
        },
        "ta": {
            "title": "சந்தேகத்திற்குரிய / ஆபத்தான இணைய இணைப்பு (URL)",
            "scenario": "இந்த இணைப்பு போலி இணையதளம் (ஃபிஷிங்), நிறுவன ஆள்மாறாட்டம் அல்லது தீங்கு விளைவிக்கும் கோப்பு பதிவிறக்கத்தின் அறிகுறிகளைக் கொண்டுள்ளது.",
            "consequence": "தெரியாத ஆபத்தான இணைப்புகளைத் திறந்தால் கடவுச்சொல் திருட்டு அல்லது வைரஸ் பாதிப்பு ஏற்படலாம்.",
            "actions": [
                "இந்த இணைப்பைத் திறக்கவோ மற்றவர்களுக்கு அனுப்பவோ வேண்டாம்.",
                "அதிகாரப்பூர்வ இணையதள முகவரியை நீங்களே நேரடியாகத் தட்டச்சு செய்து செல்லவும்.",
                "தவறுதலாகக் கோப்பைப் பதிவிறக்கியிருந்தால் பாதுகாப்பு ஸ்கேன் செய்யவும்.",
            ],
        },
        "hi": {
            "title": "संदिग्ध / संभावित खतरनाक लिंक (URL)",
            "scenario": "यह लिंक फ़िशिंग वेबसाइट, ब्रांड प्रतिरूपण या मालवेयर डाउनलोड से जुड़े संदिग्ध संकेत दिखाता है।",
            "consequence": "खतरनाक लिंक खोलने से पासवर्ड चोरी या डिवाइस में मालवेयर आ सकता है।",
            "actions": [
                "इस लिंक को न खोलें और न ही किसी को फॉरवर्ड करें।",
                "आधिकारिक वेबसाइट का पता खुद ब्राउज़र में टाइप करें।",
                "गलती से कोई फ़ाइल डाउनलोड हो गई है तो सुरक्षा स्कैन करें।",
            ],
        },
    },
    "genuine": {
        "en": {
            "title": "No Strong Scam Indicators Detected",
            "scenario": "The message content appears consistent with ordinary or informational communication based on MEIKANN's analysis.",
            "consequence": "No obvious fraud pattern was detected, though you should always remain cautious with unexpected requests for money or personal information.",
            "actions": [
                "Still verify the sender independently before sharing sensitive details or sending money.",
                "Never share OTPs, PINs, or passwords even if a message appears legitimate.",
            ],
        },
        "ta": {
            "title": "வலுவான மோசடி அறிகுறிகள் எதுவும் கண்டறியப்படவில்லை",
            "scenario": "MEIKANN ஆய்வின்படி இந்தச் செய்தி சாதாரண அல்லது தகவல் தொடர்பான செய்தியாகத் தெரிகிறது.",
            "consequence": "வெளிப்படையான மோசடி வடிவம் எதுவும் காணப்படவில்லை; எனினும் பணம் அல்லது தனிப்பட்ட தகவல் கேட்கப்பட்டால் எப்போதும் கவனமாக இருக்கவும்.",
            "actions": [
                "முக்கிய தகவல்களைப் பகிரும் முன் அனுப்பியவரைத் தனிப்பட்ட முறையில் உறுதி செய்யவும்.",
                "செய்தி நம்பகமானதாகத் தோன்றினாலும் OTP, PIN, கடவுச்சொல் ஆகியவற்றை யாருக்கும் பகிர வேண்டாம்.",
            ],
        },
        "hi": {
            "title": "कोई मजबूत धोखाधड़ी संकेत नहीं मिला",
            "scenario": "MEIKANN के विश्लेषण के अनुसार यह संदेश सामान्य या सूचनात्मक प्रतीत होता है।",
            "consequence": "कोई स्पष्ट धोखाधड़ी पैटर्न नहीं मिला, लेकिन फिर भी पैसे या निजी जानकारी के अनुरोध पर सावधान रहें।",
            "actions": [
                "संवेदनशील जानकारी साझा करने या पैसे भेजने से पहले भेजने वाले की पुष्टि करें।",
                "संदेश असली लगे तब भी OTP, PIN या पासवर्ड कभी शेयर न करें।",
            ],
        },
    },
    "uncertain": {
        "en": {
            "title": "Uncertain Result — Manual Review Recommended",
            "scenario": "There is not enough information or confidence for the model to reliably classify this content as genuine or fraudulent.",
            "consequence": "Treating an uncertain message as safe can be risky if it is part of a subtle scam conversation.",
            "actions": [
                "Provide more context (for example, the full message, URL, or sender details) if available.",
                "Do not click unfamiliar links or share personal data until you verify the sender.",
            ],
        },
        "ta": {
            "title": "உறுதியற்ற முடிவு — நேரடி சரிபார்ப்பு பரிந்துரைக்கப்படுகிறது",
            "scenario": "இந்த உள்ளடக்கத்தை நம்பகமானது என்றோ மோசடி என்றோ உறுதியாக வகைப்படுத்தப் போதுமான தகவல் இல்லை.",
            "consequence": "உறுதியற்ற செய்தியைப் பாதுகாப்பானது என நம்புவது ஆபத்தை ஏற்படுத்தலாம்.",
            "actions": [
                "முழு செய்தி, URL அல்லது அனுப்பியவர் விவரங்களை வழங்கி மீண்டும் சரிபார்க்கவும்.",
                "அனுப்பியவரை உறுதி செய்யும் வரை தெரியாத லிங்குகளைக் கிளிக் செய்யவோ தகவல் பகிரவோ வேண்டாம்.",
            ],
        },
        "hi": {
            "title": "अनिश्चित परिणाम — मैन्युअल समीक्षा की सलाह",
            "scenario": "इस सामग्री को विश्वसनीय रूप से सुरक्षित या धोखाधड़ी घोषित करने के लिए पर्याप्त जानकारी या आत्मविश्वास नहीं है।",
            "consequence": "अनिश्चित संदेश को सुरक्षित मान लेना जोखिम भरा हो सकता है।",
            "actions": [
                "यदि संभव हो तो पूरा संदेश, URL या भेजने वाले का विवरण दें।",
                "पुष्टि होने तक किसी अनजान लिंक पर क्लिक न करें और निजी जानकारी साझा न करें।",
            ],
        },
    },
}

HELPLINE_TEXT = {
    "en": {
        "title": "Cybercrime Helpline (India)",
        "number": "1930",
        "portal_url": "https://cybercrime.gov.in",
        "call_btn": "Call Now (1930)",
        "report_btn": "Report Cybercrime",
        "when_to_call": "Call 1930 immediately if you have lost money, shared an OTP/PIN, clicked a suspicious banking link, or noticed unauthorized transactions. Reporting within the first few hours improves the chance of freezing stolen funds.",
        "high_risk_banner": "High risk detected! Do not respond to the sender or transfer any money.",
    },
    "ta": {
        "title": "சைபர் கிரைம் உதவி எண் (இந்தியா)",
        "number": "1930",
        "portal_url": "https://cybercrime.gov.in",
        "call_btn": "இப்போது அழைக்கவும் (1930)",
        "report_btn": "சைபர் கிரைம் புகார் அளிக்க",
        "when_to_call": "நீங்கள் பணம் இழந்திருந்தாலோ, OTP/PIN பகிர்ந்திருந்தாலோ, சந்தேகத்திற்குரிய வங்கி லிங்கை கிளிக் செய்திருந்தாலோ அல்லது அனுமதியற்ற பரிவர்த்தனையைக் கண்டாலோ உடனே 1930 எண்ணை அழைக்கவும்.",
        "high_risk_banner": "அதிக ஆபத்து கண்டறியப்பட்டது! அனுப்பியவருக்குப் பதிலளிக்கவோ பணம் அனுப்பவோ வேண்டாம்.",
    },
    "hi": {
        "title": "साइबर क्राइम हेल्पलाइन (भारत)",
        "number": "1930",
        "portal_url": "https://cybercrime.gov.in",
        "call_btn": "अभी कॉल करें (1930)",
        "report_btn": "साइबर क्राइम रिपोर्ट करें",
        "when_to_call": "यदि आपने पैसे खो दिए हैं, OTP/PIN साझा कर दिया है, संदिग्ध बैंक लिंक पर क्लिक किया है या अनधिकृत लेनदेन देखा है, तो तुरंत 1930 पर कॉल करें।",
        "high_risk_banner": "उच्च जोखिम पाया गया! भेजने वाले को जवाब न दें और कोई पैसा न भेजें।",
    },
}

DISCLAIMER_NOTE = {
    "en": "Experimental model-based assessment — not a guaranteed probability of fraud. Possible scenarios are informational patterns, not proof against any specific sender.",
    "ta": "பரிசோதனை மாதிரி அடிப்படையிலான மதிப்பீடு — இது மோசடிக்கான உத்தரவாதமான நிகழ்தகவு அல்ல. சாத்தியமான சூழல்கள் தகவல் வழிகாட்டுதலுக்கானவை மட்டுமே.",
    "hi": "प्रयोगात्मक मॉडल-आधारित मूल्यांकन — यह धोखाधड़ी की गारंटीड संभावना नहीं है। संभावित परिदृश्य केवल जानकारी के लिए हैं, किसी व्यक्ति के विरुद्ध प्रमाण नहीं।",
}


def get_phrase_explanation(reason_key: str, lang: str) -> str:
    entry = PHRASE_EXPLANATIONS.get(reason_key, {})
    return entry.get(lang) or entry.get("en", "This phrase matches a common suspicious communication pattern.")


def get_category_explanation(category: str, lang: str) -> Dict:
    cat_entry = CATEGORY_INFO.get(category) or CATEGORY_INFO["uncertain"]
    return cat_entry.get(lang) or cat_entry["en"]


def get_risk_label(level: str, lang: str) -> str:
    return RISK_LABELS.get(lang, RISK_LABELS["en"]).get(level, level)


def get_sender_status_label(status: str, lang: str) -> str:
    return SENDER_STATUS_LABELS.get(lang, SENDER_STATUS_LABELS["en"]).get(status, status)


def get_helpline_info(lang: str) -> Dict:
    return HELPLINE_TEXT.get(lang, HELPLINE_TEXT["en"])


def get_disclaimer(lang: str) -> str:
    return DISCLAIMER_NOTE.get(lang, DISCLAIMER_NOTE["en"])
