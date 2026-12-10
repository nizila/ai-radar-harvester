import concurrent.futures
import html
import json
import os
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
    "YuKongA13579", "lsposed", "linux_do_channel",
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

MAX_AGE_HOURS = 36
MAX_OUTPUT_ITEMS = 110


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
        raw = resp.read(1_500_000)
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
        if not t_m:
            continue
        try:
            dt = datetime.fromisoformat(t_m.group(1).replace("Z", "+00:00")).astimezone(timezone.utc)
        except Exception:
            continue
        if dt < cutoff:
            continue

        v_m = re.search(
            r'<(?:span|div)\b[^>]*class=["\'][^"\']*\btgme_widget_message_views\b[^"\']*["\'][^>]*>([\s\S]*?)</(?:span|div)>',
            block,
            re.I,
        )
        views = parse_compact_count(re.sub(r"<[^>]+>", "", v_m.group(1)) if v_m else "")
        if views < min_views:
            continue

        photo_block = re.sub(r"<(?:a|i)\b[^>]*tgme_widget_message_user_photo[\s\S]*?</(?:a|i)>", "", block, flags=re.I)
        img_m = (
            re.search(r'tgme_widget_message_(?:photo_wrap|video_thumb|grouped_wrap)[^>]*style=["\'][^"\']*background-image\s*:\s*url\([\'"]?(https?://[^\'"\)\s]+)[\'"]?\)', photo_block, re.I)
            or re.search(r'<video\b[^>]*poster=["\'](https?://[^"\']+)["\']', photo_block, re.I)
            or re.search(r'background-image\s*:\s*url\([\'"]?(https?://cdn\d*\.telesco\.pe/[^\'"\)\s]+)[\'"]?\)', photo_block, re.I)
        )
        image_url = html.unescape(img_m.group(1)) if img_m else ""

        first_line = next((ln.strip() for ln in body.splitlines() if len(ln.strip()) >= 12), body[:140])
        out.append({
            "title": f"[@{handle}] {first_line[:180]}",
            "link": f"https://t.me/{post_id}",
            "description": f"{body[:2200]}\n\nSource: Telegram @{handle} · {views:,} views",
            "pubDate": dt,
            "image": image_url,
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

        image_url = ""
        preview_imgs = ((p.get("preview") or {}).get("images") or [])
        if preview_imgs and isinstance(preview_imgs[0], dict):
            image_url = ((preview_imgs[0].get("source") or {}).get("url") or "").strip()
        elif re.search(r"\.(?:jpe?g|png|webp)(?:\?|$)", ext_url, re.I):
            image_url = ext_url

        desc_parts = [selftext] if selftext else []
        if ext_url and ext_url != permalink:
            desc_parts.append(f"External Link: {ext_url}")
        desc_parts.append(f"Reddit r/{sub} · {ups} upvotes · {int(p.get('num_comments') or 0)} comments")

        out.append({
            "title": f"[r/{sub}] {title[:190]}",
            "link": ext_url if (ext_url.startswith("http") and "reddit.com" not in ext_url and "redd.it" not in ext_url) else permalink,
            "description": "\n\n".join(desc_parts)[:2200],
            "pubDate": dt,
            "image": image_url,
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
        # Normalize mirror link back to official x.com URL
        m_status = re.search(r"/([a-zA-Z0-9_]+)/status/(\d+)", link)
        canonical_x = f"https://x.com/{m_status.group(1)}/status/{m_status.group(2)}" if m_status else link
        pub_raw = (item.findtext("pubDate") or "").strip()
        try:
            dt = parsedate_to_datetime(pub_raw).astimezone(timezone.utc)
        except Exception:
            continue
        if dt < cutoff:
            continue

        desc_html = item.findtext("description") or ""
        img_m = re.search(r'<img\b[^>]*src=["\'](https?://[^"\']+)["\']', desc_html, re.I)
        image_url = html.unescape(img_m.group(1)) if img_m else ""
        clean_desc = telegram_plain_text(desc_html)
        if len(clean_desc) < 35:
            continue

        out.append({
            "title": f"[X @{user}] {title[:180]}",
            "link": canonical_x,
            "description": f"{clean_desc[:2000]}\n\nSource: X @{user}",
            "pubDate": dt,
            "image": image_url,
            "score": 400.0,
        })
    return out[:4]


def main():
    started = time.time()
    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_HOURS)
    collected = {}

    # 1. Parallel Telegram harvest (all 77 channels!)
    tg_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(fetch_telegram_channel, ch, cutoff) for ch in TELEGRAM_CHANNELS]
        for f in concurrent.futures.as_completed(futs):
            for it in f.result() or []:
                collected[it["link"]] = it
                tg_count += 1

    # 2. Parallel Reddit harvest (all 9 subreddits!)
    rd_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(fetch_reddit_subreddit, sub, cutoff) for sub in REDDIT_SUBREDDITS]
        for f in concurrent.futures.as_completed(futs):
            for it in f.result() or []:
                collected[it["link"]] = it
                rd_count += 1

    # 3. Free X (Twitter) harvest via active public RSS mirror
    x_count = 0
    mirror = pick_working_x_mirror()
    if mirror:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(fetch_x_account, u, mirror, cutoff) for u in X_ACCOUNTS]
            for f in concurrent.futures.as_completed(futs):
                for it in f.result() or []:
                    collected[it["link"]] = it
                    x_count += 1

    # Sort by recency + priority score and write unified RSS 2.0 XML
    now = datetime.now(timezone.utc)
    items = sorted(
        collected.values(),
        key=lambda x: (x["pubDate"].timestamp() / 1800.0) + (x.get("score", 0) / 250.0),
        reverse=True,
    )[:MAX_OUTPUT_ITEMS]

    now_rfc = format_datetime(now)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">',
        "  <channel>",
        "    <title>Unified AI &amp; Security Radar Harvester</title>",
        "    <link>https://github.com/nizila/ai-radar-harvester</link>",
        "    <description>Concurrent 30-minute harvest of 77 Telegram channels, 9 Reddit communities, and top X AI/Security accounts</description>",
        f"    <lastBuildDate>{escape(now_rfc)}</lastBuildDate>",
    ]
    for it in items:
        lines.append("    <item>")
        lines.append(f"      <title>{escape(it['title'])}</title>")
        lines.append(f"      <link>{escape(it['link'])}</link>")
        lines.append(f'      <guid isPermaLink="true">{escape(it["link"])}</guid>')
        lines.append(f"      <pubDate>{escape(format_datetime(it['pubDate']))}</pubDate>")
        lines.append(f"      <description>{escape(it['description'])}</description>")
        if it.get("image"):
            lines.append(f'      <media:content url="{escape(it["image"])}" medium="image" />')
        lines.append("    </item>")
    lines.append("  </channel>")
    lines.append("</rss>")

    with open("radar-harvest.xml", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    elapsed = time.time() - started
    print(
        f"Harvest complete in {elapsed:.1f}s -> TG={tg_count}, Reddit={rd_count}, X={x_count}, "
        f"saved {len(items)} items to radar-harvest.xml"
    )


if __name__ == "__main__":
    main()
