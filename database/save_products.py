from database.database import SessionLocal
from database.models import ProductDB


def save_products(products):
    """
    Save products from any crawler
    (Amazon Product objects or Noon dictionaries)
    into PostgreSQL.

    If a product already exists (matched by ASIN for Amazon, or by
    product_url for Noon), its price/rating/reviews/image are
    refreshed instead of being skipped - so re-crawling keeps prices
    current rather than only ever inserting brand-new products.
    """

    db = SessionLocal()

    try:

        inserted = 0
        updated = 0

        for product in products:

            # Amazon returns Product objects
            if not isinstance(product, dict):
                website = product.website
                title = product.title
                price = product.price
                rating = product.rating
                reviews = product.reviews
                image = product.image
                url = product.url
                asin = getattr(product, "asin", None)

            # Noon returns dictionaries
            else:
                website = product["website"]
                title = product["title"]
                price = product["price"]
                rating = product["rating"]
                reviews = product["reviews"]
                image = product["image"]
                url = product["url"]
                asin = product.get("asin")

            if not url:
                continue

            # Match existing rows:
            # - Amazon products have a stable ASIN, so match on that
            #   (product_url changes every search due to tracking params)
            # - Noon products have no ASIN, so fall back to product_url
            if asin:
                existing = (
                    db.query(ProductDB)
                    .filter(ProductDB.asin == asin)
                    .first()
                )
            else:
                existing = (
                    db.query(ProductDB)
                    .filter(ProductDB.product_url == url)
                    .first()
                )

            if existing:
                existing.name = title
                existing.price = price
                existing.rating = rating
                existing.reviews = reviews
                existing.image = image
                # product_url is deliberately left as-is for Amazon rows,
                # since it changes on every crawl due to tracking params
                # and isn't the identity we matched on (asin is).
                if not asin:
                    existing.product_url = url
                updated += 1
                continue

            new_product = ProductDB(
                website=website,
                name=title,
                price=price,
                rating=rating,
                reviews=reviews,
                image=image,
                product_url=url,
                asin=asin,
            )

            db.add(new_product)
            inserted += 1

        db.commit()

        print(f"\n✅ {inserted} new product(s) inserted, {updated} existing product(s) refreshed.")

    except Exception as e:

        db.rollback()
        print(f"\n❌ Database Error: {e}")

    finally:

        db.close()