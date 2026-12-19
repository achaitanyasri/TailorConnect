
from app import app, db, Product

products = [
    {
        "name": "Cotton Sewing Thread",
        "category": "Threads",
        "description": "1000m polyester-cotton sewing thread",
        "price": 45,
        "stock": 100
    },
    {
        "name": "Silk Thread",
        "category": "Threads",
        "description": "Fine silk thread for decorative stitching",
        "price": 60,
        "stock": 50
    },
    {
        "name": "Embroidery Thread Set",
        "category": "Threads",
        "description": "Set of 12 assorted embroidery colours",
        "price": 120,
        "stock": 30
    },
    {
        "name": "Hand Sewing Needles",
        "category": "Needles",
        "description": "Pack of 10 assorted hand sewing needles",
        "price": 25,
        "stock": 100
    },
    {
        "name": "Machine Needles",
        "category": "Needles",
        "description": "Pack of 5 universal sewing machine needles",
        "price": 80,
        "stock": 40
    },
    {
        "name": "Embroidery Needles",
        "category": "Needles",
        "description": "Pack of 6 embroidery needles",
        "price": 35,
        "stock": 40
    },
    {
        "name": "Invisible Zipper",
        "category": "Zippers & Fasteners",
        "description": "20-inch invisible dress zipper",
        "price": 30,
        "stock": 60
    },
    {
        "name": "Metal Zipper",
        "category": "Zippers & Fasteners",
        "description": "12-inch metal zipper",
        "price": 40,
        "stock": 50
    },
    {
        "name": "Blouse Hooks",
        "category": "Zippers & Fasteners",
        "description": "Pack of 12 blouse hooks",
        "price": 20,
        "stock": 100
    },
    {
        "name": "Decorative Buttons",
        "category": "Fabric Accessories",
        "description": "Pack of 10 decorative buttons",
        "price": 50,
        "stock": 50
    },
    {
        "name": "Cotton Lining Fabric",
        "category": "Fabric Accessories",
        "description": "One metre cotton lining fabric",
        "price": 90,
        "stock": 30
    },
    {
        "name": "Fusible Interfacing",
        "category": "Fabric Accessories",
        "description": "One metre fusible garment interfacing",
        "price": 70,
        "stock": 30
    },
    {
        "name": "Measuring Tape",
        "category": "Tools",
        "description": "150 cm flexible measuring tape",
        "price": 30,
        "stock": 50
    },
    {
        "name": "Fabric Scissors",
        "category": "Tools",
        "description": "8-inch tailoring scissors",
        "price": 180,
        "stock": 20
    },
    {
        "name": "Tailor Chalk Set",
        "category": "Tools",
        "description": "Pack of 4 fabric marking chalks",
        "price": 35,
        "stock": 40
    }
]

with app.app_context():
    added = 0

    for item in products:
        existing = Product.query.filter_by(name=item["name"]).first()

        if not existing:
            db.session.add(Product(**item))
            added += 1

    db.session.commit()

    print("Products added:", added)
    print("Total products:", Product.query.count())
