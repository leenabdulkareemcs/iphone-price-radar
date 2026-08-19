"""
One-time cleanup script. Finds products already saved in the database
that shouldn't be there under the current filtering rules (not an
iPhone, a book, or a known accessory/non-phone category), shows a
preview, and asks for confirmation before deleting anything.

Run it like:

    python cleanup_non_iphone_products.py

Nothing is deleted until you type 'y' at the prompt.
"""

import re

from database.database import SessionLocal
from database.models import ProductDB

ISBN_ASIN_PATTERN = re.compile(r"^\d{9}[\dXx]$")

NON_PHONE_KEYWORDS = [
    # Accessories
    "case", "cover", "screen protector", "protector", "tempered glass",
    "glass", "charger", "cable", "adapter", "holder", "stand", "mount",
    "skin", "sticker", "lens protector", "camera protector", "strap",
    "pouch", "sleeve", "bumper", "kickstand", "wallet", "power bank",
    "powerbank", "earphone", "headphone", "airpods", "wireless charger",
    "car mount", "ring holder", "popsocket", "grip",
    "controller", "gamepad", "joystick",
    "watch", "smartwatch", "airtag", "tracker",
    "headset", "vr headset", "virtual reality", "augmented reality",
    "playstation", "nintendo", "xbox", "steam deck",
    # Books / gift cards
    "gift card", "gift voucher", "بطاقة هدايا", "قسيمة هدايا",
    "for dummies", "the art of", "mastering the", "introduction to",
    "sdk development", "photo techniques", "increasing productivity",
    "book", "novel", "e-book", "ebook",
    # Arabic accessories
    "جراب", "غطاء", "شفاف", "زجاج", "حماية", "واقي", "شاحن", "كابل",
    "سماعة", "سماعات", "حامل", "مسند", "لاصقة", "ساعة", "نظارة",
    "بلاي ستيشن", "نينتندو", "ستيم ديك",
]


def is_bad_row(product):
    name = (product.name or "").lower()
    raw_name = product.name or ""

    # Not actually an iPhone at all (e.g. Samsung, other brands)
    if "iphone" not in name and "ايفون" not in raw_name:
        return True, "doesn't mention iPhone"

    # Book detection via ISBN-format ASIN (Amazon only)
    if product.asin and ISBN_ASIN_PATTERN.match(product.asin):
        return True, "ISBN-format ASIN (book)"

    # Known accessory/non-phone keyword match
    for keyword in NON_PHONE_KEYWORDS:
        if keyword in name or keyword in raw_name:
            return True, f"matched keyword '{keyword}'"

    return False, None


db = SessionLocal()

try:
    all_products = db.query(ProductDB).all()
    bad_rows = []

    for p in all_products:
        bad, reason = is_bad_row(p)
        if bad:
            bad_rows.append((p, reason))

    print(f"Checked {len(all_products)} products.")
    print(f"Found {len(bad_rows)} row(s) that don't belong under current filtering rules.\n")

    if not bad_rows:
        print("Nothing to clean up. Done.")
    else:
        print("Preview:")
        for p, reason in bad_rows:
            print(f"  id={p.id}  [{p.website}]  {p.name[:60]!r}  -> {reason}")

        answer = input(f"\nDelete these {len(bad_rows)} row(s) now? [y/N]: ").strip().lower()

        if answer == "y":
            for p, _ in bad_rows:
                db.delete(p)
            db.commit()
            print(f"\n✅ Deleted {len(bad_rows)} row(s).")
        else:
            print("\nCancelled. No changes made.")

finally:
    db.close()