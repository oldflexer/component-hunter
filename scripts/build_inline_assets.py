"""Сборка inline-CSS со встроенными шрифтами (base64 data-URI).

Streamlit отдаёт .woff2 как application/octet-stream + nosniff, из-за чего
браузер отказывается загружать шрифты (иконки Font Awesome превращаются в
«квадратики»). Поэтому шрифты встраиваются прямо в CSS как data-URI —
CSS отдаётся как text/css и работает всегда.

Запуск: python scripts/build_inline_assets.py
"""
import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FA_DIR = ROOT / 'static' / 'vendor' / 'fontawesome'
INTER_DIR = ROOT / 'static' / 'vendor' / 'inter'


def inline_fonts(css_text: str, base_dir: Path, url_prefix: str) -> str:
    def repl(match: 're.Match[str]') -> str:
        rel = match.group(1)
        font_path = (base_dir / rel).resolve()
        if not font_path.is_file():
            raise FileNotFoundError(f'font not found: {font_path}')
        b64 = base64.b64encode(font_path.read_bytes()).decode('ascii')
        return f'url(data:font/woff2;base64,{b64})'

    # url(<prefix><file>.woff2) -> data URI
    pattern = re.compile(r'url\(' + re.escape(url_prefix) + r'([^)]+\.woff2)\)')
    css_text = pattern.sub(repl, css_text)
    # drop references to .ttf fallbacks (woff2 is enough for all modern browsers)
    css_text = re.sub(r',\s*url\([^)]+\.ttf\)\s*format\("truetype"\)', '', css_text)
    return css_text


def strip_fa_compat_blocks(css_text: str) -> str:
    """Удалить @font-face блоки обратной совместимости FA4/FA5 (приложение использует только FA6)."""
    css_text = re.sub(r'@font-face\{font-family:"Font Awesome 5 [^"]*"[^}]*\}', '', css_text)
    css_text = re.sub(r'@font-face\{font-family:"FontAwesome"[^}]*\}', '', css_text)
    return css_text


def main() -> None:
    fa_css = (FA_DIR / 'css' / 'all.min.css').read_text(encoding='utf-8')
    fa_css = strip_fa_compat_blocks(fa_css)
    fa_inline = inline_fonts(fa_css, FA_DIR / 'webfonts', '../webfonts/')
    (FA_DIR / 'all.inline.css').write_text(fa_inline, encoding='utf-8')
    print(f'all.inline.css: {len(fa_inline)} bytes')

    inter_css = (INTER_DIR / 'inter.css').read_text(encoding='utf-8')
    inter_inline = inline_fonts(inter_css, INTER_DIR, '')
    (INTER_DIR / 'inter.inline.css').write_text(inter_inline, encoding='utf-8')
    print(f'inter.inline.css: {len(inter_inline)} bytes')


if __name__ == '__main__':
    main()
