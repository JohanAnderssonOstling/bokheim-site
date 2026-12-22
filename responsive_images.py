"""Build responsive screenshot assets with Pillow and update their HTML references."""

import hashlib
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re

from PIL import Image, ImageSequence


ROOT = Path(__file__).resolve().parent
WIDTHS = (240, 480, 640, 960, 1280)
FULL_WIDTH = "(max-width: 672px) calc(100vw - 48px), (max-width: 896px) calc(100vw - 80px), (max-width: 1168px) calc(64vw - 53px), 693px"
SIZES = {
    "sync-audiobook-computer": "(max-width: 672px) calc(100vw - 100px), (max-width: 1168px) calc(75vw - 130px), 746px",
    "sync-audiobook-phone": "(max-width: 672px) calc(33.4vw - 20px), (max-width: 1168px) calc(25vw - 30px), 262px",
    "sync-computer": "(max-width: 672px) calc(100vw - 68px), (max-width: 896px) calc(75vw - 98px), (max-width: 1168px) calc(48vw - 78px), 482px",
    "sync-phone": "(max-width: 672px) calc(34vw - 31px), (max-width: 896px) calc(25vw - 37px), (max-width: 1168px) calc(16vw - 30px), 155px",
    "books-desktop": "(max-width: 42rem) min(calc(86vw - 43px), 413px), (max-width: 70rem) 413px, min(calc(43.8vw - 37px), 472px)",
    "books-ereader": "(max-width: 42rem) min(calc(30vw - 15px), 144px), (max-width: 70rem) 144px, min(calc(15.3vw - 13px), 165px)",
    "phone": "(max-width: 42rem) min(calc(17.4vw - 8.7px), 84px), (max-width: 70rem) 84px, min(calc(8.9vw - 7.5px), 96px)",
    "annotations-prince": FULL_WIDTH,
}


class Attributes(HTMLParser):
    def handle_starttag(self, tag, attrs):
        self.attrs = dict(attrs)


def attributes(tag):
    parser = Attributes()
    parser.feed(tag)
    return parser.attrs


def set_attributes(tag, values):
    for name, value in values.items():
        tag = re.sub(rf'\s{re.escape(name)}="[^"]*"', "", tag)
        if value is not None:
            tag = tag[:-1] + f' {name}="{escape(value, quote=True)}">'
    return tag


def candidates(url):
    source = ROOT / url.lstrip("/")
    if source.suffix not in (".webp", ".gif"):
        return url
    digest = hashlib.sha256(source.read_bytes()).hexdigest()[:8]
    with Image.open(source) as image:
        items = []
        widths = [width for width in WIDTHS if width < image.width]
        if source.suffix == ".gif":
            widths.append(image.width)
        for width in widths:
            target = source.parent / "responsive" / f"{source.stem}-{digest}-{width}.webp"
            if not target.exists():
                target.parent.mkdir(exist_ok=True)
                height = round(image.height * width / image.width)
                if getattr(image, "is_animated", False):
                    frames = []
                    durations = []
                    for frame in ImageSequence.Iterator(image):
                        frames.append(frame.convert("RGBA").resize((width, height), Image.Resampling.LANCZOS))
                        durations.append(frame.info["duration"])
                    frames[0].save(target, save_all=True, append_images=frames[1:], duration=durations, loop=image.info.get("loop", 0), quality=84, method=6)
                else:
                    image.resize((width, height), Image.Resampling.LANCZOS).save(target, quality=84, method=6)
            items.append(f"/{target.relative_to(ROOT)} {width}w")
        if source.suffix == ".webp":
            items.append(f"{url} {image.width}w")
    return ", ".join(items)


def responsive_page(source):
    # Rebuilding is idempotent; the full-size originals remain the inputs.
    source = re.sub(r'<source data-theme-source="dark"[^>]*>', "", source)

    def image(match):
        tag = match[0]
        url = attributes(tag).get("src", "")
        if not url.startswith("/screenshots/") or not url.endswith((".webp", ".gif")):
            return tag
        name = Path(url).stem
        sizes = next((value for prefix, value in SIZES.items() if name.startswith(prefix)), FULL_WIDTH)
        return set_attributes(tag, {"srcset": candidates(url), "sizes": sizes})

    source = re.sub(r'<img\b[^>]*>', image, source)

    def picture(match):
        tag = match[0]
        img = re.search(r'<img\b[^>]*>', tag)
        attrs = attributes(img[0])
        url = attrs.get("src", "")
        if url == "/icon/bokheim.svg":
            dark = "/screenshots/dark/bokheim.svg?v=2"
        elif url.startswith("/screenshots/"):
            dark = candidates(url.replace("/screenshots/", "/screenshots/dark/", 1))
        else:
            return tag
        sizes = f' sizes="{escape(attrs["sizes"], quote=True)}"' if "sizes" in attrs else ""
        media = f'<source data-theme-source="dark" media="(prefers-color-scheme: dark)" srcset="{dark}"{sizes}>'
        return tag[:img.start()] + media + tag[img.start():]

    source = re.sub(r'<picture\b[^>]*>.*?</picture>', picture, source, flags=re.S)

    def video(match):
        tag = match[0]
        attrs = attributes(tag)
        url = attrs.get("data-poster", attrs.get("poster", ""))
        if not url:
            return tag
        dark = url.replace("/screenshots/", "/screenshots/dark/", 1)
        return set_attributes(tag, {
            "poster": None,
            "data-poster": url,
            "data-poster-srcset": candidates(url),
            "data-dark-poster-srcset": candidates(dark),
        })

    return re.sub(r'<video\b[^>]*>', video, source)
