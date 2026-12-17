import os
from dotenv import load_dotenv
from functools import wraps
from flask import Flask, render_template, request, redirect, flash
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

        order.amount = float(request.form['amount'])
        order.advance_paid = float(request.form['advance_paid'])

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

if __name__ == '__main__':

    with app.app_context():
        db.create_all()

    app.run(debug=True)