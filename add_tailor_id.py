from app import app, db
from sqlalchemy import text

with app.app_context():
    db.session.execute(
        text('ALTER TABLE "order" ADD COLUMN tailor_id INTEGER REFERENCES "user"(id)')
    )
    db.session.commit()
    print("tailor_id column added successfully")
