"""Build the UI/UX Pro Max visual reference handbook with:
- Live mini-UI color/style demos
- Chinese/English toggle
- One-click copy (AI prompt, CSS tokens, hex values)
"""
import csv, json, os, re

SKILL_DIR = os.path.join(os.path.dirname(__file__), "..", ".claude", "skills", "ui-ux-pro-max", "data")
OUTPUT = os.path.join(os.path.dirname(__file__), "handbook.html")

def read_csv(name):
    path = os.path.join(SKILL_DIR, name)
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

styles = read_csv("styles.csv")
colors = read_csv("colors.csv")
typography = read_csv("typography.csv")
charts = read_csv("charts.csv")
landing = read_csv("landing.csv")
products = read_csv("products.csv")
ux = read_csv("ux-guidelines.csv")
ui_reasoning = read_csv("ui-reasoning.csv")
react_perf = read_csv("react-performance.csv")

def j(data):
    return json.dumps(data, ensure_ascii=False)

# ── Translation map (term → Chinese) ──
TRANS_MAP = {
    "Minimalism & Swiss Style":"极简·瑞士风格","Neumorphism":"新拟态","Glassmorphism":"玻璃拟态",
    "Brutalism":"野兽主义","Bento Box Grid":"便当盒网格","Bento Grids":"便当盒布局",
    "Claymorphism":"粘土拟态","Dark Mode":"暗黑模式","Flat Design":"扁平设计",
    "Skeuomorphism":"拟物化","Retro Futurism":"复古未来主义","Cyberpunk":"赛博朋克",
    "Neo Brutalism":"新野兽主义","Soft UI Evolution":"软UI进化","Luxury Dark":"奢华暗色",
    "Minimalism":"极简主义","General":"通用","Dashboard":"仪表盘","Landing Page":"落地页",
    "Typography":"字体排版","Icon":"图标","Color Palette":"配色方案",
    "SaaS (General)":"SaaS（通用）","Micro SaaS":"微SaaS","E-commerce":"电商",
    "E-commerce Luxury":"奢华电商","FinTech / Banking":"金融科技/银行",
    "Healthcare":"医疗健康","Education / EdTech":"教育科技","Gaming":"游戏",
    "Social Media":"社交媒体","Productivity":"生产力工具","AI / ML Platform":"AI/ML平台",
    "Developer Tools":"开发者工具","Blockchain / Web3":"区块链/Web3",
    "Portfolio":"作品集","Blog / Content":"博客/内容","Enterprise":"企业级",
    "Real Estate":"房地产","Travel / Tourism":"旅游","Food & Restaurant":"餐饮",
    "Fashion & Beauty":"时尚美妆","Music & Audio":"音乐音频","Video Streaming":"视频流媒体",
    "CRM System":"CRM系统","Analytics Dashboard":"分析仪表盘",
    "Admin Panel":"管理后台","Project Management":"项目管理",
    "Excellent":"极佳","Good":"良好","Medium":"中等","Low":"低","Critical":"严重","High":"高",
    "Light Mode ✓":"浅色 ✓","Dark Mode ✓":"深色 ✓",
    "Mobile-Friendly":"移动友好","Conversion-Focused":"转化优化",
    "Best For":"最适合","Do Not Use For":"不适合","Primary Colors":"主色",
    "Secondary Colors":"辅色","Effects & Animation":"动效","Framework Compatibility":"框架兼容",
    "Performance":"性能","Accessibility":"无障碍","Complexity":"复杂度",
    "AI Prompt Keywords":"AI提示词","CSS/Technical Keywords":"CSS技术关键词",
    "Design System Variables":"设计系统变量","Implementation Checklist":"实现清单",
    "Serif + Sans":"衬线+无衬线","Sans + Sans":"无衬线+无衬线",
    "Sans + Serif":"无衬线+衬线","Display + Sans":"展示+无衬线",
    "elegant":"优雅","luxury":"奢华","modern":"现代","clean":"干净","playful":"活泼",
    "professional":"专业","warm":"温暖","bold":"大胆","minimal":"极简","technical":"技术",
    "Trust blue + accent contrast":"信赖蓝+强调对比",
    "Success green + urgency orange":"成功绿+紧迫橙",
    "Indigo primary + emerald CTA":"靛蓝主色+翡翠绿CTA",
    "Premium dark + gold accent":"高级暗色+金色点缀",
    "Hero + Features + CTA":"主视觉+特性+CTA",
}

def tr(text):
    """Translate a string using the mapping, falling back to original."""
    if not text: return text
    # Exact match
    if text in TRANS_MAP:
        return TRANS_MAP[text]
    # Try word-by-word
    result = text
    for en, zh in sorted(TRANS_MAP.items(), key=lambda x: -len(x[0])):
        if en in result:
            result = result.replace(en, zh)
    return result

# ── Style Demo CSS Parser ──
def _hexes(text):
    """Extract all 6-digit hex colors from a string."""
    if not text: return []
    return re.findall(r'#[0-9A-Fa-f]{6}', text)

def _is_dark_hex(h):
    """Check if a hex color is dark (luminance < 0.5)."""
    h = h.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255 < 0.5

def _relative_luminance(h: str) -> float:
    """WCAG relative luminance for a hex color."""
    h = h.lstrip('#')
    r, g, b = int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255
    def _linear(c): return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b)

def _contrast_ratio(h1: str, h2: str) -> float:
    """WCAG contrast ratio between two hex colors."""
    l1, l2 = _relative_luminance(h1), _relative_luminance(h2)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)

def _extract_prop(text, prop):
    """Extract a CSS property value from text (e.g. 'border-radius: 14px'). Handles both semicolon and comma-separated property lists."""
    if not text: return None
    m = re.search(rf'{re.escape(prop)}\s*:\s*([^;]+)', text, re.IGNORECASE)
    if not m: return None
    val = m.group(1).strip()
    # Truncate at ", --" or ", prop:" patterns (comma-separated CSS declarations)
    cut = re.search(r',\s*(?:--|[a-z-]+:)', val)
    if cut:
        val = val[:cut.start()].strip()
    return val

NEUTRAL_HEX = {'#000000','#ffffff','#fafafa','#f5f5f5','#f0f0f0','#e0e0e0','#1a1a2e','#121212','#0d0d0d','#f5f1e8','#fdfbf7','#e8e8e8','#f5f5dc','#f5f5f7','#808080','#c0c0c0','#333333','#4a4a4a'}

def parse_style_demo(s):
    """Generate visual demo CSS properties from a style row."""
    primary = s.get('Primary Colors', '')
    secondary = s.get('Secondary Colors', '')
    css = s.get('CSS/Technical Keywords', '')
    dv = s.get('Design System Variables', '')
    effects = s.get('Effects & Animation', '')
    name = s.get('Style Category', '')
    all_text = f"{primary} {secondary} {css} {dv}"

    hexes = _hexes(all_text)

    # Determine dark mode: only by style name or explicit dark mode field
    is_dark = any(kw in name.lower() for kw in ['dark','cyberpunk','oled','hud','sci-fi','night','vaporwave','synthwave'])
    # Explicit dark-only styles
    if s.get('Dark Mode ✓','') == '✗ No':
        is_dark = False
    if s.get('Dark Mode ✓','') == '✓ Only':
        is_dark = True
    # If background hex is explicitly given and is light (e.g. #FFFFFF), override
    light_bg_hints = ['white background','light background','off-white','paper white','cream']
    if any(kw in f"{primary} {secondary}".lower() for kw in light_bg_hints):
        is_dark = False

    # Background
    dark_candidates = ['#000000','#0d0d0d','#121212','#1a1a2e','#0a0e27','#0c0c1a','#1a1a1a']
    light_candidates = ['#ffffff','#fafafa','#f5f5f5','#f8f9fc','#f5f1e8','#fdfbf7','#f5f0e1','#f5f5dc']
    bg = '#fafafa'
    if is_dark:
        for c in dark_candidates:
            if c.lower() in [h.lower() for h in hexes]:
                bg = c; break
        else: bg = '#121212' if hexes else '#1a1a2e'
    else:
        for c in light_candidates:
            if c.lower() in [h.lower() for h in hexes]:
                bg = c; break
        else:
            if hexes:
                bg = next((h for h in hexes if not _is_dark_hex(h)), hexes[0])

    # Text color — pick a candidate then verify contrast against solid backgrounds
    if is_dark or _is_dark_hex(bg):
        text = '#f0f0f0' if not hexes else next((h for h in hexes if h.lower() in ['#ffffff','#f0f0f0','#f5f5f5','#fafafa']), '#f0f0f0')
    else:
        text = '#1a1a2e' if not hexes else next((h for h in hexes if h.lower() in ['#000000','#1a1a2e','#1a1a1a','#0d0d0d']), '#1a1a2e')

    # Enforce WCAG AA contrast (≥4.5:1) when background is a solid hex color
    if re.match(r'^#[0-9A-Fa-f]{6}$', bg):
        if _contrast_ratio(bg, text) < 4.5:
            text = '#ffffff' if _is_dark_hex(bg) else '#0d0d0d'

    # Accent color (most vibrant non-neutral)
    vibrant = [h for h in hexes if h.lower() not in NEUTRAL_HEX]
    accent = vibrant[0] if vibrant else ('#6366f1' if not is_dark else '#818cf8')
    # Badge text color: contrast against accent background
    badge_text = '#ffffff' if _is_dark_hex(accent) else '#0d0d0d'

    # Border-radius
    radius = _extract_prop(f"{dv}; {css}", 'border-radius') or _extract_prop(dv, '--border-radius')
    if not radius:
        if any(kw in name.lower() for kw in ['brutalism','neubrutalism']): radius = '0px'
        elif 'sharp corners' in css.lower(): radius = '0px'
        elif any(kw in (css + effects).lower() for kw in ['16-24px','rounded','20px','24px']): radius = '16px'
        else: radius = '8px'

    # Box-shadow
    shadow = _extract_prop(css, 'box-shadow')
    if shadow:
        # Validate: must contain numeric px/em/rem values, not just descriptive words
        has_numbers = re.search(r'\d+px|\d+em|\d+rem', shadow)
        if not has_numbers:
            shadow = 'none'
    if not shadow or shadow == 'none':
        if 'no shadow' in css.lower() or 'shadow: none' in dv.lower(): shadow = 'none'
        elif 'hard shadow' in effects.lower() or 'offset 4px' in dv.lower(): shadow = '4px 4px 0 #000'
        elif 'soft' in effects.lower(): shadow = '0 4px 12px rgba(0,0,0,0.08)'
        else: shadow = 'none'

    # Border
    border = _extract_prop(css, 'border')
    if not border:
        if 'visible border' in css.lower(): border = f'2px solid {accent}'
        elif any(kw in name.lower() for kw in ['neubrutalism']): border = '3px solid #000000'
        elif any(kw in name.lower() for kw in ['brutalism']): border = '2px solid #000000'
        else: border = 'none'
    # Clean up non-CSS border descriptions (e.g. "visible 2-4px", "3-4px solid")
    if border:
        if 'visible' in border.lower() or re.search(r'\d+-\d+px', border):
            widths = re.findall(r'(\d+)px', border)
            if widths:
                color_match = re.search(r'(solid|dashed|dotted)\s*(#[0-9A-Fa-f]{3,6}|rgba?\([^)]+\))?', border)
                style = color_match.group(1) if color_match else 'solid'
                clr = color_match.group(2) if color_match and color_match.group(2) else '#000000'
                border = f'{max(int(w) for w in widths)}px {style} {clr}'

    # Font weight (may be a range like "400-700")
    weight_raw = _extract_prop(css, 'font-weight') or _extract_prop(dv, 'font-weight') or ''
    if weight_raw:
        # Take the higher number from a range (e.g. "400-700" → "700")
        nums = re.findall(r'\d+', weight_raw)
        weight = max(nums, key=int) if nums else '400'
    else:
        if any(kw in (css + effects).lower() for kw in ['bold typography','bold','700']): weight = '700'
        else: weight = '400'

    # Transition
    transition = 'all 0.2s ease'
    if 'no smooth transition' in effects.lower() or 'instant' in effects.lower(): transition = 'none'
    elif _extract_prop(css, 'transition'):
        t = _extract_prop(css, 'transition')
        if 'none' in (t or ''): transition = 'none'
        else: transition = t

    # Gradient / special background (skip placeholders and descriptions)
    def _valid_gradient(val):
        """Check if a gradient/background value is real CSS, not a description."""
        if not val: return ''
        val = re.sub(r'\s*\([^)]*\b(?:wood|leather|metal|paper|noise|grain|texture|white|cream)\b[^)]*\)', '', val).strip()
        gl = val.lower().strip()
        is_css = gl.startswith('#') or gl.startswith('rgb') or gl.startswith('hsl') \
              or gl.startswith('linear-gradient(') or gl.startswith('radial-gradient(') \
              or gl.startswith('conic-gradient(') or gl.startswith('url(') \
              or gl in ('none','transparent','inherit')
        if not is_css: return ''
        is_desc = re.search(r'\bcolor\d\b|\bor\s|\bfor\s+(?:legend|readability|depth)', val)
        if is_desc: return ''
        # For gradient functions, verify color stops are real
        if gl.startswith('linear-gradient(') or gl.startswith('radial-gradient(') or gl.startswith('conic-gradient('):
            inner = re.sub(r'^(?:linear|radial|conic)-gradient\(', '', val).rstrip(')')
            for cp in inner.split(',')[1:] if ',' in inner and '(' not in inner.split(',')[0] else inner.split(','):
                cp = cp.strip()
                if cp and not re.match(r'^(#|rgb|rgba|hsl|hsla|transparent|[a-z]+$)', cp):
                    return ''
        return val

    gradient = _valid_gradient(_extract_prop(css, 'background'))
    if not gradient:
        grad2 = _extract_prop(dv, '--gradient-colors')
        if grad2 and not re.search(r'\bcolor\d\b', grad2):
            gradient = _valid_gradient(f'linear-gradient(135deg, {grad2})')

    # Backdrop filter (glass effects)
    backdrop = _extract_prop(css, 'backdrop-filter')
    if not backdrop and any(kw in name.lower() for kw in ['glass','glassmorphism','spatial']):
        backdrop = 'blur(15px)'

    return {
        'bg': bg, 'text': text, 'accent': accent,
        'radius': radius, 'shadow': shadow, 'border': border,
        'weight': weight, 'transition': transition,
        'gradient': gradient or '', 'backdrop': backdrop or '',
        'dark': is_dark,
        'badge_text': badge_text,
    }

# Apply demo CSS to all styles
for _s in styles:
    _s['_demo'] = parse_style_demo(_s)

# ── HTML template ──
html = f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>UI/UX Pro Max — 设计参考手册 v2.5.0</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=Work+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
:root {{
  --font-heading: 'Outfit', sans-serif;
  --font-body: 'Work Sans', sans-serif;
  --bg: #f8f9fc; --surface: #fff; --text: #1a1a2e;
  --text2: #6b7280; --border: #e5e7eb; --accent: #6366f1; --radius: 12px;
}}
[data-theme="dark"] {{
  --bg: #0c0c1a; --surface: #16163a; --text: #e8e6f5;
  --text2: #9b97c0; --border: #2a2660;
}}

* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: var(--font-body); background: var(--bg); color: var(--text); line-height: 1.5; transition: background .3s, color .3s; }}

/* ── Topbar ── */
.topbar {{
  position: sticky; top: 0; z-index: 200; background: var(--bg);
  border-bottom: 1px solid var(--border); padding: 10px 20px;
  display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
}}
.topbar h1 {{ font-family: var(--font-heading); font-size: 1.1rem; font-weight: 700; white-space: nowrap; }}
.topbar h1 span {{ color: var(--accent); }}
.topbar input {{
  flex: 1; min-width: 180px; max-width: 400px; padding: 8px 16px;
  border-radius: 50px; border: 1px solid var(--border);
  background: var(--surface); color: var(--text); font-size: .88rem;
  font-family: var(--font-body); transition: border-color .2s;
}}
.topbar input:focus {{ outline: none; border-color: var(--accent); }}
.topbar .count {{ font-size: .78rem; color: var(--text2); white-space: nowrap; }}

.topbar button {{
  padding: 7px 16px; border-radius: 50px; border: 1px solid var(--border);
  background: var(--surface); color: var(--text); cursor: pointer;
  font-family: var(--font-heading); font-size: .82rem; font-weight: 500;
  transition: all .2s; white-space: nowrap;
}}
.topbar button:hover {{ border-color: var(--accent); color: var(--accent); }}
.topbar button.active {{ background: var(--accent); color: #fff; border-color: var(--accent); }}

/* ── Tabs ── */
.tabs {{
  display: flex; gap: 2px; padding: 10px 20px 0; overflow-x: auto;
  border-bottom: 1px solid var(--border); background: var(--bg);
  position: sticky; top: 52px; z-index: 199;
}}
.tab {{
  padding: 8px 14px; border: none; background: none;
  font-family: var(--font-heading); font-size: .82rem; font-weight: 500;
  color: var(--text2); cursor: pointer; white-space: nowrap;
  border-bottom: 2px solid transparent; transition: color .2s, border-color .2s;
}}
.tab:hover, .tab.active {{ color: var(--accent); }}
.tab.active {{ border-bottom-color: var(--accent); }}

/* ── Content ── */
.panels {{ padding: 20px; }}
.panel {{ display: none; }}
.panel.active {{ display: block; }}
.panel-header {{ margin-bottom: 20px; }}
.panel-header h2 {{ font-family: var(--font-heading); font-size: 1.5rem; font-weight: 700; }}
.panel-header p {{ color: var(--text2); font-size: .9rem; margin-top: 2px; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 16px; }}

/* ── Color Card (Live Mini UI Demo) ── */
.color-card {{
  border-radius: 14px; overflow: hidden;
  transition: transform .2s, box-shadow .2s;
  border: 1px solid rgba(0,0,0,.08);
  position: relative;
}}
.color-card:hover {{ transform: translateY(-3px); box-shadow: 0 12px 40px rgba(0,0,0,.12); }}
.color-demo {{
  padding: 28px 24px 20px;
  position: relative;
}}
.color-demo .chip {{
  display: inline-block; font-size: .68rem; padding: 4px 12px; border-radius: 50px;
  font-weight: 600; text-transform: uppercase; letter-spacing: .04em;
  margin-bottom: 14px;
}}
.color-demo .demo-h {{
  font-size: 1.2rem; font-weight: 700; margin-bottom: 6px; line-height: 1.2;
}}
.color-demo .demo-p {{
  font-size: .83rem; line-height: 1.55; margin-bottom: 16px; max-width: 90%;
}}
.color-demo .demo-btn {{
  display: inline-block; padding: 9px 22px; border-radius: 50px;
  font-size: .82rem; font-weight: 600; cursor: default; margin-bottom: 18px;
}}
.color-demo .demo-dots {{
  display: flex; gap: 10px; padding-top: 14px;
  border-top: 1px solid;
}}
.color-demo .dot {{
  width: 24px; height: 24px; border-radius: 50%;
  box-shadow: 0 1px 4px rgba(0,0,0,.12); position: relative;
}}
.color-demo .dot span {{
  position: absolute; bottom: -16px; left: 50%; transform: translateX(-50%);
  font-size: .58rem; white-space: nowrap; opacity: .5;
}}
.color-card .copy-bar {{
  display: flex; gap: 6px; padding: 10px 16px;
  border-top: 1px solid rgba(0,0,0,.06);
  background: rgba(0,0,0,.01);
}}
.copy-btn {{
  font-size: .7rem; padding: 5px 12px; border-radius: 6px; border: 1px solid rgba(0,0,0,.1);
  background: rgba(255,255,255,.5); cursor: pointer;
  font-family: var(--font-body); transition: all .15s;
  display: flex; align-items: center; gap: 4px;
}}
.copy-btn:hover {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
.copy-btn.copied {{ background: #10b981; color: #fff; border-color: #10b981; }}

/* ── Style Card (Live Mini Demo) ── */
.style-card {{
  border-radius: 14px; overflow: hidden;
  transition: transform .2s, box-shadow .2s;
  border: 1px solid rgba(0,0,0,.08);
}}
.style-card:hover {{ transform: translateY(-3px); box-shadow: 0 12px 40px rgba(0,0,0,.12); }}
.style-demo {{
  padding: 28px 24px 18px;
  min-height: 180px;
  position: relative;
}}
.style-demo .style-badge {{
  display: inline-block; font-size: .68rem; padding: 4px 12px; border-radius: 50px;
  font-weight: 600; margin-bottom: 12px;
}}
.style-demo .style-h {{ font-size: 1.15rem; font-weight: 700; margin-bottom: 4px; }}
.style-demo .style-p {{ font-size: .8rem; margin-bottom: 12px; max-width: 85%; }}
.style-demo .style-tags {{ display: flex; gap: 6px; flex-wrap: wrap; }}
.style-demo .style-tag {{
  padding: 4px 10px; border-radius: 50px; font-size: .7rem; font-weight: 500;
}}
.style-card .copy-bar {{
  display: flex; gap: 6px; padding: 10px 16px;
  border-top: 1px solid rgba(0,0,0,.06);
  background: rgba(0,0,0,.01);
}}

/* ── Font Card ── */
.font-card {{
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 14px; padding: 22px;
  transition: transform .2s, box-shadow .2s;
}}
.font-card:hover {{ transform: translateY(-3px); box-shadow: 0 12px 40px rgba(0,0,0,.08); }}
.font-card h3 {{ font-family: var(--font-heading); font-size: .95rem; font-weight: 600; }}
.font-card .meta {{ font-size: .78rem; color: var(--text2); margin: 2px 0 8px; }}
.font-preview-heading {{ font-size: 1.5rem; font-weight: 700; margin: 10px 0 4px; line-height: 1.2; }}
.font-preview-body {{ font-size: .88rem; color: var(--text2); margin-bottom: 10px; line-height: 1.5; }}
.font-card .css-import {{
  font-size: .68rem; font-family: 'SF Mono', monospace; background: var(--bg);
  padding: 6px 10px; border-radius: 6px; overflow-x: auto; white-space: nowrap;
  color: var(--text2); margin-top: 8px;
}}
.font-card .copy-bar {{ display: flex; gap: 6px; margin-top: 10px; }}

/* ── Generic cards ── */
.chart-card, .landing-card, .product-card {{
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 14px; padding: 18px;
  transition: transform .2s, box-shadow .2s;
}}
.chart-card:hover, .landing-card:hover, .product-card:hover {{
  transform: translateY(-3px); box-shadow: 0 12px 40px rgba(0,0,0,.08);
}}
.chart-card h3, .landing-card h3, .product-card h3 {{
  font-family: var(--font-heading); font-size: .9rem; font-weight: 600;
}}
.meta {{ font-size: .78rem; color: var(--text2); margin: 2px 0 6px; }}
.tag {{
  display: inline-block; padding: 2px 10px; border-radius: 50px;
  font-size: .7rem; font-weight: 500; margin: 2px 4px 2px 0;
  background: rgba(99,102,241,0.08); color: var(--accent);
}}
.tag.green {{ background: rgba(16,185,129,0.08); color: #10b981; }}
.tag.red {{ background: rgba(239,68,68,0.08); color: #ef4444; }}
.tag.amber {{ background: rgba(245,158,11,0.08); color: #d97706; }}

.landing-card .flow {{
  display: flex; align-items: center; gap: 4px; flex-wrap: wrap;
  margin: 8px 0; font-size: .75rem;
}}
.flow-step {{ padding: 3px 8px; border-radius: 6px; background: rgba(99,102,241,0.05); font-weight: 500; white-space: nowrap; }}
.flow-arrow {{ color: var(--accent); font-weight: 700; font-size: .8rem; }}

/* ── UX / Perf cards ── */
.ux-card {{
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; padding: 16px; margin-bottom: 10px;
  border-left: 3px solid var(--accent);
  transition: transform .2s, box-shadow .2s;
}}
.ux-card:hover {{ transform: translateY(-2px); box-shadow: 0 8px 24px rgba(0,0,0,.06); }}
.ux-card.critical {{ border-left-color: #ef4444; }}
.ux-card.high {{ border-left-color: #f59e0b; }}
.ux-card.medium {{ border-left-color: #3b82f6; }}
.ux-card.low-medium {{ border-left-color: #8b5cf6; }}
.ux-card h3 {{ font-family: var(--font-heading); font-size: .88rem; font-weight: 600; }}
.do-dont {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 8px; font-size: .78rem; }}
.do {{ color: #10b981; }}
.dont {{ color: #ef4444; }}

/* ── Copy toast ── */
.toast {{
  position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%);
  background: #1a1a2e; color: #fff; padding: 10px 24px; border-radius: 50px;
  font-size: .85rem; font-weight: 500; z-index: 999;
  animation: toastIn .3s cubic-bezier(.16,1,.3,1);
  pointer-events: none;
}}
@keyframes toastIn {{ from {{ opacity:0; transform:translateX(-50%) translateY(12px); }} to {{ opacity:1; transform:translateX(-50%) translateY(0); }} }}

.hidden {{ display: none !important; }}

@media (max-width: 640px) {{
  .topbar {{ padding: 8px 12px; gap: 8px; }}
  .topbar h1 {{ font-size: .95rem; }}
  .grid {{ grid-template-columns: 1fr; }}
  .do-dont {{ grid-template-columns: 1fr; }}
}}
</style>
</head>
<body>

<div class="topbar">
  <h1>UI/UX <span>Pro Max</span></h1>
  <input type="text" id="search" placeholder="搜索...">
  <span class="count" id="resultCount"></span>
  <button id="langToggle" class="active">中</button>
  <button id="themeBtn">🌓</button>
</div>

<div class="tabs" id="tabs">
  <button class="tab active" data-panel="styles">67 风格</button>
  <button class="tab" data-panel="colors">96 配色</button>
  <button class="tab" data-panel="typography">57 字体</button>
  <button class="tab" data-panel="products">95 产品</button>
  <button class="tab" data-panel="landing">30 落地页</button>
  <button class="tab" data-panel="charts">25 图表</button>
  <button class="tab" data-panel="ux">98 UX规范</button>
  <button class="tab" data-panel="ui-reasoning">AI推理</button>
  <button class="tab" data-panel="react-perf">React性能</button>
</div>

<div class="panels">
<div class="panel active" id="panel-styles"><div class="panel-header"><h2>67 种 UI 风格</h2><p>点击复制按钮获取 AI prompt 和 CSS token</p></div><div class="grid" id="grid-styles"></div></div>
<div class="panel" id="panel-colors"><div class="panel-header"><h2>96 套配色方案</h2><p>每张卡片用真实配色渲染，一键复制 hex 值</p></div><div class="grid" id="grid-colors"></div></div>
<div class="panel" id="panel-typography"><div class="panel-header"><h2>57 种字体搭配</h2><p>实时字体预览 + 一键复制 CSS import</p></div><div class="grid" id="grid-typography"></div></div>
<div class="panel" id="panel-products"><div class="panel-header"><h2>95 种产品 → 风格推荐</h2><p>按产品类型快速匹配设计风格</p></div><div class="grid" id="grid-products"></div></div>
<div class="panel" id="panel-landing"><div class="panel-header"><h2>30 种落地页模式</h2><p>区块顺序 + CTA策略 + 转化优化</p></div><div class="grid" id="grid-landing"></div></div>
<div class="panel" id="panel-charts"><div class="panel-header"><h2>25 种图表类型</h2><p>按数据特征匹配最佳图表</p></div><div class="grid" id="grid-charts"></div></div>
<div class="panel" id="panel-ux"><div class="panel-header"><h2>98 条 UX 规范</h2><p>Do / Don't 对比，按严重程度排序</p></div><div id="grid-ux"></div></div>
<div class="panel" id="panel-ui-reasoning"><div class="panel-header"><h2>AI 设计推理规则</h2><p>产品类型 → 风格 / 配色 / 字体决策表</p></div><div class="grid" id="grid-ui-reasoning"></div></div>
<div class="panel" id="panel-react-perf"><div class="panel-header"><h2>React 性能优化</h2><p>常见性能陷阱及修复方案</p></div><div id="grid-react-perf"></div></div>
</div>

<script>
const TRANS = {j(TRANS_MAP)};
let lang = 'zh';

function t(text) {{
  if (!text || lang === 'en') return text;
  if (TRANS[text]) return TRANS[text];
  let r = text;
  for (const [en, zh] of Object.entries(TRANS)) {{
    if (r.includes(en)) r = r.replaceAll(en, zh);
  }}
  return r;
}}

function toast(msg) {{
  const el = document.createElement('div'); el.className = 'toast'; el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 1800);
}}

function copy(text, btn) {{
  navigator.clipboard.writeText(text).then(() => {{
    const orig = btn.textContent;
    btn.classList.add('copied'); btn.textContent = '已复制!';
    setTimeout(() => {{ btn.classList.remove('copied'); btn.textContent = orig; }}, 1500);
  }}).catch(() => toast('复制失败'));
}}

// Global click handler for copy buttons (avoids onclick escaping issues)
document.addEventListener('click', e => {{
  const btn = e.target.closest('.copy-btn');
  if (!btn) return;
  const raw = btn.dataset.copy;
  if (raw !== undefined) copy(raw, btn);
}});

// ── RENDER: Colors (96) ──
function renderColors(data) {{
  return data.map(c => {{
    const cssCopy = '--primary: '+c['Primary (Hex)']+'; --secondary: '+c['Secondary (Hex)']+'; --cta: '+c['CTA (Hex)']+'; --bg: '+c['Background (Hex)']+'; --text: '+c['Text (Hex)']+'; --border: '+c['Border (Hex)']+';';
    const promptCopy = 'Use color palette: '+c['Product Type']+' \\u2014 primary '+c['Primary (Hex)']+', secondary '+c['Secondary (Hex)']+', CTA '+c['CTA (Hex)']+', background '+c['Background (Hex)']+', text '+c['Text (Hex)']+'. '+c.Notes;
    return `
    <div class="color-card" data-search="${{c['Product Type']}} ${{c.Notes}}">
      <div class="color-demo" style="background:${{c['Background (Hex)']}};color:${{c['Text (Hex)']}}">
        <div class="chip" style="background:${{c['Primary (Hex)']}}22;color:${{c['Primary (Hex)']}}">${{t(c['Product Type'])}}</div>
        <div class="demo-h" style="color:${{c['Text (Hex)']}}">${{lang==='zh'?'设计系统预览':'Design System Preview'}}</div>
        <div class="demo-p" style="color:${{c['Text (Hex)']}};opacity:.7">${{lang==='zh'?'这套配色方案适用于现代Web应用，确保WCAG AA级对比度。':'A modern palette with WCAG AA contrast. Built for web applications.'}}</div>
        <div class="demo-btn" style="background:${{c['CTA (Hex)']}};color:#fff">${{lang==='zh'?'立即体验':'Get Started'}}</div>
        <div class="demo-dots" style="border-top-color:${{c['Border (Hex)']}}">
          <div class="dot" style="background:${{c['Primary (Hex)']}}" title="${{lang==='zh'?'主色':'Primary'}}"><span>${{lang==='zh'?'主色':'Primary'}}</span></div>
          <div class="dot" style="background:${{c['Secondary (Hex)']}}" title="${{lang==='zh'?'辅色':'Secondary'}}"><span>${{lang==='zh'?'辅色':'Secondary'}}</span></div>
          <div class="dot" style="background:${{c['CTA (Hex)']}}" title="CTA"><span>CTA</span></div>
          <div class="dot" style="background:${{c['Background (Hex)']}};border:1px solid ${{c['Border (Hex)']}}" title="${{lang==='zh'?'背景':'BG'}}"><span>${{lang==='zh'?'背景':'BG'}}</span></div>
          <div class="dot" style="background:${{c['Text (Hex)']}}" title="${{lang==='zh'?'文字':'Text'}}"><span>${{lang==='zh'?'文字':'Text'}}</span></div>
        </div>
      </div>
      <div class="copy-bar">
        <button class="copy-btn" data-copy="${{cssCopy.replace(/"/g,'&quot;')}}">复制 CSS 变量</button>
        <button class="copy-btn" data-copy="${{promptCopy.replace(/"/g,'&quot;')}}">复制 AI Prompt</button>
      </div>
    </div>
  `}}).join('');
}}

// ── RENDER: Styles (67) ──
function renderStyles(data) {{
  return data.map(s => {{
    const d = s._demo || {{}};
    const aiPrompt = s['AI Prompt Keywords'];
    const cssTech = s['CSS/Technical Keywords'];
    const bg = d.bg || '#fafafa';
    const txt = d.text || '#1a1a2e';
    const acc = d.accent || '#6366f1';
    const badgeText = d.badge_text || (isDark ? '#ffffff' : '#0d0d0d');
    const rad = d.radius || '8px';
    const shd = d.shadow || 'none';
    const bdr = d.border || 'none';
    const wgt = d.weight || '400';
    const trans = d.transition || 'all 0.2s ease';
    const grad = d.gradient || '';
    const backdrp = d.backdrop || '';
    const isDark = d.dark || false;

    // Demo background: for glass styles, use solid bg; translucent overlay goes on surface card
    const demoBg = (grad && backdrp === '') ? grad : bg;
    // Surface card styling for glass/translucent effects
    const surfaceBg = backdrp !== ''
      ? (grad || 'rgba(255,255,255,0.10)')
      : (isDark ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.03)');
    const surfaceExtra = backdrp !== ''
      ? 'backdrop-filter:' + backdrp + ';-webkit-backdrop-filter:' + backdrp + ';'
      : '';
    const btnHoverScale = trans === 'none' ? '' : 'transform:scale(1.05);';

    return `
    <div class="style-card" data-search="${{s['Style Category']}} ${{s.Keywords}} ${{s['Best For']}}">
      <div class="style-demo" style="
        background:${{demoBg}};
        color:${{txt}};
        ${{shd !== 'none' ? 'box-shadow:'+shd+';' : ''}}
        ${{bdr !== 'none' ? 'border:'+bdr+';' : ''}}
        ${{backdrp !== '' ? 'backdrop-filter:'+backdrp+';-webkit-backdrop-filter:'+backdrp+';' : ''}}
      ">
        <div class="style-badge" style="background:${{acc}}33;color:${{badgeText}};font-weight:${{wgt}}">${{t(s['Style Category'])}}</div>
        <div class="style-surface" style="
          background:${{surfaceBg}};border-radius:${{rad}};padding:14px 16px;margin:10px 0;
          ${{bdr !== 'none' ? 'border:'+bdr+';' : ''}}
          ${{shd !== 'none' ? 'box-shadow:'+shd+';' : ''}}
          ${{surfaceExtra}}
        ">
          <div class="style-h" style="font-weight:${{wgt}};margin-bottom:2px;${{grad&&backdrp===''?'text-shadow:0 1px 2px rgba(0,0,0,.12);':''}}">${{lang==='zh'?'示例标题展示':'Sample Heading'}}</div>
          <div class="style-p" style="opacity:.85;font-size:.73rem;${{grad&&backdrp===''?'text-shadow:0 1px 2px rgba(0,0,0,.08);':''}}">${{lang==='zh'?'正文文字预览 · 对比度与可读性测试':'Body preview · readability test'}}</div>
          <div style="display:flex;gap:8px;margin-top:10px;align-items:center">
            <span style="
              display:inline-block;padding:7px 16px;border-radius:${{rad}};
              background:${{acc}};color:#fff;font-size:.72rem;font-weight:600;
              ${{shd !== 'none' ? 'box-shadow:'+shd+';' : ''}}
              transition:${{trans}};cursor:pointer;
              ${{btnHoverScale}}
            ">${{lang==='zh'?'操作按钮':'Action'}}</span>
            <span style="
              display:inline-block;width:28px;height:28px;border-radius:${{rad}};
              background:${{surfaceBg}};
              ${{bdr !== 'none' ? 'border:'+bdr+';' : 'border:1px solid '+txt+'33;'}}
              ${{shd !== 'none' ? 'box-shadow:'+shd+';' : ''}}
            "></span>
          </div>
        </div>
        <div class="style-tags">
          <span class="style-tag" style="background:rgba(16,185,129,.15);color:#10b981">&#10003; ${{t(s['Best For'])}}</span>
          <span class="style-tag" style="background:rgba(239,68,68,.1);color:#ef4444">&#10007; ${{t(s['Do Not Use For'])}}</span>
        </div>
      </div>
      <div class="copy-bar">
        <button class="copy-btn" data-copy="${{aiPrompt.replace(/"/g,'&quot;')}}">复制 AI Prompt</button>
        <button class="copy-btn" data-copy="${{cssTech.replace(/"/g,'&quot;')}}">复制 CSS</button>
      </div>
    </div>
  `}}).join('');
}}

// ── RENDER: Typography (57) ──
function renderTypography(data) {{
  return data.map(f => {{
    const cssImport = f['CSS Import'] || '';
    const tailwindCfg = f['Tailwind Config'] || '';
    return `
    <div class="font-card" data-search="${{f['Font Pairing Name']}} ${{f.Category}} ${{f['Mood/Style Keywords']}} ${{f['Best For']}}">
      <h3>${{t(f['Font Pairing Name'])}}</h3>
      <div class="meta">${{f.Category}} &middot; ${{f['Mood/Style Keywords']}}</div>
      <div class="font-preview-heading" style="font-family:'${{f['Heading Font']}}',sans-serif">Heading &mdash; The quick brown fox 字体展示</div>
      <div class="font-preview-body" style="font-family:'${{f['Body Font']}}',sans-serif">Body &mdash; ABC abc 0123 &middot; 天地玄黄宇宙洪荒日月盈昃</div>
      <span class="tag green">${{f['Best For']}}</span>
      <div class="css-import">${{cssImport}}</div>
      <div class="copy-bar">
        <button class="copy-btn" data-copy="${{cssImport.replace(/"/g,'&quot;')}}">复制 CSS Import</button>
        <button class="copy-btn" data-copy="${{tailwindCfg.replace(/"/g,'&quot;')}}">复制 Tailwind 配置</button>
      </div>
    </div>
  `}}).join('');
}}

// ── RENDER: Products (95) ──
function renderProducts(data) {{
  return data.map(p => `
    <div class="product-card" data-search="${{p['Product Type']}} ${{p.Keywords}} ${{p['Primary Style Recommendation']}}">
      <h3>${{t(p['Product Type'])}}</h3>
      <div class="meta">${{lang==='zh'?'主风格':'Primary'}}: ${{p['Primary Style Recommendation']}} · ${{lang==='zh'?'备选':'Alt'}}: ${{p['Secondary Styles'] || '—'}}</div>
      <span class="tag">${{p['Landing Page Pattern']}}</span>
      <span class="tag green">${{p['Color Palette Focus']}}</span>
      <div class="meta" style="margin-top:6px">${{p['Key Considerations']}}</div>
    </div>
  `).join('');
}}

// ── RENDER: Landing (30) ──
function renderLanding(data) {{
  return data.map(l => {{
    const steps = l['Section Order'].split(/,(?=\\s*\\d\\.)/);
    return `
    <div class="landing-card" data-search="${{l['Pattern Name']}} ${{l.Keywords}}">
      <h3>${{t(l['Pattern Name'])}}</h3>
      <div class="flow">
        ${{steps.map(s => `<span class="flow-step">${{s.trim()}}</span>`).join('<span class="flow-arrow">→</span>')}}
      </div>
      <div class="meta">CTA: ${{l['Primary CTA Placement']}} · ${{l['Color Strategy']}}</div>
      <div class="meta">${{lang==='zh'?'效果':'FX'}}: ${{l['Recommended Effects']}}</div>
    </div>
  `}}).join('');
}}

// ── RENDER: Charts (25) ──
function renderCharts(data) {{
  return data.map(c => `
    <div class="chart-card" data-search="${{c['Data Type']}} ${{c.Keywords}}">
      <h3>${{c['Best Chart Type']}}</h3>
      <div class="meta">${{c['Data Type']}} · ${{c['Library Recommendation']}}</div>
      <span class="tag">${{c['Interactive Level']}}</span>
      <span class="tag green">${{c['Performance Impact']}}</span>
      <div class="meta" style="margin-top:4px">${{c['Accessibility Notes']}}</div>
    </div>
  `).join('');
}}

// ── RENDER: UX Guidelines (98) ──
function renderUX(data) {{
  return data.map(u => `
    <div class="ux-card ${{(u.Severity||'').toLowerCase().replace(/[^a-z]/g,'-')}}" data-search="${{u.Category}} ${{u.Issue}} ${{u.Platform}}">
      <h3>${{u.Issue}}</h3>
      <div class="meta">${{u.Category}} · ${{u.Platform}} · <b>${{u.Severity}}</b></div>
      <div class="do-dont">
        <div><span class="do">&#10003; ${{u.Do}}</span></div>
        <div><span class="dont">&#10007; ${{u['Don\\'t']}}</span></div>
      </div>
    </div>
  `).join('');
}}

// ── RENDER: UI Reasoning ──
function renderUIReasoning(data) {{
  return data.map(r => `
    <div class="product-card" data-search="${{r.UI_Category}} ${{r.Recommended_Pattern}} ${{r.Style_Priority}}">
      <h3>${{t(r.UI_Category)}}</h3>
      <span class="tag">${{r.Style_Priority}}</span>
      <span class="tag green">${{r.Color_Mood}}</span>
      <span class="tag amber">${{r.Typography_Mood}}</span>
      <div class="meta" style="margin-top:6px">FX: ${{r.Key_Effects}}</div>
      <div style="font-size:.73rem;color:#ef4444;margin-top:4px;">&#10007; ${{r.Anti_Patterns}}</div>
    </div>
  `).join('');
}}

// ── RENDER: React Perf ──
function renderReactPerf(data) {{
  return data.map(r => `
    <div class="ux-card ${{(r.Severity||'').toLowerCase().replace(/[^a-z]/g,'-')}}" data-search="${{r.Category}} ${{r.Issue}}">
      <h3>${{r.Issue}}</h3>
      <div class="meta">${{r.Category}} · ${{r.Platform}} · <b>${{r.Severity}}</b></div>
      <div class="do-dont">
        <div><span class="do">&#10003; ${{r.Do}}</span></div>
        <div><span class="dont">&#10007; ${{r['Don\\'t']}}</span></div>
      </div>
    </div>
  `).join('');
}}

// ── DATA ──
const DATA = {{
  styles: {j(styles)},
  colors: {j(colors)},
  typography: {j(typography)},
  charts: {j(charts)},
  landing: {j(landing)},
  products: {j(products)},
  ux: {j(ux)},
  uiReasoning: {j(ui_reasoning)},
  reactPerf: {j(react_perf)}
}};

// ── FONT LOADING ──
const FONT_IMPORTS = {j(list(set(r['CSS Import'] for r in typography if r['CSS Import'].strip())))};
let fontsLoaded = false;
function loadFonts() {{
  if (fontsLoaded) return;
  fontsLoaded = true;
  FONT_IMPORTS.forEach(url => {{
    const href = url.replace("@import url('","").replace("');","");
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = href;
    document.head.appendChild(link);
  }});
}}

// ── POPULATE ──
document.getElementById('grid-styles').innerHTML = renderStyles(DATA.styles);
document.getElementById('grid-colors').innerHTML = renderColors(DATA.colors);
document.getElementById('grid-typography').innerHTML = renderTypography(DATA.typography);
document.getElementById('grid-charts').innerHTML = renderCharts(DATA.charts);
document.getElementById('grid-landing').innerHTML = renderLanding(DATA.landing);
document.getElementById('grid-products').innerHTML = renderProducts(DATA.products);
document.getElementById('grid-ux').innerHTML = renderUX(DATA.ux);
document.getElementById('grid-ui-reasoning').innerHTML = renderUIReasoning(DATA.uiReasoning);
document.getElementById('grid-react-perf').innerHTML = renderReactPerf(DATA.reactPerf);

// ── TABS ──
document.getElementById('tabs').addEventListener('click', e => {{
  if (!e.target.classList.contains('tab')) return;
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  e.target.classList.add('active');
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.getElementById('panel-' + e.target.dataset.panel).classList.add('active');
  if (e.target.dataset.panel === 'typography') loadFonts();
  doSearch();
}});

// ── SEARCH ──
function doSearch() {{
  const q = document.getElementById('search').value.toLowerCase().trim();
  const activePanel = document.querySelector('.panel.active');
  const cards = activePanel.querySelectorAll('[data-search]');
  let visible = 0;
  cards.forEach(c => {{
    if (!q || c.dataset.search.toLowerCase().includes(q)) {{ c.classList.remove('hidden'); visible++; }}
    else {{ c.classList.add('hidden'); }}
  }});
  document.getElementById('resultCount').textContent = visible + '/' + cards.length;
}}
document.getElementById('search').addEventListener('input', doSearch);
doSearch();

// ── LANGUAGE TOGGLE ──
document.getElementById('langToggle').addEventListener('click', function() {{
  lang = lang === 'zh' ? 'en' : 'zh';
  this.textContent = lang === 'zh' ? '中' : 'EN';
  this.classList.toggle('active', lang === 'zh');
  // Re-render all panels
  document.getElementById('grid-styles').innerHTML = renderStyles(DATA.styles);
  document.getElementById('grid-colors').innerHTML = renderColors(DATA.colors);
  document.getElementById('grid-typography').innerHTML = renderTypography(DATA.typography);
  document.getElementById('grid-charts').innerHTML = renderCharts(DATA.charts);
  document.getElementById('grid-landing').innerHTML = renderLanding(DATA.landing);
  document.getElementById('grid-products').innerHTML = renderProducts(DATA.products);
  document.getElementById('grid-ux').innerHTML = renderUX(DATA.ux);
  document.getElementById('grid-ui-reasoning').innerHTML = renderUIReasoning(DATA.uiReasoning);
  document.getElementById('grid-react-perf').innerHTML = renderReactPerf(DATA.reactPerf);
  doSearch();
}});

// ── THEME ──
function toggleTheme() {{
  const html = document.documentElement;
  const next = html.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
  html.setAttribute('data-theme', next);
  localStorage.setItem('handbook-theme', next);
  document.getElementById('themeBtn').textContent = next === 'dark' ? '☀' : '🌓';
}}
const saved = localStorage.getItem('handbook-theme') || 'light';
document.documentElement.setAttribute('data-theme', saved);
document.getElementById('themeBtn').textContent = saved === 'dark' ? '☀' : '🌓';
</script>
</body>
</html>"""

with open(OUTPUT, "w") as f:
    f.write(html)

print(f"Written {len(html):,} bytes → {OUTPUT}")
