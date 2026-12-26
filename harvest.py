import asyncio
import concurrent.futures
import html
import json
import os
import random
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime, parsedate_to_datetime
from xml.sax.saxutils import escape

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

# All 77 curated AI, Cybersecurity, Exploits, RU, CN & EN Telegram channels
TELEGRAM_CHANNELS = [
    "ai_newz", "data_secrets", "neuraldvig", "rybolos_channel", "python2day",
    "ai2smm", "lobushkin", "ai_machinelearning_big_data", "prompter_ru", "neuroprft",
    "ai_exee", "ai4telegram", "zaihuapd", "xhqcankao", "GodlyNews1", "DNSPODT",
    "aigc1024", "OneMillion_AI", "AI_News_CN", "AI_Copilot_Channel", "ShareCentre",
    "cnbeta_com", "NewlearnerChannel", "hatschannel", "seeallochnaya", "gonzo_ML",
    "neurohive", "allpromptsru", "socialbotaii", "AI_Best_Tools",
    "Artificial_intelligence_in", "denissexy", "ai_happens", "hiaimedia", "gptpublic",
    "strangedalle", "neural_houses", "dailyprompts", "tips_ai", "githubtrending",
    "deep_learning_proj", "LLM_learning", "machinelearningresearchnews", "scopeofai",
    "rollerrolling", "apiyinews", "exploitex", "pgkj666", "pk_fns", "prompt",
    "github_repos", "xinyuanai", "CodeProgrammer", "llmsecurity", "cvebird",
    "Daily_Writeups", "ethicalhackingtoday", "GithubRedTeam", "CyberSecurityforall24",
    "open_source_friend", "code_stars", "Ai_zon", "SkipCI", "thebugbountyhunter",
    "news4hack", "BlueRedTeam", "learnexploit", "theexploitlabx", "freecodecs",
    "ptescalator", "bizone_channel", "avleonovrus", "hexlet_ru", "habr_ai",
    "YuKongA13579", "lsposed", "linux_do_channel", "King_network7", "avencoresyt",
]

SECURITY_TG_LOWER = {
    "cvebird", "daily_writeups", "ethicalhackingtoday", "githubredteam",
    "cybersecurityforall24", "llmsecurity", "exploitex", "thebugbountyhunter",
    "news4hack", "blueredteam", "learnexploit", "theexploitlabx",
    "ptescalator", "bizone_channel", "avleonovrus", "hexlet_ru",
    "yukonga13579", "lsposed",
}

REDDIT_SUBREDDITS = [
    "LocalLLaMA",
    "netsec",
    "bugbounty",
    "ChatGPTJailbreak",
    "huggingface",
    "ReverseEngineering",
    "cybersecurity",
    "selfhosted",
    "Qoder",
    "eFreebies",
    "SideProject",
]

# Top AI & Cybersecurity X accounts fetched for FREE via public RSS mirrors
X_ACCOUNTS = [
    "OpenAI",
    "AnthropicAI",
    "GoogleDeepMind",
    "Alibaba_Qwen",
    "deepseek_ai",
    "karpathy",
    "_akhaliq",
    "Qoder_AI",
    "vxunderground",
    "0xdea",
    "gynvael",
    "DailyDarkWeb",
    "thegrugq",
    "binitamshah",
    "NahamSec",
    "jhaddix",
]

X_RSS_MIRRORS = [
    "https://xcancel.com/{user}/rss",
    "https://nitter.poast.org/{user}/rss",
    "https://nitter.privacyredirect.com/{user}/rss",
    "https://nitter.space/{user}/rss",
    "https://lightbrd.com/{user}/rss",
]

# All 82 curated + underground + PoC/Nuclei RSS/Atom feeds scanned concurrently every 30 minutes
RSS_FEEDS = [
    {'name': 'Google DeepMind', 'url': 'https://deepmind.google/blog/rss.xml'},
    {'name': 'Google Research', 'url': 'https://research.google/blog/rss/'},
    {'name': 'Google AI', 'url': 'https://blog.google/innovation-and-ai/technology/ai/rss/'},
    {'name': 'Hugging Face Blog', 'url': 'https://huggingface.co/blog/feed.xml'},
    {'name': 'Mistral AI News', 'url': 'https://mistral.ai/news/rss'},
    {'name': 'NVIDIA Blog', 'url': 'https://blogs.nvidia.com/feed/'},
    {'name': 'AWS Machine Learning', 'url': 'https://aws.amazon.com/blogs/machine-learning/feed/'},
    {'name': 'Cloudflare AI', 'url': 'https://blog.cloudflare.com/tag/ai/rss/'},
    {'name': 'Apple Machine Learning Research', 'url': 'https://machinelearning.apple.com/rss.xml'},
    {'name': 'GitHub AI and ML', 'url': 'https://github.blog/ai-and-ml/feed/'},
    {'name': 'TechCrunch AI', 'url': 'https://techcrunch.com/category/artificial-intelligence/feed/'},
    {'name': 'The Verge AI', 'url': 'https://www.theverge.com/rss/ai-artificial-intelligence/index.xml'},
    {'name': 'Ars Technica AI', 'url': 'https://arstechnica.com/ai/feed/'},
    {'name': 'WIRED AI', 'url': 'https://www.wired.com/feed/tag/ai/latest/rss'},
    {'name': 'MIT Technology Review AI', 'url': 'https://www.technologyreview.com/topic/artificial-intelligence/feed'},
    {'name': 'MIT News AI', 'url': 'https://news.mit.edu/rss/topic/artificial-intelligence2'},
    {'name': 'The Decoder', 'url': 'https://the-decoder.com/feed/'},
    {'name': 'MarkTechPost', 'url': 'https://www.marktechpost.com/feed/'},
    {'name': 'arXiv Artificial Intelligence', 'url': 'https://rss.arxiv.org/rss/cs.AI'},
    {'name': 'BAIR Blog', 'url': 'https://bair.berkeley.edu/blog/feed.xml'},
    {'name': 'Simon Willison — LLMs', 'url': 'https://simonwillison.net/tags/llms.atom'},
    {'name': 'Ahead of AI — Sebastian Raschka', 'url': 'https://magazine.sebastianraschka.com/feed'},
    {'name': 'Interconnects — AI analysis', 'url': 'https://www.interconnects.ai/feed'},
    {'name': 'Import AI — Jack Clark', 'url': 'https://importai.substack.com/feed'},
    {'name': 'Anthropic News (AI RSS Feeds)', 'url': 'https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/anthropic-news.xml'},
    {'name': 'Anthropic Research (AI RSS Feeds)', 'url': 'https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/anthropic-research.xml'},
    {'name': 'Claude News (AI RSS Feeds)', 'url': 'https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/claude-news.xml'},
    {'name': 'Cohere Blog (AI RSS Feeds)', 'url': 'https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/cohere-blog.xml'},
    {'name': 'AISI Blog (AI RSS Feeds)', 'url': 'https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/aisi-blog.xml'},
    {'name': 'Cosine Blog (AI RSS Feeds)', 'url': 'https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/cosine-blog.xml'},
    {'name': 'TLDR AI (AI RSS Feeds)', 'url': 'https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/tldr-ai.xml'},
    {'name': 'SpaceX AI News (AI RSS Feeds)', 'url': 'https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/spacex-ai-news.xml'},
    {'name': 'Product Hunt AI', 'url': 'https://www.producthunt.com/feed?category=artificial-intelligence'},
    {'name': 'The Rundown AI', 'url': 'https://rss.beehiiv.com/feeds/2R3C6Bt5wj.xml'},
    {'name': 'The Hacker News (AI Security)', 'url': 'https://feeds.feedburner.com/TheHackersNews'},
    {'name': 'Dark Reading', 'url': 'https://www.darkreading.com/rss.xml'},
    {'name': 'SecurityWeek (AI Threats)', 'url': 'https://www.securityweek.com/feed/'},
    {'name': 'Habr InfoSec (RU)', 'url': 'https://habr.com/ru/rss/hubs/infosecurity/articles/all/'},
    {'name': 'Xakep.ru (RU)', 'url': 'https://xakep.ru/feed/'},
    {'name': 'Awesome Uncensored AI Models (GitHub)', 'url': 'https://github.com/Anil-matcha/awesome-uncensored-ai-models/commits.atom'},
    {'name': 'Awesome AI Pentesting (GitHub)', 'url': 'https://github.com/skyvanguard/awesome-ai-pentesting/commits.atom'},
    {'name': 'Awesome LLM Red Teaming (GitHub)', 'url': 'https://github.com/user1342/Awesome-LLM-Red-Teaming/commits.atom'},
    {'name': 'Awesome LLM Security Tools (GitHub)', 'url': 'https://github.com/d1pakda5/awesome-llm-security-tool/commits.atom'},
    {'name': 'Red-Team ArXiv Paper Updates (GitHub)', 'url': 'https://github.com/chen37058/Red-Team-Arxiv-Paper-Update/commits.atom'},
    {'name': 'DeepDarkCTI Dark Web Sources (GitHub)', 'url': 'https://github.com/fastfire/deepdarkCTI/commits.atom'},
    {'name': 'Exploit-DB Official RSS', 'url': 'https://www.exploit-db.com/rss.xml'},
    {'name': 'BleepingComputer Security', 'url': 'https://www.bleepingcomputer.com/feed/'},
    {'name': 'Packet Storm Exploits', 'url': 'https://rss.packetstormsecurity.com/files/tags/exploit/'},
    {'name': 'Zero Day Initiative (ZDI)', 'url': 'https://www.zerodayinitiative.com/rss/published/'},
    {'name': 'OpenNet.ru InfoSec (RU)', 'url': 'https://www.opennet.ru/opennews/opennews_sec.rss'},
    {'name': 'Qoder Official Announcements', 'url': 'https://forum.qoder.com/c/announcements/7.rss'},
    {'name': 'Agentic Index Coding Agents', 'url': 'https://agenticindex.io/feeds/coding-agents.xml'},
    {'name': 'FreeTokens AI Credits (GitHub)', 'url': 'https://github.com/luongnv89/freetokens/commits.atom'},
    {'name': 'Free AI API Quotas (GitHub)', 'url': 'https://github.com/alexlifexyz/free-ai-quota/commits.atom'},
    {'name': 'Free LLM API Resources (GitHub)', 'url': 'https://github.com/raullenchai/free-llm-api-resources/commits.atom'},
    {'name': 'Free AI APIs 100+ (GitHub)', 'url': 'https://github.com/OuterSpacee/free-ai-apis/commits.atom'},
    {'name': 'Free AI API Credits Dir (GitHub)', 'url': 'https://github.com/abhiworkspace-atomic/free-ai-api-credits/commits.atom'},
    {'name': 'Awesome Free AI Credits (GitHub)', 'url': 'https://github.com/aifree-dev/awesome-free-ai-credits/commits.atom'},
    {'name': 'Bootstrapped AI Credits (GitHub)', 'url': 'https://github.com/aidenixai/bootstrapped-credits/commits.atom'},
    {'name': 'GitHub Black Friday Deals (mRs)', 'url': 'https://github.com/mRs-/Black-Friday-Deals/commits/master.atom'},
    {'name': 'GitHub Black Friday Deals (Pimjo)', 'url': 'https://github.com/Pimjo/black-friday-deals/commits/main.atom'},
    {'name': 'SecLists Full Disclosure', 'url': 'https://seclists.org/rss/fulldisclosure.rss', 'boost': 460},
    {'name': 'Sploitus Exploit Feed', 'url': 'https://sploitus.com/rss', 'boost': 470},
    {'name': 'VulDB Recent CVEs', 'url': 'https://vuldb.com/?rss.recent', 'boost': 430},
    {'name': 'Dark Web Informer', 'url': 'https://darkwebinformer.com/feed', 'boost': 460},
    {'name': 'DataBreaches.net', 'url': 'https://databreaches.net/feed/', 'boost': 440},
    {'name': '4hou Security (CN)', 'url': 'https://www.4hou.com/feed', 'boost': 420},
    {'name': 'watchTowr Labs', 'url': 'https://labs.watchtowr.com/rss/', 'boost': 520},
    {'name': 'PortSwigger Research', 'url': 'https://portswigger.net/research/rss', 'boost': 500},
    {'name': 'Google Project Zero', 'url': 'https://googleprojectzero.blogspot.com/feeds/posts/default?alt=rss', 'boost': 520},
    {'name': 'SANS Internet Storm Center', 'url': 'https://isc.sans.edu/rssfeed.xml', 'boost': 430},
    {'name': 'Securelist (Kaspersky)', 'url': 'https://securelist.com/feed', 'boost': 440},
    {'name': 'Cisco Talos Intelligence', 'url': 'https://blog.talosintelligence.com/rss', 'boost': 440},
    {'name': 'SentinelLabs', 'url': 'https://sentinelone.com/labs/feed', 'boost': 450},
    {'name': 'Bishop Fox Blog', 'url': 'https://bishopfox.com/feeds/blog.rss', 'boost': 450},
    {'name': 'InfoSec Write-ups', 'url': 'https://infosecwriteups.com/feed', 'boost': 430},
    {'name': 'Wiz Cloud & AI Security', 'url': 'https://www.wiz.io/feed/tag/security/rss.xml', 'boost': 480},
    {'name': 'Eclypsium Firmware Security', 'url': 'https://eclypsium.com/feed/', 'boost': 440},
    {'name': 'CISA All Advisories', 'url': 'https://www.cisa.gov/cybersecurity-advisories/all.xml', 'boost': 470},
    {'name': 'Troy Hunt (HIBP)', 'url': 'https://www.troyhunt.com/rss/', 'boost': 460},
    {'name': 'PoC-in-GitHub (nomi-sec)', 'url': 'https://github.com/nomi-sec/PoC-in-GitHub/commits.atom', 'boost': 510, 'cve_only': True},
    {'name': 'Nuclei Templates CVEs', 'url': 'https://github.com/projectdiscovery/nuclei-templates/commits/main/http/cves.atom', 'boost': 510, 'cve_only': True},
    {'name': 'LINUX DO Top Topics', 'url': 'https://linux.do/top.rss', 'boost': 470},
    {'name': 'LINUX DO Hot Topics', 'url': 'https://linux.do/hot.rss', 'boost': 460},
    {'name': 'Free.com.tw (Free Tech & SaaS)', 'url': 'https://free.com.tw/feed/', 'boost': 460},
    {'name': 'LowEndTalk Offers (VPS & Hosting)', 'url': 'https://lowendtalk.com/categories/offers/feed.rss', 'boost': 450},
    {'name': 'OzBargain Freebies', 'url': 'https://www.ozbargain.com.au/freebies/feed', 'boost': 440},
    {'name': 'TickCoupon Software Giveaways', 'url': 'https://giveaway.tickcoupon.com/feed/', 'boost': 450},
    {'name': 'OneHack Latest (Freebies & Deals)', 'url': 'https://onehack.us/latest.rss', 'boost': 460},
    {'name': '4PDA News & Mods (RU)', 'url': 'https://4pda.to/feed/', 'boost': 450},
    {'name': 'XDA Developers', 'url': 'https://www.xda-developers.com/feed/', 'boost': 440},
]

GITHUB_TRENDING_URLS = [
    "https://github.com/trending?since=daily",
    "https://github.com/trending/python?since=daily",
]

MAX_AGE_HOURS = 36
VIRAL_WINDOW_HOURS = 18
MAX_OUTPUT_ITEMS = 175

STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "have", "your", "into",
    "about", "more", "new", "now", "how", "why", "what", "will", "just", "over",
    "free", "open", "source", "model", "models", "tool", "tools", "using", "based",
    "release", "released", "update", "updated", "launch", "launched", "announcing",
    "introducing", "today", "first", "latest", "best", "guide", "news", "post",
    "github", "reddit", "telegram", "http", "https", "www", "com", "org", "net",
}


def http_get(url: str, timeout: int = 12, accept: str = "*/*") -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": accept,
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(1_800_000)
        return raw.decode("utf-8", errors="replace")


def parse_compact_count(raw: str) -> int:
    s = (raw or "").strip().upper().replace(",", "")
    m = re.match(r"^([\d.]+)\s*([KM])?$", s)
    if not m:
        digits = re.sub(r"[^\d]", "", s)
        return int(digits) if digits else 0
    val = float(m.group(1))
    mult = 1_000_000 if m.group(2) == "M" else (1_000 if m.group(2) == "K" else 1)
    return int(val * mult)


def parse_any_date(raw: str):
    s = (raw or "").strip()
    if not s:
        return None
    try:
        return parsedate_to_datetime(s).astimezone(timezone.utc)
    except Exception:
        pass
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except Exception:
        return None


def telegram_plain_text(fragment: str) -> str:
    def _link_repl(m):
        href = html.unescape(m.group(1)).strip()
        label = html.unescape(re.sub(r"<[^>]+>", " ", m.group(2) or "")).strip()
        label = re.sub(r"\s+", " ", label)
        if re.match(r"^https?://(?:t\.me|telegram\.me)/", href, re.I):
            return label or href
        if not label or href in label:
            return href
        return f"{label} ({href})"

    s = re.sub(
        r'<a\b[^>]*href=["\'](https?://[^"\']+)["\'][^>]*>([\s\S]*?)</a>',
        _link_repl,
        fragment or "",
        flags=re.I,
    )
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</(?:p|div|li|blockquote|pre)>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln).strip()


def extract_telegram_images(block: str) -> list:
    photo_block = re.sub(
        r"<(?:a|i)\b[^>]*tgme_widget_message_user_photo[\s\S]*?</(?:a|i)>",
        "",
        block,
        flags=re.I,
    )
    images = []
    seen = set()

    def _add(raw_u: str):
        u = html.unescape((raw_u or "").strip())
        if u.startswith(("http://", "https://")) and u not in seen:
            seen.add(u)
            images.append(u)

    for pat in (
        r'tgme_widget_message_(?:photo_wrap|video_thumb|grouped_wrap|document_thumb)[^>]*style=["\'][^"\']*background-image\s*:\s*url\([\'"]?(https?://[^\'"\)\s]+)[\'"]?\)',
        r'style=["\'][^"\']*background-image\s*:\s*url\([\'"]?(https?://[^\'"\)\s]+)[\'"]?\)[^>]*tgme_widget_message_(?:photo_wrap|video_thumb|grouped_wrap)',
    ):
        for m in re.finditer(pat, photo_block, re.I):
            _add(m.group(1))

    if not images:
        for pat in (
            r'<video\b[^>]*poster=["\'](https?://[^"\']+)["\']',
            r'link_preview_image[^>]*style=["\'][^"\']*background-image\s*:\s*url\([\'"]?(https?://[^\'"\)\s]+)[\'"]?\)',
            r'background-image\s*:\s*url\([\'"]?(https?://cdn\d*\.telesco\.pe/[^\'"\)\s]+)[\'"]?\)',
            r'<img\b[^>]*src=["\'](https?://cdn\d*\.telesco\.pe/[^"\']+)["\']',
        ):
            m = re.search(pat, photo_block, re.I)
            if m:
                _add(m.group(1))
                break
    return images[:8]




def extract_telegram_videos(block: str) -> list:
    """Extract embedded direct video URLs (<video src="..."> / <source src="...">) from t.me/s/ HTML."""
    videos = []
    seen = set()

    def _add(raw_u: str):
        u = html.unescape((raw_u or "").strip())
        if u.startswith(("http://", "https://")) and u not in seen:
            seen.add(u)
            videos.append(u)

    for pat in (
        r'<video\b[^>]*\bsrc=["\'](https?://[^"\']+)["\']',
        r'<source\b[^>]*\bsrc=["\'](https?://[^"\']+)["\']',
        r'data-video=["\'](https?://[^"\']+)["\']',
        r'(https?://cdn\d*\.telesco\.pe/file/[^"\'\s<>]+\.mp4(?:\?[^"\'\s<>]+)?)',
    ):
        for m in re.finditer(pat, block, re.I):
            _add(m.group(1))
    return videos[:4]


def fetch_telegram_channel(handle: str, cutoff: datetime):
    url = f"https://t.me/s/{urllib.parse.quote(handle)}"
    try:
        page = http_get(url, timeout=12, accept="text/html")
    except Exception:
        return []

    wrappers = list(
        re.finditer(
            r'<div\b[^>]*class=["\'][^"\']*\btgme_widget_message_wrap\b[^"\']*["\'][^>]*>',
            page,
            re.I,
        )
    )
    is_sec = handle.lower() in SECURITY_TG_LOWER
    min_views = 40 if is_sec else 150
    out = []

    for i, w in enumerate(wrappers):
        start = w.start()
        end = wrappers[i + 1].start() if i + 1 < len(wrappers) else len(page)
        block = page[start:end]

        pid_m = re.search(r'data-post=["\']([a-zA-Z0-9_]+/\d+)["\']', block, re.I)
        if not pid_m:
            continue
        post_id = pid_m.group(1)

        txt_m = re.search(
            r'<div\b[^>]*class=["\'][^"\']*\btgme_widget_message_text\b[^"\']*["\'][^>]*>([\s\S]*?)</div>',
            block,
            re.I,
        )
        if not txt_m:
            continue
        body = telegram_plain_text(txt_m.group(1))
        if len(body) < 45:
            continue

        t_m = re.search(r'<time\b[^>]*datetime=["\']([^"\']+)["\']', block, re.I)
        dt = parse_any_date(t_m.group(1)) if t_m else None
        if not dt or dt < cutoff:
            continue

        v_m = re.search(
            r'<(?:span|div)\b[^>]*class=["\'][^"\']*\btgme_widget_message_views\b[^"\']*["\'][^>]*>([\s\S]*?)</(?:span|div)>',
            block,
            re.I,
        )
        views = parse_compact_count(re.sub(r"<[^>]+>", "", v_m.group(1)) if v_m else "")
        if views < min_views:
            continue

        videos = extract_telegram_videos(block)
        images = extract_telegram_images(block)
        is_grouped = bool(re.search(r"tgme_widget_message_grouped_wrap", block, re.I))
        poster = ""
        if videos and not is_grouped and len(videos) == 1:
            # For single-video posts, keep the preview frame as thumbnail fallback instead of a duplicate album image
            poster = images[0] if images else ""
            images = []
        first_line = next((ln.strip() for ln in body.splitlines() if len(ln.strip()) >= 12), body[:140])
        out.append({
            "title": f"[@{handle}] {first_line[:180]}",
            "link": f"https://t.me/{post_id}",
            "description": f"{body[:2200]}\n\nSource: Telegram @{handle} · {views:,} views",
            "pubDate": dt,
            "videos": videos,
            "poster": poster,
            "images": images,
            "source_id": f"tg:{handle.lower()}",
            "score": (500 if is_sec else 0) + min(views, 30000) / 50.0,
        })
    return out[-6:]


def fetch_reddit_subreddit(sub: str, cutoff: datetime):
    url = f"https://www.reddit.com/r/{urllib.parse.quote(sub)}/hot.json?limit=15&raw_json=1"
    try:
        raw = http_get(url, timeout=12, accept="application/json")
        data = json.loads(raw)
    except Exception:
        return []

    out = []
    for child in (data.get("data") or {}).get("children") or []:
        p = child.get("data") or {}
        if p.get("stickied") or p.get("over_18"):
            continue
        ups = int(p.get("ups") or 0)
        if ups < 25:
            continue
        created = p.get("created_utc")
        if not created:
            continue
        dt = datetime.fromtimestamp(float(created), tz=timezone.utc)
        if dt < cutoff:
            continue

        title = (p.get("title") or "").strip()
        if len(title) < 15:
            continue
        permalink = f"https://www.reddit.com{p.get('permalink', '')}"
        ext_url = (p.get("url_overridden_by_dest") or p.get("url") or "").strip()
        selftext = (p.get("selftext") or "").strip()[:1600]

        images = []
        preview_imgs = ((p.get("preview") or {}).get("images") or [])
        if preview_imgs and isinstance(preview_imgs[0], dict):
            u = ((preview_imgs[0].get("source") or {}).get("url") or "").strip()
            if u.startswith(("http://", "https://")):
                images.append(u)
        elif re.search(r"\.(?:jpe?g|png|webp)(?:\?|$)", ext_url, re.I):
            images.append(ext_url)

        desc_parts = [selftext] if selftext else []
        if ext_url and ext_url != permalink:
            desc_parts.append(f"External Link: {ext_url}")
        desc_parts.append(f"Reddit r/{sub} · {ups} upvotes · {int(p.get('num_comments') or 0)} comments")

        out.append({
            "title": f"[r/{sub}] {title[:190]}",
            "link": ext_url if (ext_url.startswith("http") and "reddit.com" not in ext_url and "redd.it" not in ext_url) else permalink,
            "description": "\n\n".join(desc_parts)[:2200],
            "pubDate": dt,
            "images": images,
            "source_id": f"reddit:{sub.lower()}",
            "score": 250 + min(ups, 5000) / 5.0,
        })
    return out[:6]


def pick_working_x_mirror():
    for tpl in X_RSS_MIRRORS:
        test_url = tpl.format(user="OpenAI")
        try:
            xml_txt = http_get(test_url, timeout=8, accept="application/rss+xml,application/xml,text/xml")
            if "<item>" in xml_txt:
                print(f"[+] Active free X RSS mirror selected: {tpl}")
                return tpl
        except Exception:
            continue
    print("[!] All free X RSS mirrors temporarily unavailable; skipping X for this run.")
    return None


def fetch_x_account(user: str, mirror_tpl: str, cutoff: datetime):
    url = mirror_tpl.format(user=urllib.parse.quote(user))
    try:
        xml_txt = http_get(url, timeout=10, accept="application/rss+xml,application/xml,text/xml")
        root = ET.fromstring(xml_txt.encode("utf-8", errors="ignore"))
    except Exception:
        return []

    out = []
    for item in root.findall(".//item")[:8]:
        title = (item.findtext("title") or "").strip()
        if not title or title.startswith("RT by ") or title.startswith("R to "):
            continue
        link = (item.findtext("link") or "").strip()
        m_status = re.search(r"/([a-zA-Z0-9_]+)/status/(\d+)", link)
        canonical_x = f"https://x.com/{m_status.group(1)}/status/{m_status.group(2)}" if m_status else link
        dt = parse_any_date(item.findtext("pubDate") or "")
        if not dt or dt < cutoff:
            continue

        desc_html = item.findtext("description") or ""
        images = [
            html.unescape(m.group(1))
            for m in re.finditer(r'<img\b[^>]*src=["\'](https?://[^"\']+)["\']', desc_html, re.I)
        ][:4]
        clean_desc = telegram_plain_text(desc_html)
        if len(clean_desc) < 35:
            continue

        out.append({
            "title": f"[X @{user}] {title[:180]}",
            "link": canonical_x,
            "description": f"{clean_desc[:2000]}\n\nSource: X @{user}",
            "pubDate": dt,
            "images": images,
            "source_id": f"x:{user.lower()}",
            "score": 400.0,
        })
    return out[:4]




X_DISCOVERY_QUERIES = [
    '("github.com" OR "open source" OR "simulation" OR "built with AI") (AI OR LLM OR agent OR model) min_faves:200 -is:retweet',
    '("free API" OR "free credits" OR "free tier" OR "1 year free" OR "open-weight" OR "just launched") (AI OR LLM OR Claude OR Gemini OR GPT OR DeepSeek OR Qwen) min_faves:150 -is:retweet',
    '("CVE-2026" OR "0day" OR "zero-day" OR "PoC" OR "jailbreak" OR "prompt injection") (exploit OR RCE OR bypass OR github) min_faves:100 -is:retweet',
]


def parse_x_cookie_env() -> dict:
    """Read X session cookies from X_AUTH_TOKEN + X_CT0 or X_COOKIE_STRING (JSON or header string)."""
    auth_token = (os.environ.get("X_AUTH_TOKEN") or "").strip().strip('"').strip("'")
    ct0 = (os.environ.get("X_CT0") or "").strip().strip('"').strip("'")
    if auth_token and ct0:
        return {"auth_token": auth_token, "ct0": ct0}

    raw = (os.environ.get("X_COOKIE_STRING") or "").strip()
    if not raw:
        return {}
    # Support JSON dict or Cookie-Editor JSON array
    if raw.startswith("{") or raw.startswith("["):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                a = str(parsed.get("auth_token") or "").strip()
                c = str(parsed.get("ct0") or "").strip()
                if a and c:
                    return {"auth_token": a, "ct0": c}
            elif isinstance(parsed, list):
                kv = {}
                for entry in parsed:
                    if isinstance(entry, dict) and entry.get("name") in ("auth_token", "ct0"):
                        kv[entry["name"]] = str(entry.get("value") or "").strip()
                if kv.get("auth_token") and kv.get("ct0"):
                    return {"auth_token": kv["auth_token"], "ct0": kv["ct0"]}
        except Exception:
            pass
    # Support semicolon-separated Cookie header string: "auth_token=...; ct0=..."
    kv = {}
    for part in raw.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            k = k.strip()
            if k in ("auth_token", "ct0"):
                kv[k] = v.strip().strip('"').strip("'")
    if kv.get("auth_token") and kv.get("ct0"):
        return kv
    return {}


def _extract_tweet_media(tweet) -> tuple:
    """Return (images: list[str], videos: list[str], poster: str) from a twikit/twifork Tweet object."""
    images, videos = [], []
    poster = ""
    media_list = getattr(tweet, "media", None) or []
    for m in media_list:
        m_type = str(getattr(m, "type", "") or type(m).__name__).lower()
        m_url = str(getattr(m, "media_url", "") or getattr(m, "media_url_https", "") or "").strip()
        if "video" in m_type or "gif" in m_type:
            best_mp4 = ""
            best_br = -1
            streams = getattr(m, "streams", None) or []
            for st in streams:
                su = str(getattr(st, "url", "") or "").strip()
                ct = str(getattr(st, "content_type", "") or "").lower()
                br = int(getattr(st, "bitrate", 0) or 0)
                if su.startswith("http") and ("mp4" in ct or ".mp4" in su) and br >= best_br:
                    best_mp4 = su
                    best_br = br
            if best_mp4 and best_mp4 not in videos:
                videos.append(best_mp4)
                if m_url.startswith("http") and not poster:
                    poster = m_url
            elif m_url.startswith("http") and m_url not in images:
                images.append(m_url)
        elif m_url.startswith("http") and m_url not in images:
            images.append(m_url)
    return images[:4], videos[:2], poster


def _tweet_to_harvest_item(tweet, tag: str, cutoff: datetime, min_faves: int = 0):
    """Convert a twikit/twifork Tweet object into a normalized harvester item dict."""
    if not tweet or getattr(tweet, "retweeted_tweet", None) is not None:
        return None
    text = str(getattr(tweet, "full_text", None) or getattr(tweet, "text", "") or "").strip()
    if len(text) < 40 or text.startswith("RT @"):
        return None

    # Expand shortened t.co links into real destination URLs so Worker extracts GitHub/article links cleanly
    urls_meta = getattr(tweet, "urls", None) or []
    expanded_urls = []
    for uobj in urls_meta:
        if isinstance(uobj, dict):
            short_u = str(uobj.get("url") or "").strip()
            exp_u = str(uobj.get("expanded_url") or "").strip()
        else:
            short_u = str(getattr(uobj, "url", "") or "").strip()
            exp_u = str(getattr(uobj, "expanded_url", "") or "").strip()
        if exp_u.startswith(("http://", "https://")):
            if short_u:
                text = text.replace(short_u, exp_u)
            if not re.match(r"^https?://(?:www\.)?(?:x\.com|twitter\.com|t\.co)/", exp_u, re.I):
                expanded_urls.append(exp_u)

    dt = getattr(tweet, "created_at_datetime", None)
    if dt is not None:
        dt = dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    else:
        dt = parse_any_date(str(getattr(tweet, "created_at", "") or ""))
    if not dt or dt < cutoff:
        return None

    likes = int(getattr(tweet, "favorite_count", 0) or 0)
    retweets = int(getattr(tweet, "retweet_count", 0) or 0)
    raw_views = getattr(tweet, "view_count", 0)
    try:
        views = int(str(raw_views or "0").replace(",", ""))
    except Exception:
        views = 0

    if min_faves and likes < min_faves and views < (min_faves * 100):
        return None

    user = getattr(tweet, "user", None)
    screen_name = str(getattr(user, "screen_name", "") or "unknown").strip()
    tweet_id = str(getattr(tweet, "id", "") or "").strip()
    if not tweet_id:
        return None

    link = f"https://x.com/{screen_name}/status/{tweet_id}"
    images, videos, poster = _extract_tweet_media(tweet)
    if videos and len(videos) == 1 and not images:
        pass
    elif videos and len(videos) == 1 and poster and poster in images:
        images = [im for im in images if im != poster]

    clean_first = next((ln.strip() for ln in text.splitlines() if len(ln.strip()) >= 12), text[:160])
    clean_first = re.sub(r"https?://\S+", "", clean_first).strip() or text[:160]
    engagement_line = f"Source: X @{screen_name} ({tag}) · {likes:,} likes · {retweets:,} RTs"
    if views > 0:
        engagement_line += f" · {views:,} views"
    extra_links = f"\nExternal Links: {', '.join(expanded_urls[:3])}" if expanded_urls else ""

    return {
        "title": f"[X @{screen_name}] {clean_first[:180]}",
        "link": link,
        "description": f"{text[:2000]}{extra_links}\n\n{engagement_line}",
        "pubDate": dt,
        "images": images,
        "videos": videos,
        "poster": poster,
        "source_id": f"x:{screen_name.lower()}",
        "score": 440.0 + min(likes, 10000) / 25.0 + min(retweets, 3000) / 15.0,
    }


async def _fetch_x_cookies_async(cookies: dict, cutoff: datetime) -> list:
    from twikit import Client

    try:
        client = Client("en-US", impersonate="chrome124")
    except TypeError:
        client = Client("en-US")

    client.set_cookies(cookies)

    if hasattr(client, "is_logged_in"):
        try:
            ok = await client.is_logged_in()
            if not ok:
                print("[!] X session cookies expired or invalid; falling back to public RSS mirrors.")
                return []
        except Exception as err:
            print(f"[!] X cookie login check warning ({err}); attempting timeline anyway...")

    results = []
    seen_ids = set()

    # 1. Algorithmic "For You" suggestions timeline (discovers viral posts from ANY account!)
    try:
        timeline = await client.get_timeline(count=25)
        for tw in timeline or []:
            it = _tweet_to_harvest_item(tw, "ForYou", cutoff, min_faves=40)
            if it and it["link"] not in seen_ids:
                seen_ids.add(it["link"])
                results.append(it)
        print(f"[+] X ForYou timeline yielded {len(results)} fresh items.")
    except Exception as err:
        print(f"[!] X ForYou timeline error: {err}")

    # 2. Global Viral Discovery Searches (3 high-signal queries, polite delay between calls)
    for idx, q in enumerate(X_DISCOVERY_QUERIES, 1):
        await asyncio.sleep(random.uniform(1.8, 3.0))
        try:
            tweets = await client.search_tweet(q, "Top", count=15)
            added = 0
            for tw in tweets or []:
                it = _tweet_to_harvest_item(tw, f"Discover#{idx}", cutoff, min_faves=80)
                if it and it["link"] not in seen_ids:
                    seen_ids.add(it["link"])
                    results.append(it)
                    added += 1
            print(f"[+] X Discovery query #{idx} yielded {added} fresh items.")
        except Exception as err:
            print(f"[!] X Discovery query #{idx} error: {err}")
            if "429" in str(err) or "TooManyRequests" in type(err).__name__:
                break

    return results


def fetch_x_via_cookies(cutoff: datetime) -> list:
    """Safely run authenticated X ForYou + Viral Discovery if X cookies are configured in env."""
    cookies = parse_x_cookie_env()
    if not cookies:
        return []
    try:
        return asyncio.run(_fetch_x_cookies_async(cookies, cutoff))
    except ImportError:
        print("[!] twifork/twikit not installed; skipping X cookie discovery.")
        return []
    except Exception as err:
        print(f"[!] X cookie discovery failed ({err}); falling back to public mirrors.")
        return []


def fetch_rss_feed(feed: dict, cutoff: datetime):
    url = feed["url"]
    name = feed["name"]
    try:
        xml_txt = http_get(url, timeout=11, accept="application/rss+xml,application/atom+xml,application/xml,text/xml")
    except Exception:
        return []

    blocks = re.findall(r"<item\b[\s\S]*?</item>|<entry\b[\s\S]*?</entry>", xml_txt, re.I)
    out = []
    host = urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")
    for block in blocks[:25]:
        t_m = re.search(r"<title\b[^>]*>([\s\S]*?)</title>", block, re.I)
        title = telegram_plain_text(re.sub(r"<!\[CDATA\[|\]\]>", "", t_m.group(1)) if t_m else "").replace("\n", " ").strip()
        if len(title) < 14:
            continue

        raw_link = ""
        l_tag = re.search(r"<link\b([^>]*)/?\s*>", block, re.I)
        if l_tag and l_tag.group(1):
            href = re.search(r'\bhref=["\']([^"\']+)["\']', l_tag.group(1), re.I)
            if href:
                raw_link = html.unescape(href.group(1)).strip()
        if not raw_link:
            l_m = re.search(r"<link\b[^>]*>([\s\S]*?)</link>|<guid\b[^>]*>([\s\S]*?)</guid>", block, re.I)
            if l_m:
                raw_link = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", (l_m.group(1) or l_m.group(2) or "")).strip())
        link = urllib.parse.urljoin(url, raw_link) if raw_link else ""
        if not link.startswith(("http://", "https://")):
            continue

        dt = None
        for tag in ("pubDate", "published", "updated", "dc:date", "date"):
            dm = re.search(rf"<{tag}\b[^>]*>([\s\S]*?)</{tag}>", block, re.I)
            if dm:
                dt = parse_any_date(re.sub(r"<!\[CDATA\[|\]\]>", "", dm.group(1)))
                if dt:
                    break
        if not dt or dt < cutoff:
            continue

        summary = ""
        for tag in ("content:encoded", "description", "summary", "content"):
            sm = re.search(rf"<{tag}\b[^>]*>([\s\S]*?)</{tag}>", block, re.I)
            if sm:
                summary = telegram_plain_text(re.sub(r"<!\[CDATA\[|\]\]>", "", sm.group(1)))
                if len(summary) >= 20:
                    break

        images = []
        for pat in (
            r'<media:content\b[^>]*\burl=["\'](https?://[^"\']+)["\']',
            r'<media:thumbnail\b[^>]*\burl=["\'](https?://[^"\']+)["\']',
            r'<enclosure\b[^>]*\btype=["\']image/[^"\']+["\'][^>]*\burl=["\'](https?://[^"\']+)["\']',
            r'<img\b[^>]*\bsrc=["\'](https?://[^"\']+)["\']',
        ):
            for im in re.finditer(pat, block, re.I):
                u = html.unescape(im.group(1)).strip()
                if u.startswith(("http://", "https://")) and u not in images:
                    images.append(u)
                if len(images) >= 4:
                    break
            if images:
                break

        if feed.get("cve_only") and not re.search(r"\bCVE-\d{4}-\d{4,7}\b", f"{title} {summary}", re.I):
            continue
        out.append({
            "title": f"[{name}] {title[:190]}",
            "link": link,
            "description": f"{summary[:2000]}\n\nSource: {name}" if summary else f"{title}\n\nSource: {name}",
            "pubDate": dt,
            "images": images,
            "source_id": f"rss:{host}",
            "score": float(feed.get("boost", 380.0)),
        })
        if len(out) >= 4:
            break
    return out


def fetch_github_trending(now: datetime):
    out = []
    seen_repos = set()
    ai_sec_re = re.compile(
        r"\b(ai|llm|gpt|claude|gemini|deepseek|qwen|agent|mcp|rag|ollama|vllm|comfyui|flux|diffusion|"
        r"security|exploit|pentest|cve|vulnerability|red[- ]?team|scanner|osint|reverse|malware|jailbreak|uncensored)\b",
        re.I,
    )
    for url in GITHUB_TRENDING_URLS:
        try:
            page = http_get(url, timeout=12, accept="text/html")
        except Exception:
            continue
        articles = re.findall(r'<article\b[^>]*class=["\'][^"\']*Box-row[^"\']*["\'][^>]*>[\s\S]*?</article>', page, re.I)
        for art in articles[:18]:
            rm = re.search(r'<h2\b[^>]*>[\s\S]*?href=["\']/([^/"\']+/[^/"\']+)["\']', art, re.I)
            if not rm:
                continue
            full_name = rm.group(1).strip()
            if full_name.lower() in seen_repos:
                continue
            pm = re.search(r"<p\b[^>]*>([\s\S]*?)</p>", art, re.I)
            desc = telegram_plain_text(pm.group(1)) if pm else ""
            if not ai_sec_re.search(f"{full_name} {desc}"):
                continue
            today_m = re.search(r"([\d,]+)\s+stars\s+today", art, re.I)
            stars_today = parse_compact_count(today_m.group(1)) if today_m else 0
            if stars_today < 40:
                continue
            seen_repos.add(full_name.lower())
            repo_url = f"https://github.com/{full_name}"
            out.append({
                "title": f"[GitHub Trending] {full_name} (+{stars_today} stars today)",
                "link": repo_url,
                "description": f"{desc}\n\nGitHub Trending Daily: {full_name} (+{stars_today} stars today)\n{repo_url}",
                "pubDate": now,
                "images": [f"https://opengraph.githubassets.com/1/{full_name}"],
                "source_id": "gh:trending",
                "score": 450.0 + min(stars_today, 2000) / 4.0,
            })
    return out[:10]




# Strict Major-Breach-Only Dark Web Ransomware Radar (ignores small/local SMEs)
MAJOR_RANSOMWARE_GROUPS = {
    "lockbit", "lockbit3", "lockbit4", "ransomhub", "clop", "akira", "play",
    "alphv", "blackcat", "medusa", "qilin", "bianlian", "hunters", "dragonforce",
    "incransom", "cactus", "blackbasta", "babuk", "lynx", "safepay", "sarcoma",
    "fog", "sinobi", "everest", "rhysida",
}

MAJOR_BREACH_SECTOR_RE = re.compile(
    r"\b(government|ministry|municipality|parliament|federal|defense|defence|military|police|army|intelligence|"
    r"bank(?:ing)?|financial|fintech|insurance|credit union|payment|exchange|crypto|treasury|tax authority|"
    r"telecom(?:munications?)?|mobile operator|isp|carrier|broadband|satellite|"
    r"airline|aviation|airport|aerospace|railway|metro|port authority|maritime|shipping|"
    r"energy|oil|gas|petroleum|power grid|electric(?:ity)?|utility|nuclear|water authority|"
    r"hospital|healthcare|health system|medical center|pharma(?:ceutical)?|biotech|"
    r"university|institute of technology|ministry of education|"
    r"cloud|datacenter|data center|hosting|cybersecurity|semiconductor|chipmaker|electronics|"
    r"automotive|automaker|manufacturer|corporation|international|global|national|holdings|group)\b",
    re.I,
)

MAJOR_BREACH_DOMAIN_RE = re.compile(
    r"\.(?:gov|gob|gouv|mil|edu|bank)(?:\.[a-z]{2,3})?(?:/|$)|\.(?:ac\.[a-z]{2})(?:/|$)",
    re.I,
)

MASSIVE_LEAK_VOLUME_RE = re.compile(
    r"\b(?:\d+(?:\.\d+)?\s*(?:tb|terabytes?)|(?:[1-9]\d{2,}|\d{1,3},\d{3})\s*(?:gb|gigabytes?)|"
    r"\d+(?:\.\d+)?\s*(?:million|billion)\s*(?:records?|users?|customers?|patients?|accounts?|files?|rows?|credentials?)|"
    r"(?:[1-9]\d{2,})\s*k\s*(?:records?|users?|customers?|patients?|accounts?))\b",
    re.I,
)

SMALL_LOCAL_NOISE_RE = re.compile(
    r"\b(dental|dentist|orthodont|chiropract|plumbing|roofing|landscaping|bakery|cafe|restaurant|"
    r"pizzeria|salon|barber|florist|auto repair|body shop|tire shop|car wash|boutique|dry clean|"
    r"laundry|veterinary|vet clinic|funeral|moving company|pest control|locksmith|daycare)\b",
    re.I,
)


def classify_major_breach(victim: str, group: str, desc: str, sector: str, website: str) -> tuple:
    """Return (is_major: bool, reason: str, impact_score: float) strictly filtering for major breaches only."""
    combined = f"{victim} {sector} {desc} {website}".strip()
    if len(victim.strip()) < 3 or SMALL_LOCAL_NOISE_RE.search(combined):
        return False, "", 0.0

    group_norm = re.sub(r"[^a-z0-9]", "", (group or "").lower())
    is_major_group = any(g in group_norm for g in MAJOR_RANSOMWARE_GROUPS)
    has_gov_domain = bool(MAJOR_BREACH_DOMAIN_RE.search(website or ""))
    has_volume = bool(MASSIVE_LEAK_VOLUME_RE.search(combined))
    sector_hits = MAJOR_BREACH_SECTOR_RE.findall(combined)

    # Strongest tier: government/military/edu/bank domain OR massive data volume reported
    if has_gov_domain or has_volume:
        tag = "critical-domain" if has_gov_domain else "massive-data-volume"
        return True, tag, 560.0 + (60.0 if is_major_group else 0.0)

    # High-impact critical sector
    strong_sector_re = re.compile(
        r"\b(government|ministry|defense|defence|military|police|bank(?:ing)?|financial|fintech|insurance|"
        r"telecom|isp|carrier|airline|aviation|airport|aerospace|energy|oil|gas|power|utility|nuclear|"
        r"hospital|healthcare|pharma|university|cloud|datacenter|cybersecurity|semiconductor|automotive)\b",
        re.I,
    )
    if strong_sector_re.search(combined):
        if is_major_group or len(desc.strip()) >= 40:
            return True, "critical-sector", 510.0 + (40.0 if is_major_group else 0.0)

    # Tier-1 ransomware gang + enterprise/international/holdings indicator AND meaningful description
    if is_major_group and sector_hits and len(desc.strip()) >= 80:
        return True, "major-enterprise-leak", 480.0

    return False, "", 0.0


def fetch_major_ransomware_leaks(cutoff: datetime):
    """Fetch recent dark-web ransomware leak claims from Ransomware.live and RansomLook, keeping ONLY major breaches."""
    raw_entries = []

    # 1. Ransomware.live public JSON API
    try:
        txt = http_get("https://api.ransomware.live/recentvictims", timeout=10, accept="application/json")
        rows = json.loads(txt)
        if isinstance(rows, list):
            for r in rows[:80]:
                if not isinstance(r, dict):
                    continue
                victim = str(r.get("post_title") or r.get("victim") or "").strip()
                group = str(r.get("group_name") or r.get("group") or "").strip()
                desc = str(r.get("description") or "").strip()
                sector = str(r.get("activity") or r.get("sector") or "").strip()
                country = str(r.get("country") or "").strip()
                website = str(r.get("website") or "").strip()
                post_url = str(r.get("post_url") or "").strip()
                dt = parse_any_date(str(r.get("published") or r.get("discovered") or ""))
                raw_entries.append({
                    "victim": victim, "group": group, "desc": desc, "sector": sector,
                    "country": country, "website": website,
                    "link": post_url if post_url.startswith(("http://", "https://")) else f"https://www.ransomware.live/id/{urllib.parse.quote(victim)}",
                    "dt": dt, "feed": "Ransomware.live",
                })
    except Exception:
        pass

    # 2. RansomLook public JSON API
    try:
        txt = http_get("https://www.ransomlook.io/api/recent", timeout=10, accept="application/json")
        rows = json.loads(txt)
        if isinstance(rows, list):
            for r in rows[:60]:
                if not isinstance(r, dict):
                    continue
                victim = str(r.get("post_title") or "").strip()
                group = str(r.get("group_name") or "").strip()
                desc = str(r.get("description") or "").strip()
                website = str(r.get("website") or "").strip()
                dt = parse_any_date(str(r.get("discovered") or ""))
                raw_entries.append({
                    "victim": victim, "group": group, "desc": desc, "sector": "",
                    "country": "", "website": website,
                    "link": f"https://www.ransomlook.io/group/{urllib.parse.quote(group)}#{urllib.parse.quote(victim[:40])}",
                    "dt": dt, "feed": "RansomLook",
                })
    except Exception:
        pass

    out = []
    seen_victims = set()
    for e in raw_entries:
        victim = e["victim"]
        if not victim:
            continue
        norm_key = re.sub(r"[^a-z0-9]", "", victim.lower())[:32]
        if not norm_key or norm_key in seen_victims:
            continue
        dt = e["dt"]
        if not dt or dt < cutoff:
            continue
        is_major, reason, impact_score = classify_major_breach(
            victim, e["group"], e["desc"], e["sector"], e["website"]
        )
        if not is_major:
            continue
        seen_victims.add(norm_key)

        details = [
            f"Major Ransomware / Dark Web Data Breach Claim ({e['feed']})",
            f"Target Organization: {victim}",
            f"Threat Group: {e['group']}" if e["group"] else "",
            f"Sector: {e['sector']}" if e["sector"] else "",
            f"Country: {e['country']}" if e["country"] else "",
            f"Target Website: {e['website']}" if e["website"] else "",
            f"Classification Signal: {reason}",
            f"Claim Details: {e['desc'][:1200]}" if e["desc"] else "",
        ]
        out.append({
            "title": f"[Major Breach] {e['group'] or 'Ransomware'} claims data breach of {victim}"[:190],
            "link": e["link"],
            "description": "\n".join(x for x in details if x)[:2000],
            "pubDate": dt,
            "images": [],
            "source_id": f"darkweb:{e['feed'].lower()}",
            "score": impact_score,
        })

    out.sort(key=lambda x: (x["score"], x["pubDate"].timestamp()), reverse=True)
    return out[:5]




GOOGLE_NEWS_QUERIES = [
    ("GNews AI Experiments", '("built with AI" OR "AI simulation" OR "fluid simulation" OR "made with AI") AI when:2d', 490.0),
    ("GNews AI Models", '("open-weight" OR "new model" OR "launches") (DeepSeek OR Qwen OR Claude OR Gemini OR OpenAI OR Mistral OR Llama) when:2d', 440.0),
    ("GNews Free AI & SaaS", '("free API" OR "free credits" OR "free tier" OR "1 year free") (AI OR LLM OR developer OR SaaS) when:2d', 470.0),
    ("GNews 0day & CVE", '("CVE-2026" OR "zero-day" OR "PoC exploit" OR "prompt injection") (RCE OR vulnerability OR AI) when:2d', 460.0),
]


def fetch_google_news_query(label: str, query: str, boost: float, cutoff: datetime):
    """Fetch targeted, real-time Google News RSS results (free, zero API keys)."""
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=en-US&gl=US&ceid=US:en"
    try:
        xml_txt = http_get(url, timeout=11, accept="application/rss+xml,application/xml,text/xml")
    except Exception:
        return []

    blocks = re.findall(r"<item\b[\s\S]*?</item>", xml_txt, re.I)
    out = []
    for block in blocks[:12]:
        t_m = re.search(r"<title\b[^>]*>([\s\S]*?)</title>", block, re.I)
        raw_title = telegram_plain_text(re.sub(r"<!\[CDATA\[|\]\]>", "", t_m.group(1)) if t_m else "").replace("\n", " ").strip()
        if len(raw_title) < 16:
            continue
        # Separate trailing " - Publisher" cleanly
        publisher = ""
        if " - " in raw_title:
            parts = raw_title.rsplit(" - ", 1)
            if len(parts[0]) >= 14 and len(parts[1]) <= 45:
                raw_title, publisher = parts[0].strip(), parts[1].strip()

        l_m = re.search(r"<link\b[^>]*>([\s\S]*?)</link>", block, re.I)
        link = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", l_m.group(1)).strip()) if l_m else ""
        if not link.startswith(("http://", "https://")):
            continue

        dm = re.search(r"<pubDate\b[^>]*>([\s\S]*?)</pubDate>", block, re.I)
        dt = parse_any_date(re.sub(r"<!\[CDATA\[|\]\]>", "", dm.group(1))) if dm else None
        if not dt or dt < cutoff:
            continue

        sm = re.search(r"<description\b[^>]*>([\s\S]*?)</description>", block, re.I)
        summary = telegram_plain_text(re.sub(r"<!\[CDATA\[|\]\]>", "", sm.group(1))) if sm else raw_title
        src_note = f"{label} ({publisher})" if publisher else label

        out.append({
            "title": f"[{label}] {raw_title[:190]}",
            "link": link,
            "description": f"{summary[:1500]}\n\nSource: {src_note}",
            "pubDate": dt,
            "images": [],
            "source_id": f"gnews:{re.sub(r'[^a-z0-9]', '', (publisher or label).lower())[:24]}",
            "score": boost,
        })
        if len(out) >= 5:
            break
    return out


def _extract_single_article_trafilatura(item: dict) -> bool:
    """Use trafilatura (inspired by Thysrael/Horizon) to extract clean full article text for short web items."""
    try:
        import trafilatura
    except ImportError:
        return False

    link = str(item.get("link") or "").strip()
    if not link.startswith(("http://", "https://")):
        return False
    host = urllib.parse.urlparse(link).netloc.lower().removeprefix("www.")
    # Skip social platforms, GitHub repos (Worker reads raw README.md), and Google News opaque redirects
    skip_hosts = (
        "t.me", "telegram.me", "x.com", "twitter.com", "reddit.com",
        "github.com", "news.google.com", "youtube.com", "youtu.be",
    )
    if any(host == s or host.endswith(f".{s}") for s in skip_hosts):
        return False
    try:
        raw_html = http_get(link, timeout=8, accept="text/html,application/xhtml+xml")
        if not raw_html or len(raw_html) < 400:
            return False
        extracted = trafilatura.extract(
            raw_html,
            include_comments=False,
            include_tables=True,
            no_fallback=False,
        )
        if not extracted or len(extracted.strip()) < 260:
            return False
        clean_body = re.sub(r"\n{3,}", "\n\n", extracted.strip())[:2100]
        base_desc = str(item.get("description") or "").strip()
        item["description"] = f"{base_desc}\n\n--- Full Article (Trafilatura) ---\n{clean_body}"[:3400]
        return True
    except Exception:
        return False


def enrich_top_articles_trafilatura(items: list, max_enrich: int = 22) -> int:
    """Pre-extract full article text concurrently for top web articles with short RSS summaries."""
    try:
        import trafilatura  # noqa: F401
    except ImportError:
        print("[!] trafilatura not installed; skipping full-article pre-extraction.")
        return 0

    candidates = []
    for it in items:
        desc = str(it.get("description") or "")
        if len(desc) >= 800 or "--- Full Article (Trafilatura) ---" in desc:
            continue
        link = str(it.get("link") or "")
        host = urllib.parse.urlparse(link).netloc.lower().removeprefix("www.")
        if any(host == s or host.endswith(f".{s}") for s in ("t.me", "telegram.me", "x.com", "twitter.com", "reddit.com", "github.com", "news.google.com", "youtube.com")):
            continue
        candidates.append(it)
        if len(candidates) >= max_enrich:
            break

    if not candidates:
        return 0

    enriched = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(_extract_single_article_trafilatura, it) for it in candidates]
        for f in concurrent.futures.as_completed(futs):
            if f.result():
                enriched += 1
    return enriched


def extract_story_keys(item: dict):
    text = f"{item.get('title', '')} {item.get('description', '')[:500]}"
    cves = {c.upper() for c in re.findall(r"\bCVE-\d{4}-\d{4,7}\b", text, re.I)}
    gh_repos = {
        f"{m.group(1).lower()}/{m.group(2).removesuffix('.git').lower()}"
        for m in re.finditer(r"https?://(?:www\.)?github\.com/([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+)", f"{item.get('link', '')} {text}", re.I)
        if m.group(1).lower() not in ("topics", "trending", "search", "explore", "orgs", "users")
    }
    clean_title = re.sub(r"^\[[^\]]+\]\s*", "", item.get("title", "")).lower()
    tokens = {
        t for t in re.findall(r"[a-z][a-z0-9_.-]{2,}", clean_title)
        if t not in STOPWORDS and not t.isdigit()
    }
    return cves, gh_repos, tokens


def detect_viral_surges(items: list, now: datetime) -> int:
    """Cluster recent stories across independent sources and flag items corroborated in >= 3 sources."""
    viral_cutoff = now - timedelta(hours=VIRAL_WINDOW_HOURS)
    recent_indices = [idx for idx, it in enumerate(items) if it["pubDate"] >= viral_cutoff]
    meta = [extract_story_keys(items[idx]) for idx in recent_indices]

    cve_sources = {}
    gh_sources = {}
    for pos, idx in enumerate(recent_indices):
        src = items[idx].get("source_id", f"idx:{idx}")
        cves, gh_repos, _ = meta[pos]
        for c in cves:
            cve_sources.setdefault(c, set()).add(src)
        for r in gh_repos:
            gh_sources.setdefault(r, set()).add(src)

    viral_flagged = 0
    for pos, idx in enumerate(recent_indices):
        cves, gh_repos, tokens = meta[pos]
        matched_sources = {items[idx].get("source_id", f"idx:{idx}")}
        for c in cves:
            matched_sources |= cve_sources.get(c, set())
        for r in gh_repos:
            matched_sources |= gh_sources.get(r, set())

        if len(tokens) >= 3:
            for pos2, idx2 in enumerate(recent_indices):
                if pos == pos2:
                    continue
                src2 = items[idx2].get("source_id", f"idx:{idx2}")
                if src2 in matched_sources:
                    continue
                _, _, tokens2 = meta[pos2]
                if len(tokens2) < 3:
                    continue
                inter = len(tokens & tokens2)
                if inter >= 2:
                    union = len(tokens | tokens2)
                    if union and (inter / union) >= 0.42:
                        matched_sources.add(src2)

        count = len(matched_sources)
        if count >= 3:
            items[idx]["viral_sources"] = count
            items[idx]["score"] = float(items[idx].get("score", 0)) + 1500.0 + (count * 250.0)
            viral_flagged += 1
    return viral_flagged


def main():
    started = time.time()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=MAX_AGE_HOURS)
    collected = {}

    def _add_items(batch):
        added = 0
        for it in batch or []:
            link = it["link"]
            if link not in collected or float(it.get("score", 0)) > float(collected[link].get("score", 0)):
                collected[link] = it
                added += 1
        return added

    # 1. Parallel Telegram harvest (all 77 channels with multi-photo album support!)
    tg_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(fetch_telegram_channel, ch, cutoff) for ch in TELEGRAM_CHANNELS]
        for f in concurrent.futures.as_completed(futs):
            tg_count += _add_items(f.result())

    # 2. Parallel RSS/Atom harvest (all 61 curated feeds!)
    rss_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(fetch_rss_feed, feed, cutoff) for feed in RSS_FEEDS]
        for f in concurrent.futures.as_completed(futs):
            rss_count += _add_items(f.result())

    # 3. Parallel Reddit harvest (all 9 subreddits!)
    rd_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(fetch_reddit_subreddit, sub, cutoff) for sub in REDDIT_SUBREDDITS]
        for f in concurrent.futures.as_completed(futs):
            rd_count += _add_items(f.result())

    # 4. X (Twitter) Discovery: Cookie-based ForYou + Global Viral Search (falls back to public RSS mirrors if unset/expired)
    x_count = _add_items(fetch_x_via_cookies(cutoff))
    if x_count == 0:
        mirror = pick_working_x_mirror()
        if mirror:
            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
                futs = [pool.submit(fetch_x_account, u, mirror, cutoff) for u in X_ACCOUNTS]
                for f in concurrent.futures.as_completed(futs):
                    x_count += _add_items(f.result())

    # 5. GitHub Trending Daily
    gh_count = _add_items(fetch_github_trending(now))

    # 5b. Targeted Google News RSS Topic Radar (free, no API key)
    gnews_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(fetch_google_news_query, lbl, q, boost, cutoff) for lbl, q, boost in GOOGLE_NEWS_QUERIES]
        for f in concurrent.futures.as_completed(futs):
            gnews_count += _add_items(f.result())

    # 6. Dark-web ransomware victim leak radar intentionally disabled per user preference
    breach_count = 0

    # 6b. Strip .onion links, ransomware claims, hacker arrests/bios & boost creative AI experiments
    blocked_re = re.compile(
        r"\.onion\b|(?:vless|vmess|trojan|ssr|hysteria2|tuic)://|\b(v2rayng|v2ray config|mtproto proxy|npvtunnel|http injector|"
        r"rhysida|lockbit\d*|ransomhub|blackbasta|qilin|medusa|bianlian|dragonforce|claims data breach of|"
        r"arrest(?:ed|s)?|indict(?:ed|ment)|sentenc(?:ed|ing)|extradit(?:ed|ion)|pleads? guilty|convicted|jailed|"
        r"most wanted|interpol|europol|hacker profile|hacker bio|notorious hacker|teen hacker)\b|"
        r"فیلترشکن رایگان|کانفیگ رایگان|پروکسی رایگان|فری نت|فری‌نت|"
        r"арестован\w*|задержан\w*|приговорен\w*|биография\w*|被捕|判刑|落网|通缉|黑客档案",
        re.I,
    )
    experiment_re = re.compile(
        r"\b(simulat(?:ion|ed|ing|or)|fluid dynamics|\bcfd\b|physics engine|3d print|experiment|built with ai|made with ai|"
        r"side project|weekend project|blender|robotics?|arduino|esp32|reverse[- ]engineer|interactive demo|viral demo)\b|"
        r"模拟|仿真|流体|实验|折腾|实测|симуляц\w+|эксперимент\w*",
        re.I,
    )
    all_items = []
    blocked_count = 0
    for it in collected.values():
        probe = f"{it.get('link', '')} {it.get('title', '')} {it.get('description', '')[:400]}"
        if blocked_re.search(probe):
            blocked_count += 1
            continue
        if experiment_re.search(probe):
            it["score"] = float(it.get("score", 0)) + 600.0
        all_items.append(it)

    # 7. Viral Surge Detection across independent sources
    viral_count = detect_viral_surges(all_items, now)

    # Sort by viral surge + recency + source score
    items = sorted(
        all_items,
        key=lambda x: (
            1 if int(x.get("viral_sources", 0)) >= 3 else 0,
            (x["pubDate"].timestamp() / 1800.0) + (float(x.get("score", 0)) / 250.0),
        ),
        reverse=True,
    )[:MAX_OUTPUT_ITEMS]

    # 8. Pre-extract full clean article text for top web articles using Trafilatura (saves Cloudflare subrequests!)
    trafilatura_count = enrich_top_articles_trafilatura(items, max_enrich=22)

    now_rfc = format_datetime(now)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">',
        "  <channel>",
        "    <title>Unified AI &amp; Security Radar Harvester v2.6</title>",
        "    <link>https://github.com/nizila/ai-radar-harvester</link>",
        "    <description>Concurrent 30-minute harvest of 77 Telegram channels, 82 RSS/PoC/Nuclei feeds, 9 Reddit communities, 16 X accounts, GitHub Trending, and Major Dark Web Breaches</description>",
        f"    <lastBuildDate>{escape(now_rfc)}</lastBuildDate>",
    ]
    for it in items:
        v_cnt = int(it.get("viral_sources", 0))
        title_out = f"[VIRAL x{v_cnt}] {it['title']}" if v_cnt >= 3 else it["title"]
        lines.append("    <item>")
        lines.append(f"      <title>{escape(title_out)}</title>")
        lines.append(f"      <link>{escape(it['link'])}</link>")
        lines.append(f'      <guid isPermaLink="true">{escape(it["link"])}</guid>')
        lines.append(f"      <pubDate>{escape(format_datetime(it['pubDate']))}</pubDate>")
        if v_cnt >= 3:
            lines.append(f"      <category>VIRAL:{v_cnt}</category>")
        lines.append(f"      <description>{escape(it['description'])}</description>")
        for vid_url in (it.get("videos") or [])[:4]:
            lines.append(f'      <media:content url="{escape(vid_url)}" medium="video" />')
        if it.get("poster"):
            lines.append(f'      <media:thumbnail url="{escape(it["poster"])}" />')
        for img_url in (it.get("images") or [])[:8]:
            lines.append(f'      <media:content url="{escape(img_url)}" medium="image" />')
        lines.append("    </item>")
    lines.append("  </channel>")
    lines.append("</rss>")

    with open("radar-harvest.xml", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    elapsed = time.time() - started
    print(
        f"Harvest v2.6 complete in {elapsed:.1f}s -> TG={tg_count}, RSS={rss_count}, GNews={gnews_count}, Trafilatura={trafilatura_count}, Blocked={blocked_count}, "
        f"Reddit={rd_count}, X={x_count}, GH_Trending={gh_count}, MajorBreaches={breach_count}, "
        f"ViralSurges={viral_count}, saved {len(items)} items to radar-harvest.xml"
    )


if __name__ == "__main__":
    main()
