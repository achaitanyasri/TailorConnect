import os
from dotenv import load_dotenv
from functools import wraps
from flask import Flask, render_template, request, redirect, flash, session, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta

load_dotenv()

app = Flask(__name__)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')

if not app.config['SECRET_KEY']:
    raise RuntimeError("SECRET_KEY is missing. Set it in your .env file.")

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tailorbox.db'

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
    customer = db.relationship('User', backref='orders')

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


@app.route('/book-order', methods=['GET', 'POST'])
@login_required
def book_order():

    if current_user.role != 'customer':
        flash('Only customer accounts can book services.')
        return redirect('/tailor')

    if request.method == 'POST':

        dress_type = request.form.get('dress_type', '').strip()
        delivery_date = request.form.get('delivery_date', '').strip()

        if not dress_type or not delivery_date:
            flash('Please enter the dress type and delivery date.')
            return redirect('/book-order')

        try:
            selected_date = datetime.strptime(
                delivery_date, "%Y-%m-%d"
            ).date()

            if selected_date < datetime.today().date():
                flash('Delivery date cannot be in the past.')
                return redirect('/book-order')

            order = Order(
                customer_id=current_user.id,
                customer_name=current_user.name,
                phone=current_user.phone,
                dress_type=dress_type,
                delivery_date=delivery_date,
                amount=0,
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
            flash('Please enter valid measurements and delivery date.')
            return redirect('/book-order')

    return render_template(
        'booking.html',
        today=datetime.today().date().isoformat()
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


@app.route('/tailor')
@login_required
def tailor_dashboard():

    if current_user.role != 'tailor':
        flash('Access denied. Tailor account required.')
        return redirect('/customer')

    today = datetime.today().date()
    tomorrow = today + timedelta(days=1)

    all_orders = Order.query.all()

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

    all_orders = Order.query.all()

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

    order = Order.query.get_or_404(order_id)

    order.status = status
    db.session.commit()

    flash('Order status updated successfully.')
    return redirect('/orders')


@app.route('/edit-order/<int:order_id>', methods=['GET', 'POST'])
@tailor_required
def edit_order(order_id):

    order = Order.query.get_or_404(order_id)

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

        return redirect('/orders')

    return render_template(
        'edit_order.html',
        order=order
    )

@app.route('/delete-order/<int:order_id>', methods=['POST'])
@tailor_required
def delete_order(order_id):

    order = Order.query.get_or_404(order_id)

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