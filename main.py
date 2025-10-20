# main.py — SMS Forwarder (final: dynamic header + each line in its own <pre> block)
# Features:
# - Dynamic title (Service + Country + Flag)
# - Each data line in its own <pre> (no blank lines between blocks)
# - Robust OTP extraction (4-8 digits, supports Arabic-Indic digits and "123-456" forms)
# - Country detection by prefix using a large COUNTRY_CODES map (many countries)
# - Buttons: Number Channel & Contact Developer
# - Save seen UIDs to state.json to avoid re-sending new ones

import asyncio
import aiohttp
import json
import os
import re
import html
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup

# ================== CONFIG ==================
API_URL = "http://147.135.212.197/crapi/bo/viewstats?token=RE5YRDRSQlWHV5NYiE-KSoVTknyJf3ldWY-JR2GWkF94dGxSRI-I&records=50"
BOT_TOKEN = "6166380598:AAGyA1KEy4eZKrN7Zw75eWAM2EAHHaNpG_U"
CHAT_ID = -1002940220045
STATE_FILE = "state.json"
CHECK_INTERVAL = 5  # seconds
# ============================================

bot = Bot(token=BOT_TOKEN)

# ------------------ COUNTRY CODES (prefix -> "🇳🇵 Nepal" style) ------------------
# Large list covering many country calling codes. If you need extra countries,
# tell me and I'll append.
COUNTRY_CODES = {
    "1": "🇺🇸 USA/Canada",
    "7": "🇷🇺 Russia",
    "20": "🇪🇬 Egypt",
    "27": "🇿🇦 South Africa",
    "30": "🇬🇷 Greece",
    "31": "🇳🇱 Netherlands",
    "32": "🇧🇪 Belgium",
    "33": "🇫🇷 France",
    "34": "🇪🇸 Spain",
    "36": "🇭🇺 Hungary",
    "39": "🇮🇹 Italy",
    "40": "🇷🇴 Romania",
    "41": "🇨🇭 Switzerland",
    "43": "🇦🇹 Austria",
    "44": "🇬🇧 UK",
    "45": "🇩🇰 Denmark",
    "46": "🇸🇪 Sweden",
    "47": "🇳🇴 Norway",
    "48": "🇵🇱 Poland",
    "49": "🇩🇪 Germany",
    "51": "🇵🇪 Peru",
    "52": "🇲🇽 Mexico",
    "53": "🇨🇺 Cuba",
    "54": "🇦🇷 Argentina",
    "55": "🇧🇷 Brazil",
    "56": "🇨🇱 Chile",
    "57": "🇨🇴 Colombia",
    "58": "🇻🇪 Venezuela",
    "60": "🇲🇾 Malaysia",
    "61": "🇦🇺 Australia",
    "62": "🇮🇩 Indonesia",
    "63": "🇵🇭 Philippines",
    "64": "🇳🇿 New Zealand",
    "65": "🇸🇬 Singapore",
    "66": "🇹🇭 Thailand",
    "81": "🇯🇵 Japan",
    "82": "🇰🇷 South Korea",
    "84": "🇻🇳 Vietnam",
    "86": "🇨🇳 China",
    "90": "🇹🇷 Turkey",
    "91": "🇮🇳 India",
    "92": "🇵🇰 Pakistan",
    "93": "🇦🇫 Afghanistan",
    "94": "🇱🇰 Sri Lanka",
    "95": "🇲🇲 Myanmar",
    "98": "🇮🇷 Iran",
    "211": "🇸🇸 South Sudan",
    "212": "🇲🇦 Morocco",
    "213": "🇩🇿 Algeria",
    "216": "🇹🇳 Tunisia",
    "218": "🇱🇾 Libya",
    "220": "🇬🇲 Gambia",
    "221": "🇸🇳 Senegal",
    "222": "🇲🇷 Mauritania",
    "223": "🇲🇱 Mali",
    "224": "🇬🇶 Equatorial Guinea",
    "225": "🇨🇮 Ivory Coast",
    "226": "🇧🇫 Burkina Faso",
    "227": "🇳🇪 Niger",
    "228": "🇹🇬 Togo",
    "229": "🇧🇯 Benin",
    "230": "🇲🇺 Mauritius",
    "231": "🇱🇷 Liberia",
    "232": "🇸🇱 Sierra Leone",
    "233": "🇬🇭 Ghana",
    "234": "🇳🇬 Nigeria",
    "235": "🇹🇩 Chad",
    "236": "🇨🇫 Central African Republic",
    "237": "🇨🇲 Cameroon",
    "238": "🇨🇻 Cape Verde",
    "239": "🇸🇹 Sao Tome & Principe",
    "240": "🇬🇶 Equatorial Guinea",
    "241": "🇬🇦 Gabon",
    "242": "🇨🇬 Congo",
    "243": "🇨🇩 DR Congo",
    "244": "🇦🇴 Angola",
    "245": "🇬🇼 Guinea-Bissau",
    "246": "🇮🇨 British Indian Ocean",
    "248": "🇸🇨 Seychelles",
    "249": "🇸🇩 Sudan",
    "250": "🇷🇼 Rwanda",
    "251": "🇪🇹 Ethiopia",
    "252": "🇸🇴 Somalia",
    "253": "🇩🇯 Djibouti",
    "254": "🇰🇪 Kenya",
    "255": "🇹🇿 Tanzania",
    "256": "🇺🇬 Uganda",
    "257": "🇧🇮 Burundi",
    "258": "🇲🇿 Mozambique",
    "260": "🇿🇲 Zambia",
    "261": "🇲🇬 Madagascar",
    "262": "🇷🇪 Réunion",
    "263": "🇿🇼 Zimbabwe",
    "264": "🇳🇦 Namibia",
    "265": "🇲🇼 Malawi",
    "266": "🇱🇸 Lesotho",
    "267": "🇧🇼 Botswana",
    "268": "🇸🇿 Eswatini",
    "269": "🇰🇲 Comoros",
    "290": "🇸🇭 Saint Helena",
    "291": "🇪🇷 Eritrea",
    "297": "🇦🇼 Aruba",
    "298": "🇫🇴 Faroe Islands",
    "299": "🇬🇱 Greenland",
    "350": "🇬🇮 Gibraltar",
    "351": "🇵🇹 Portugal",
    "352": "🇱🇺 Luxembourg",
    "353": "🇮🇪 Ireland",
    "354": "🇮🇸 Iceland",
    "355": "🇦🇱 Albania",
    "356": "🇲🇹 Malta",
    "357": "🇨🇾 Cyprus",
    "358": "🇫🇮 Finland",
    "359": "🇧🇬 Bulgaria",
    "370": "🇱🇹 Lithuania",
    "371": "🇱🇻 Latvia",
    "372": "🇪🇪 Estonia",
    "373": "🇲🇩 Moldova",
    "374": "🇦🇲 Armenia",
    "375": "🇧🇾 Belarus",
    "376": "🇦🇩 Andorra",
    "377": "🇲🇨 Monaco",
    "378": "🇸🇲 San Marino",
    "379": "🇻🇦 Vatican",
    "380": "🇺🇦 Ukraine",
    "381": "🇷🇸 Serbia",
    "382": "🇲🇪 Montenegro",
    "383": "🇽🇰 Kosovo",
    "385": "🇭🇷 Croatia",
    "386": "🇸🇮 Slovenia",
    "387": "🇧🇦 Bosnia & Herzegovina",
    "389": "🇲🇰 North Macedonia",
    "420": "🇨🇿 Czech Republic",
    "421": "🇸🇰 Slovakia",
    "423": "🇱🇮 Liechtenstein",
    "500": "🇬🇬 Guernsey",
    "501": "🇧🇿 Belize",
    "502": "🇬🇹 Guatemala",
    "503": "🇸🇻 El Salvador",
    "504": "🇭🇳 Honduras",
    "505": "🇳🇮 Nicaragua",
    "506": "🇨🇷 Costa Rica",
    "507": "🇵🇦 Panama",
    "508": "🇸🇧 Saint Pierre & Miquelon",
    "509": "🇭🇹 Haiti",
    "590": "🇬🇵 Guadeloupe",
    "591": "🇧🇴 Bolivia",
    "592": "🇬🇾 Guyana",
    "593": "🇪🇨 Ecuador",
    "594": "🇬🇫 French Guiana",
    "595": "🇵🇾 Paraguay",
    "596": "🇲🇶 Martinique",
    "597": "🇸🇷 Suriname",
    "598": "🇺🇾 Uruguay",
    "599": "🇨🇼 Curaçao",
    "670": "🇹🇱 Timor-Leste",
    "672": "🇦🇺 Australian External Territories",
    "673": "🇧🇳 Brunei",
    "674": "🇳🇫 Norfolk Island",
    "675": "🇵🇬 Papua New Guinea",
    "676": "🇹🇴 Tonga",
    "677": "🇸🇧 Solomon Islands",
    "678": "🇻🇺 Vanuatu",
    "679": "🇫🇯 Fiji",
    "680": "🇵🇼 Palau",
    "681": "🇧🇱 Saint Barthélemy",
    "682": "🇼🇸 Samoa",
    "683": "🇰🇮 Kiribati",
    "685": "🇹🇼 Tonga",  # note: some small islands share ranges
    "686": "🇹🇻 Tuvalu",
    "687": "🇳🇨 New Caledonia",
    "688": "🇳🇫",
    "689": "🇵🇫 French Polynesia",
    "690": "🇹🇰 Tokelau",
    "691": "🇵🇼 Micronesia",
    "692": "🇲🇭 Marshall Islands",
    "850": "🇰🇵 North Korea",
    "852": "🇭🇰 Hong Kong",
    "853": "🇲🇴 Macau",
    "855": "🇰🇭 Cambodia",
    "856": "🇱🇦 Laos",
    "880": "🇧🇩 Bangladesh",
    "886": "🇹🇼 Taiwan",
    "960": "🇲🇻 Maldives",
    "961": "🇱🇧 Lebanon",
    "962": "🇯🇴 Jordan",
    "963": "🇸🇾 Syria",
    "964": "🇮🇶 Iraq",
    "965": "🇰🇼 Kuwait",
    "966": "🇸🇦 Saudi Arabia",
    "967": "🇾🇪 Yemen",
    "968": "🇴🇲 Oman",
    "970": "🇵🇸 Palestine",
    "971": "🇦🇪 UAE",
    "972": "🇮🇱 Israel",
    "973": "🇧🇭 Bahrain",
    "974": "🇶🇦 Qatar",
    "975": "🇧🇹 Bhutan",
    "976": "🇲🇳 Mongolia",
    "977": "🇳🇵 Nepal",
    "992": "🇹🇯 Tajikistan",
    "993": "🇹🇲 Turkmenistan",
    "994": "🇦🇿 Azerbaijan",
    "995": "🇬🇪 Georgia",
    "996": "🇰🇬 Kyrgyzstan",
    "998": "🇺🇿 Uzbekistan"
}
# ------------------------------------------------------------------------------------

def detect_country(num):
    num = str(num).lstrip("+")
    for code, country in sorted(COUNTRY_CODES.items(), key=lambda x: -len(x[0])):
        if num.startswith(code):
            return country
    return "🌍 Unknown"

# ------------------ STATE ------------------
def load_state():
    if not os.path.exists(STATE_FILE):
        return {"seen": []}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            data.setdefault("seen", [])
            return data
    except Exception:
        return {"seen": []}

def save_state(state):
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("⚠️ Error saving state:", e)

# ------------------ FETCH API ------------------
async def fetch_api():
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(API_URL, timeout=15) as resp:
                text = await resp.text()
                # try parse JSON safely
                try:
                    data = json.loads(text)
                except Exception:
                    print("⚠️ API response not JSON, raw text:")
                    print(text[:1000])
                    return None
                # support both {"data":[...]} and direct list
                if isinstance(data, dict) and "data" in data:
                    return data
                elif isinstance(data, list):
                    return {"data": data}
                else:
                    return data
    except Exception as e:
        print("⚠️ API Error:", e)
        return None

# ------------------ HELPERS ------------------
def make_uid(item):
    # safe access even if item is a string
    try:
        return f"{item.get('dt','')}|{item.get('num','')}|{item.get('message','')}"
    except Exception:
        return str(item)

def mask_number(num):
    s = str(num)
    digits = re.sub(r"\D", "", s)
    n = len(digits)
    if n <= 4:
        return digits
    mid = n // 2
    start = max(1, mid - 1)
    end = start + 2
    if end > n:
        end = n
        start = max(0, end - 2)
    return digits[:start] + "**" + digits[end:]

# --- Robust OTP extractor (supports Arabic digits and separators) ---
def _to_latin_digits(s: str) -> str:
    if not s:
        return s
    res = []
    for ch in s:
        code = ord(ch)
        if 0x0660 <= code <= 0x0669:
            res.append(chr(ord('0') + (code - 0x0660)))
        elif 0x06F0 <= code <= 0x06F9:
            res.append(chr(ord('0') + (code - 0x06F0)))
        else:
            res.append(ch)
    return "".join(res)

def extract_otp(msg: str) -> str:
    if not msg:
        return "N/A"
    # remove invisible bidi/control chars
    msg_clean = re.sub(r'[\u200e\u200f\u202a-\u202e\u2066-\u2069]', '', msg)
    msg_clean = _to_latin_digits(msg_clean)
    # contiguous 4-8 digits
    m = re.search(r'\d{4,8}', msg_clean)
    if m:
        return m.group(0)
    # groups like 3-3 / 3-4 with separator
    m2 = re.search(r'(\d{3,4})[ \-\u00A0]\s*(\d{3,4})', msg_clean)
    if m2:
        return re.sub(r'\D', '', m2.group(1) + m2.group(2))
    # if parts join to 4-8 digits
    parts = re.findall(r'\d+', msg_clean)
    if parts:
        joined = "".join(parts)
        if 4 <= len(joined) <= 8:
            return joined
    return "N/A"
# --- end OTP extractor ---

def message_buttons():
    keyboard = [
        [
            InlineKeyboardButton("📱 Number Channel", url="https://t.me/speed0speed1"),
            InlineKeyboardButton("👨‍💻 Contact Developer", url="https://t.me/o_k_60")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def escape_for_pre(text: str) -> str:
    """Escape &, <, > for safe HTML inside <pre> and also unescape potential html entities"""
    if text is None:
        return ""
    return html.escape(str(text))

def detect_service(cli: str) -> str:
    if not cli:
        return "Message"
    lc = cli.lower()
    if "tele" in lc:
        return "Telegram"
    if "whats" in lc or "wa" in lc:
        return "WhatsApp"
    if "face" in lc:
        return "Facebook"
    if "insta" in lc:
        return "Instagram"
    if "google" in lc:
        return "Google"
    return cli

def format_msg(item):
    # item expected dict with keys dt, num, cli, message
    num = item.get("num", "")
    cli = item.get("cli", "")
    dt = item.get("dt", "")
    raw_msg = item.get("message", "")
    # normalize message newlines and escape
    msg = raw_msg.replace("\\n", "\n")
    msg_escaped = escape_for_pre(msg)

    country = detect_country(num)
    masked = mask_number(num)
    otp = extract_otp(msg)

    service_name = detect_service(cli)
    title = f"🔥 {service_name} {country} RECEIVED! ✨"

    # Each line in its own <pre> block, with NO blank lines in between
    parts = []
    parts.append(f"<b>{html.escape(title)}</b>")
    parts.append(f"<pre>⏰ Time: {escape_for_pre(dt)}</pre>")
    parts.append(f"<pre>🌍 Country: {escape_for_pre(country)}</pre>")
    parts.append(f"<pre>⚙️ Service: {escape_for_pre(service_name)}</pre>")
    parts.append(f"<pre>☎️ Number: {escape_for_pre(masked)}</pre>")
    parts.append(f"<pre>🔑 OTP: {escape_for_pre(otp)}</pre>")
    parts.append(f"<pre>💬 Full Message:\n{msg_escaped}</pre>")

    return "\n".join(parts)

# ------------------ MAIN WORKER ------------------
async def main():
    state = load_state()
    seen = set(state.get("seen", []))

    print("🚀 SMS Ziad Bot Started!")

    # startup ping
    try:
        await bot.send_message(chat_id=CHAT_ID, text="🚀 <b>SMS Ziad Bot Started Successfully!</b>", parse_mode="HTML")
    except Exception as e:
        print("⚠️ Failed to send startup message:", e)

    # On first run: send all existing messages once (as requested earlier)
    data = await fetch_api()
    if data and isinstance(data, dict) and "data" in data and isinstance(data["data"], list):
        for item in data["data"]:
            try:
                text = format_msg(item)
                await bot.send_message(chat_id=CHAT_ID, text=text, parse_mode="HTML", reply_markup=message_buttons())
                await asyncio.sleep(1.2)
            except Exception as e:
                print("⚠️ Error sending old message:", e)

    print("✅ Finished sending existing messages. Now watching for new ones...")

    # Watch loop
    while True:
        data = await fetch_api()
        if not data or "data" not in data:
            await asyncio.sleep(CHECK_INTERVAL)
            continue

        items = data["data"]
        if not isinstance(items, list):
            await asyncio.sleep(CHECK_INTERVAL)
            continue

        for item in items:
            uid = make_uid(item)
            if uid in seen:
                continue

            text = format_msg(item)
            try:
                await bot.send_message(chat_id=CHAT_ID, text=text, parse_mode="HTML", reply_markup=message_buttons())
                print(f"✅ Sent message from {item.get('num','Unknown')}")
            except Exception as e:
                print(f"⚠️ Telegram send error: {e}")

            seen.add(uid)
            state["seen"] = list(seen)
            save_state(state)

            await asyncio.sleep(2)

        await asyncio.sleep(CHECK_INTERVAL)

# ------------------ ENTRY POINT ------------------
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Exited by user.")