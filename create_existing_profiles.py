from app import app, db, User, CustomerProfile, TailorProfile

with app.app_context():
    users = User.query.all()
    created_customers = 0
    created_tailors = 0

    for user in users:
        if user.role == 'customer':
            profile = CustomerProfile.query.filter_by(user_id=user.id).first()
            if not profile:
                db.session.add(CustomerProfile(user_id=user.id))
                created_customers += 1

        elif user.role == 'tailor':
            profile = TailorProfile.query.filter_by(user_id=user.id).first()
            if not profile:
                db.session.add(TailorProfile(user_id=user.id))
                created_tailors += 1

    db.session.commit()

    print('Customer profiles created:', created_customers)
    print('Tailor profiles created:', created_tailors)
    print('Total customer profiles:', CustomerProfile.query.count())
    print('Total tailor profiles:', TailorProfile.query.count())
