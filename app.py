import os
from dotenv import load_dotenv
from functools import wraps
from flask import Flask, render_template, request, redirect, flash, session, url_for, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import uuid
from PIL import Image, UnidentifiedImageError
from io import BytesIO
from datetime import datetime, timedelta

load_dotenv()

app = Flask(__name__)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')

if not app.config['SECRET_KEY']:
    raise RuntimeError("SECRET_KEY is missing. Set it in your .env file.")

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tailorbox.db'

app.config['UPLOAD_FOLDER'] = os.path.join(
    app.instance_path, 'uploads'
)

app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def allowed_image(file):
    if not file or not file.filename:
        return False

    extension = file.filename.rsplit('.', 1)[-1].lower()

    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        return False

    try:
        image_data = file.read()
        file.seek(0)

        image = Image.open(BytesIO(image_data))
        image.verify()

        format_extensions = {
            'PNG': {'png'},
            'JPEG': {'jpg', 'jpeg'},
            'WEBP': {'webp'}
        }

        return extension in format_extensions.get(image.format, set())

    except (UnidentifiedImageError, OSError, ValueError):
        file.seek(0)
        return False

@app.route('/order-photo/<int:order_id>/<photo_type>')
@login_required
def order_photo(order_id, photo_type):

    order = db.session.get(Order, order_id)

    if not order:
        return "Photo not found", 404

    if current_user.role == 'customer':
        if order.customer_id != current_user.id:
            return "Access denied", 403

    elif current_user.role == 'tailor':
        if order.tailor_id != current_user.id:
            return "Access denied", 403

    else:
        return "Access denied", 403

    if photo_type == 'garment':
        filename = order.garment_photo
    elif photo_type == 'reference':
        filename = order.reference_photo
    else:
        return "Photo not found", 404

    if not filename:
        return "Photo not found", 404

    return send_from_directory(
        app.config['UPLOAD_FOLDER'],
        filename
    )

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    phone = db.Column(db.String(15), nullable=False)

    email = db.Column(db.String(100), unique=True, nullable=False)

    password = db.Column(db.String(100), nullable=False)

    role = db.Column(db.String(20), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def tailor_required(function):

    @wraps(function)
    @login_required
    def decorated_function(*args, **kwargs):

        if current_user.role != 'tailor':
            flash('Access denied. Tailor account required.')
            return redirect('/customer')

        return function(*args, **kwargs)

    return decorated_function

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    customer = db.relationship('User', foreign_keys=[customer_id], backref='orders')

    tailor_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=True
    )
    tailor = db.relationship('User', foreign_keys=[tailor_id])

    service_id = db.Column(
        db.Integer,
        db.ForeignKey('tailor_service.id'),
        nullable=True
    )

    service = db.relationship(
        'TailorService',
        foreign_keys=[service_id]
    )

    customer_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False)

    dress_type = db.Column(db.String(100), nullable=False)

    bust = db.Column(db.Float)
    waist = db.Column(db.Float)
    hip = db.Column(db.Float)
    shoulder = db.Column(db.Float)

    delivery_date = db.Column(db.String(20), nullable=False)

    amount = db.Column(db.Float, nullable=False)
    advance_paid = db.Column(db.Float, nullable=False)

    notes = db.Column(db.Text)

    garment_photo = db.Column(db.String(255), nullable=True)

    reference_photo = db.Column(db.String(255), nullable=True)

    status = db.Column(db.String(20), default='Pending')

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    active = db.Column(db.Boolean, default=True)


class SupplyOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tailor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    tailor = db.relationship('User', backref='supply_orders')
    order_date = db.Column(db.DateTime, default=datetime.utcnow)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), default='Placed')


class SupplyOrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    supply_order_id = db.Column(
        db.Integer, db.ForeignKey('supply_order.id'), nullable=False
    )
    product_id = db.Column(
        db.Integer, db.ForeignKey('product.id'), nullable=False
    )
    product = db.relationship('Product')
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)

class CustomerProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        unique=True,
        nullable=False
    )

    user = db.relationship('User', backref='customer_profile')

    bust = db.Column(db.Float)
    waist = db.Column(db.Float)
    hip = db.Column(db.Float)
    shoulder = db.Column(db.Float)

    address = db.Column(db.Text)
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    pincode = db.Column(db.String(10))


class TailorProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        unique=True,
        nullable=False
    )

    user = db.relationship('User', backref='tailor_profile')

    business_name = db.Column(db.String(150))
    description = db.Column(db.Text)

    address = db.Column(db.Text)
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    pincode = db.Column(db.String(10))

    experience_years = db.Column(db.Integer)
    service_area = db.Column(db.String(150))

class Review(db.Model):
    __table_args__ = (
        db.CheckConstraint(
            'rating >= 1 AND rating <= 5',
            name='check_review_rating'
        ),
    )
    id = db.Column(db.Integer, primary_key=True)

    order_id = db.Column(
        db.Integer,
        db.ForeignKey('order.id'),
        unique=True,
        nullable=False
    )

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    tailor_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    order = db.relationship(
        'Order',
        backref=db.backref('review', uselist=False)
    )

    customer = db.relationship(
        'User',
        foreign_keys=[customer_id]
    )

    tailor = db.relationship(
        'User',
        foreign_keys=[tailor_id]
    )
class TailorService(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    tailor_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    tailor = db.relationship('User', backref='services')

    service_name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    estimated_days = db.Column(db.Integer)
    active = db.Column(db.Boolean, default=True)


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name'].strip()
        phone = request.form['phone'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        role = request.form['role']

        if role not in ['customer', 'tailor']:
            flash('Invalid account type.')
            return redirect('/register')

        if User.query.filter_by(email=email).first():
            flash('An account with this email already exists.')
            return redirect('/register')

        user = User(
            name=name,
            phone=phone,
            email=email,
            password=generate_password_hash(password),
            role=role
        )

        db.session.add(user)
        db.session.flush()

        if role == 'customer':
            profile = CustomerProfile(user_id=user.id)
            db.session.add(profile)

        elif role == 'tailor':
            profile = TailorProfile(user_id=user.id)
            db.session.add(profile)

        db.session.commit()

        flash('Registration successful. Please log in.')
        return redirect('/login')

    return render_template('register.html')


#@app.route('/users')
#def users():
#
#    all_users = User.query.all()
#
#    result = ""
#
#    for user in all_users:
#        result += f"{user.name} - {user.email} - {user.role}<br>"
#
#    return result


@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email'].strip().lower()
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            login_user(user)

            if user.role == 'customer':
                return redirect('/customer')

            elif user.role == 'tailor':
                return redirect('/tailor')

        flash('Invalid email or password.')
        return redirect('/login')

    return render_template('login.html')

@app.route('/logout', methods=['POST'])
@login_required
def logout():

    logout_user()
    flash('You have been logged out successfully.')

    return redirect('/login')

@app.route('/customer')
@login_required
def customer_dashboard():

    if current_user.role != 'customer':
        flash('Access denied. Customer account required.')
        return redirect('/tailor')

    return render_template('customer_dashboard.html')

@app.route('/find-tailors')
@login_required
def find_tailors():

    if current_user.role != 'customer':
        flash('Customer account required.')
        return redirect('/tailor')

    tailors = User.query.filter_by(role='tailor').all()

    tailor_list = []

    for tailor in tailors:

        profile = TailorProfile.query.filter_by(
            user_id=tailor.id
        ).first()

        if not profile or not profile.business_name:
            continue

        services = TailorService.query.filter_by(
            tailor_id=tailor.id,
            active=True
        ).all()

        reviews = Review.query.filter_by(
            tailor_id=tailor.id
        ).all()

        review_count = len(reviews)

        average_rating = (
            round(sum(review.rating for review in reviews) / review_count, 1)
            if review_count else 0
        )

        tailor_list.append({
            'id': tailor.id,
            'business_name': profile.business_name,
            'description': profile.description,
            'city': profile.city,
            'state': profile.state,
            'experience_years': profile.experience_years,
            'average_rating': average_rating,
            'review_count': review_count,
            'services': services
        })

    return render_template(
        'find_tailors.html',
        tailors=tailor_list
    )

@app.route('/tailor-profile/<int:tailor_id>')
@login_required
def public_tailor_profile(tailor_id):

    if current_user.role != 'customer':
        flash('Customer account required.')
        return redirect('/tailor')

    tailor = User.query.filter_by(
        id=tailor_id,
        role='tailor'
    ).first_or_404()

    profile = TailorProfile.query.filter_by(
        user_id=tailor.id
    ).first()

    if not profile or not profile.business_name:
        flash('This tailoring business is not available.')
        return redirect('/find-tailors')

    services = TailorService.query.filter_by(
        tailor_id=tailor.id,
        active=True
    ).order_by(TailorService.service_name).all()

    reviews = Review.query.filter_by(
        tailor_id=tailor.id
    ).order_by(Review.created_at.desc()).all()

    review_count = len(reviews)

    average_rating = (
        round(sum(review.rating for review in reviews) / review_count, 1)
        if review_count else 0
    )

    return render_template(
        'public_tailor_profile.html',
        tailor=tailor,
        profile=profile,
        reviews=reviews,
        average_rating=average_rating,
        review_count=review_count,
        services=services
    )

@app.route('/customer-profile', methods=['GET', 'POST'])
@login_required
def customer_profile():

    if current_user.role != 'customer':
        flash('Customer account required.')
        return redirect('/tailor')

    profile = CustomerProfile.query.filter_by(
        user_id=current_user.id
    ).first()

    if not profile:
        profile = CustomerProfile(user_id=current_user.id)
        db.session.add(profile)
        db.session.commit()

    if request.method == 'POST':

        current_user.name = request.form.get('name', '').strip()
        current_user.phone = request.form.get('phone', '').strip()

        profile.bust = request.form.get('bust', type=float)
        profile.waist = request.form.get('waist', type=float)
        profile.hip = request.form.get('hip', type=float)
        profile.shoulder = request.form.get('shoulder', type=float)

        profile.address = request.form.get('address', '').strip()
        profile.city = request.form.get('city', '').strip()
        profile.state = request.form.get('state', '').strip()
        profile.pincode = request.form.get('pincode', '').strip()

        db.session.commit()

        flash('Profile updated successfully.')
        return redirect('/customer-profile')

    return render_template(
        'customer_profile.html',
        profile=profile
    )

@app.route('/tailor-profile', methods=['GET', 'POST'])
@login_required
def tailor_profile():

    if current_user.role != 'tailor':
        flash('Tailor account required.')
        return redirect('/customer')

    profile = TailorProfile.query.filter_by(
        user_id=current_user.id
    ).first()

    if not profile:
        profile = TailorProfile(user_id=current_user.id)
        db.session.add(profile)
        db.session.commit()

    if request.method == 'POST':

        current_user.name = request.form.get('name', '').strip()
        current_user.phone = request.form.get('phone', '').strip()

        profile.business_name = request.form.get('business_name', '').strip()
        profile.description = request.form.get('description', '').strip()

        profile.address = request.form.get('address', '').strip()
        profile.city = request.form.get('city', '').strip()
        profile.state = request.form.get('state', '').strip()
        profile.pincode = request.form.get('pincode', '').strip()

        profile.experience_years = request.form.get(
            'experience_years', type=int
        )

        profile.service_area = request.form.get(
            'service_area', ''
        ).strip()

        db.session.commit()

        flash('Business profile updated successfully.')
        return redirect('/tailor-profile')

    return render_template(
        'tailor_profile.html',
        profile=profile
    )

@app.route('/my-services', methods=['GET', 'POST'])
@login_required
def my_services():

    if current_user.role != 'tailor':
        flash('Tailor account required.')
        return redirect('/customer')

    if request.method == 'POST':

        service_name = request.form.get('service_name', '').strip()
        description = request.form.get('description', '').strip()

        try:
            price = float(request.form.get('price', 0))
            estimated_days = int(request.form.get('estimated_days', 0))
        except ValueError:
            flash('Enter valid price and estimated days.')
            return redirect('/my-services')

        if not service_name or price <= 0 or estimated_days <= 0:
            flash('Enter a valid service name, price and delivery estimate.')
            return redirect('/my-services')

        service = TailorService(
            tailor_id=current_user.id,
            service_name=service_name,
            description=description,
            price=price,
            estimated_days=estimated_days,
            active=True
        )

        db.session.add(service)
        db.session.commit()

        flash('Service added successfully.')
        return redirect('/my-services')

    services = TailorService.query.filter_by(
        tailor_id=current_user.id
    ).order_by(TailorService.id.desc()).all()

    return render_template(
        'my_services.html',
        services=services
    )


@app.route('/edit-service/<int:service_id>', methods=['GET', 'POST'])
@login_required
def edit_service(service_id):

    if current_user.role != 'tailor':
        flash('Tailor account required.')
        return redirect('/customer')

    service = TailorService.query.filter_by(
        id=service_id,
        tailor_id=current_user.id
    ).first_or_404()

    if request.method == 'POST':

        service_name = request.form.get('service_name', '').strip()
        description = request.form.get('description', '').strip()

        try:
            price = float(request.form.get('price', 0))
            estimated_days = int(request.form.get('estimated_days', 0))
        except ValueError:
            flash('Enter valid price and estimated days.')
            return redirect(f'/edit-service/{service.id}')

        if not service_name or price <= 0 or estimated_days <= 0:
            flash('Enter valid service details.')
            return redirect(f'/edit-service/{service.id}')

        service.service_name = service_name
        service.description = description
        service.price = price
        service.estimated_days = estimated_days

        db.session.commit()

        flash('Service updated successfully.')
        return redirect('/my-services')

    return render_template(
        'edit_service.html',
        service=service
    )


@app.route('/toggle-service/<int:service_id>', methods=['POST'])
@login_required
def toggle_service(service_id):

    if current_user.role != 'tailor':
        flash('Tailor account required.')
        return redirect('/customer')

    service = TailorService.query.filter_by(
        id=service_id,
        tailor_id=current_user.id
    ).first_or_404()

    service.active = not service.active
    db.session.commit()

    flash('Service availability updated.')
    return redirect('/my-services')

@app.route('/book-order', methods=['GET', 'POST'])
@login_required
def book_order():

    if current_user.role != 'customer':
        flash('Only customer accounts can book services.')
        return redirect('/tailor')

    customer_profile = CustomerProfile.query.filter_by(
        user_id=current_user.id
    ).first()

    if request.method == 'POST':

        service_id = request.form.get('service_id', type=int)
        delivery_date = request.form.get('delivery_date', '').strip()

        selected_service = db.session.get(TailorService, service_id)

        if not selected_service or not selected_service.active:
            flash('Please select a valid active service.')
            return redirect('/find-tailors')

        selected_tailor = User.query.filter_by(
            id=selected_service.tailor_id,
            role='tailor'
        ).first()

        if not selected_tailor:
            flash('The selected tailoring business is unavailable.')
            return redirect('/find-tailors')

        try:
            selected_date = datetime.strptime(
                delivery_date, "%Y-%m-%d"
            ).date()

            if selected_date < datetime.today().date():
                flash('Delivery date cannot be in the past.')
                return redirect(
                    f'/book-order?service_id={selected_service.id}'
                )

            garment_file = request.files.get('garment_photo')
            reference_file = request.files.get('reference_photo')

            if not garment_file or not garment_file.filename:
                flash('Please upload a garment or material photo.')
                return redirect(
                    f'/book-order?service_id={selected_service.id}'
                )

            if not allowed_image(garment_file):
                flash('Garment photo must be PNG, JPG, JPEG, or WEBP.')
                return redirect(
                    f'/book-order?service_id={selected_service.id}'
                )

            if reference_file and reference_file.filename:
                if not allowed_image(reference_file):
                    flash('Reference photo must be PNG, JPG, JPEG, or WEBP.')
                    return redirect(
                        f'/book-order?service_id={selected_service.id}'
                    )

            garment_extension = garment_file.filename.rsplit('.', 1)[1].lower()
            garment_filename = f"{uuid.uuid4().hex}.{garment_extension}"

            garment_file.save(
                os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    garment_filename
                )
            )

            reference_filename = None

            if reference_file and reference_file.filename:
                reference_extension = reference_file.filename.rsplit('.', 1)[1].lower()
                reference_filename = f"{uuid.uuid4().hex}.{reference_extension}"

                reference_file.save(
                    os.path.join(
                        app.config['UPLOAD_FOLDER'],
                        reference_filename
                    )
                )

            order = Order(
                customer_id=current_user.id,
                tailor_id=selected_tailor.id,
                service_id=selected_service.id,
                customer_name=current_user.name,
                garment_photo=garment_filename,
                reference_photo=reference_filename,
                phone=current_user.phone,
                dress_type=selected_service.service_name,
                delivery_date=delivery_date,
                amount=selected_service.price,
                advance_paid=0,
                notes=request.form.get('notes', '').strip(),
                bust=float(request.form['bust']) if request.form.get('bust') else None,
                waist=float(request.form['waist']) if request.form.get('waist') else None,
                hip=float(request.form['hip']) if request.form.get('hip') else None,
                shoulder=float(request.form['shoulder']) if request.form.get('shoulder') else None,
                status='Pending'
            )

            db.session.add(order)
            db.session.commit()

            flash('Your booking has been submitted successfully.')
            return redirect('/my-bookings')

        except ValueError:
            flash('Please enter a valid delivery date and measurements.')
            return redirect(
                f'/book-order?service_id={selected_service.id}'
            )

    service_id = request.args.get('service_id', type=int)

    selected_service = db.session.get(TailorService, service_id)

    if not selected_service or not selected_service.active:
        flash('Please choose an available service from a tailor profile.')
        return redirect('/find-tailors')

    selected_tailor = User.query.filter_by(
        id=selected_service.tailor_id,
        role='tailor'
    ).first()

    if not selected_tailor:
        flash('The selected tailoring business is unavailable.')
        return redirect('/find-tailors')

    profile = TailorProfile.query.filter_by(
        user_id=selected_tailor.id
    ).first()

    return render_template(
        'booking.html',
        today=datetime.today().date().isoformat(),
        selected_service=selected_service,
        selected_tailor=selected_tailor,
        profile=profile,
        customer_profile=customer_profile
    )


@app.route('/my-bookings')
@login_required
def my_bookings():

    if current_user.role != 'customer':
        flash('Only customers can view their bookings.')
        return redirect('/tailor')

    bookings = Order.query.filter_by(
        customer_id=current_user.id
    ).order_by(Order.id.desc()).all()

    return render_template(
        'my_bookings.html',
        bookings=bookings
    )

@app.route('/review-order/<int:order_id>', methods=['GET', 'POST'])
@login_required
def review_order(order_id):

    if current_user.role != 'customer':
        flash('Only customers can submit reviews.')
        return redirect('/customer')

    order = Order.query.filter_by(
        id=order_id,
        customer_id=current_user.id
    ).first_or_404()

    if order.status != 'Delivered':
        flash('You can review an order only after delivery.')
        return redirect('/my-bookings')

    if not order.tailor_id or order.tailor_id == current_user.id:
        flash('This order is not eligible for a review.')
        return redirect('/my-bookings')

    existing_review = Review.query.filter_by(
        order_id=order.id
    ).first()

    if existing_review:
        flash('You have already reviewed this order.')
        return redirect('/my-bookings')

    if request.method == 'POST':

        try:
            rating = int(request.form.get('rating', ''))
        except (TypeError, ValueError):
            rating = 0

        comment = request.form.get('comment', '').strip()

        if rating < 1 or rating > 5:
            flash('Please select a rating between 1 and 5.')
            return render_template(
                'review_order.html',
                order=order
            )

        if len(comment) > 1000:
            flash('Review cannot exceed 1000 characters.')
            return render_template(
                'review_order.html',
                order=order
            )

        review = Review(
            order_id=order.id,
            customer_id=current_user.id,
            tailor_id=order.tailor_id,
            rating=rating,
            comment=comment
        )

        db.session.add(review)
        db.session.commit()

        flash('Thank you! Your review has been submitted.')
        return redirect('/my-bookings')

    return render_template(
        'review_order.html',
        order=order
    )

@app.route('/tailor')
@login_required
def tailor_dashboard():

    if current_user.role != 'tailor':
        flash('Access denied. Tailor account required.')
        return redirect('/customer')

    today = datetime.today().date()
    tomorrow = today + timedelta(days=1)

    all_orders = Order.query.filter_by(
        tailor_id=current_user.id
    ).all()

    due_today = 0
    due_tomorrow = 0
    overdue = 0
    pending_orders = 0
    delivered_orders = 0

    for order in all_orders:

        if order.status == 'Delivered':
            delivered_orders += 1
            continue

        if order.status == 'Pending':
            pending_orders += 1

        order_date = datetime.strptime(
            order.delivery_date,
            "%Y-%m-%d"
        ).date()

        if order_date == today:
            due_today += 1

        elif order_date == tomorrow:
            due_tomorrow += 1

        elif order_date < today:
            overdue += 1

    return render_template(
        'tailor_dashboard.html',
        due_today=due_today,
        due_tomorrow=due_tomorrow,
        overdue=overdue,
        pending_orders=pending_orders,
        delivered_orders=delivered_orders,
        total=len(all_orders)
    )

@app.route('/new-order', methods=['GET', 'POST'])
@tailor_required
def new_order():
    warning = ""

    if request.method == 'POST':

        order = Order(
            tailor_id=current_user.id,
            customer_name=request.form['customer_name'],
            phone=request.form['phone'],
            dress_type=request.form['dress_type'],
            delivery_date=request.form['delivery_date'],
            amount=float(request.form['amount']),
            advance_paid=float(request.form['advance_paid']),
            notes=request.form['notes'],
            bust=float(request.form['bust']),
            waist=float(request.form['waist']),
            hip=float(request.form['hip']),
            shoulder=float(request.form['shoulder'])
        )

        db.session.add(order)
        db.session.commit()

        return redirect('/orders')
    return render_template('new_order.html')

@app.route('/check-date', methods=['POST'])
@tailor_required
def check_date():

    selected_date = request.form['delivery_date']

    count = Order.query.filter_by(
        tailor_id=current_user.id,
        delivery_date=selected_date
    ).count()

    return render_template(
        'availability.html',
        selected_date=selected_date,
        count=count
    )
    

@app.route('/orders')
@tailor_required
def orders():

    all_orders = Order.query.filter_by(
        tailor_id=current_user.id
    ).all()

    return render_template(
        'orders.html',
        orders=all_orders
    )


@app.route('/update-status/<int:order_id>/<status>', methods=['POST'])
@tailor_required
def update_status(order_id, status):

    allowed_statuses = [
        'Pending',
        'Cutting',
        'Stitching',
        'Ready',
        'Delivered'
    ]

    if status not in allowed_statuses:
        flash('Invalid order status.')
        return redirect('/orders')

    order = Order.query.filter_by(
        id=order_id,
        tailor_id=current_user.id
    ).first_or_404()

    order.status = status
    db.session.commit()

    flash('Order status updated successfully.')
    return redirect('/orders')


@app.route('/edit-order/<int:order_id>', methods=['GET', 'POST'])
@tailor_required
def edit_order(order_id):

    order = Order.query.filter_by(
        id=order_id,
        tailor_id=current_user.id
    ).first_or_404()

    if request.method == 'POST':

        order.customer_name = request.form['customer_name']
        order.phone = request.form['phone']
        order.dress_type = request.form['dress_type']

        order.bust = float(request.form['bust'])
        order.waist = float(request.form['waist'])
        order.hip = float(request.form['hip'])
        order.shoulder = float(request.form['shoulder'])

        order.delivery_date = request.form['delivery_date']

        try:
            amount = float(request.form['amount'])
            advance_paid = float(request.form['advance_paid'])
        except ValueError:
            flash('Please enter valid payment amounts.')
            return redirect(f'/edit-order/{order.id}')

        if amount < 0 or advance_paid < 0:
            flash('Payment amounts cannot be negative.')
            return redirect(f'/edit-order/{order.id}')

        if advance_paid > amount:
            flash('Advance payment cannot exceed the total amount.')
            return redirect(f'/edit-order/{order.id}')

        order.amount = amount
        order.advance_paid = advance_paid
        
        order.notes = request.form['notes']

        db.session.commit()
        db.session.commit()

        return redirect('/orders')

    return render_template(
        'edit_order.html',
        order=order
    )

@app.route('/delete-order/<int:order_id>', methods=['POST'])
@tailor_required
def delete_order(order_id):

    order = Order.query.filter_by(
        id=order_id,
        tailor_id=current_user.id
    ).first_or_404()

    db.session.delete(order)
    db.session.commit()

    flash('Order deleted successfully.')
    return redirect('/orders')

@app.route('/products')
@tailor_required
def products():
    materials = Product.query.filter_by(active=True).order_by(
        Product.category, Product.name
    ).all()

    return render_template('products.html', products=materials)

@app.route('/add-to-cart/<int:product_id>', methods=['POST'])
@tailor_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)

    cart_key = f'cart_{current_user.id}'
    cart = session.get(cart_key, {})
    key = str(product_id)

    quantity = cart.get(key, 0) + 1

    if not product.active or quantity > product.stock:
        flash('Insufficient stock.')
        return redirect('/products')

    cart[key] = quantity
    session[cart_key] = cart

    flash(f'{product.name} added to cart.')
    return redirect('/products')

@app.route('/cart')
@tailor_required
def view_cart():
    cart = session.get(f'cart_{current_user.id}', {})
    items = []
    total = 0

    for product_id, quantity in cart.items():
        product = db.session.get(Product, int(product_id))

        if product:
            subtotal = product.price * quantity
            total += subtotal

            items.append({
                'product': product,
                'quantity': quantity,
                'subtotal': subtotal
            })

    return render_template(
        'cart.html', items=items, total=total
    )

@app.route('/update-cart/<int:product_id>', methods=['POST'])
@tailor_required
def update_cart(product_id):
    product = db.session.get(Product, product_id)

    if not product:
        flash('Product not found.')
        return redirect('/cart')

    cart_key = f'cart_{current_user.id}'
    cart = session.get(cart_key, {})

    try:
        quantity = int(request.form.get('quantity', 0))
    except ValueError:
        flash('Invalid quantity.')
        return redirect('/cart')

    if quantity <= 0:
        cart.pop(str(product_id), None)

    elif quantity > product.stock:
        flash('Requested quantity exceeds available stock.')
        return redirect('/cart')

    else:
        cart[str(product_id)] = quantity

    session[cart_key] = cart
    flash('Cart updated successfully.')
    return redirect('/cart')


@app.route('/remove-from-cart/<int:product_id>', methods=['POST'])
@tailor_required
def remove_from_cart(product_id):
    cart_key = f'cart_{current_user.id}'
    cart = session.get(cart_key, {})

    cart.pop(str(product_id), None)

    session[cart_key] = cart
    flash('Product removed from cart.')
    return redirect('/cart')

@app.route('/checkout', methods=['POST'])
@tailor_required
def checkout():
    cart_key = f'cart_{current_user.id}'
    cart = session.get(cart_key, {})

    if not cart:
        flash('Your cart is empty.')
        return redirect('/cart')

    total = 0
    order_items = []

    # Validate all products and quantities first
    for product_id, quantity in cart.items():
        product = db.session.get(Product, int(product_id))

        if not product or not product.active:
            flash('A product in your cart is unavailable.')
            return redirect('/cart')

        if quantity <= 0 or quantity > product.stock:
            flash(f'Insufficient stock for {product.name}.')
            return redirect('/cart')

        subtotal = product.price * quantity
        total += subtotal

        order_items.append((product, quantity))

    try:
        # Create the supply order
        supply_order = SupplyOrder(
            tailor_id=current_user.id,
            total_amount=total,
            status='Placed'
        )

        db.session.add(supply_order)
        db.session.flush()

        # Create order items and update stock
        for product, quantity in order_items:
            item = SupplyOrderItem(
                supply_order_id=supply_order.id,
                product_id=product.id,
                quantity=quantity,
                unit_price=product.price
            )

            db.session.add(item)
            product.stock -= quantity

        db.session.commit()

        session.pop(cart_key, None)

        flash(f'Order #{supply_order.id} placed successfully!')
        return redirect('/supply-orders')

    except Exception:
        db.session.rollback()
        flash('Unable to place your order. Please try again.')
        return redirect('/cart')

@app.route('/supply-orders')
@tailor_required
def supply_orders():
    orders = SupplyOrder.query.filter_by(
        tailor_id=current_user.id
    ).order_by(SupplyOrder.id.desc()).all()

    order_items = {}

    for order in orders:
        order_items[order.id] = SupplyOrderItem.query.filter_by(
            supply_order_id=order.id
        ).all()

    return render_template(
        'supply_orders.html',
        orders=orders,
        order_items=order_items
    )

if __name__ == '__main__':

    with app.app_context():
        db.create_all()

    app.run(debug=True)