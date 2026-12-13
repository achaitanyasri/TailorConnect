import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta

load_dotenv()

app = Flask(__name__)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')

if not app.config['SECRET_KEY']:
    raise RuntimeError("SECRET_KEY is missing. Set it in your .env file.")

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tailorbox.db'

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    phone = db.Column(db.String(15), nullable=False)

    email = db.Column(db.String(100), unique=True, nullable=False)

    password = db.Column(db.String(100), nullable=False)

    role = db.Column(db.String(20), nullable=False)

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

        name = request.form['name']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']

        user = User(
            name=name,
            phone=phone,
            email=email,
            password=password,
            role=role
        )

        db.session.add(user)
        db.session.commit()

        return redirect('/')

    return render_template('register.html')

@app.route('/users')
def users():

    all_users = User.query.all()

    result = ""

    for user in all_users:
        result += f"{user.name} - {user.email} - {user.role}<br>"

    return result

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(
            email=email,
            password=password
        ).first()

        if user:

            if user.role == 'customer':
                return redirect('/customer')

            elif user.role == 'tailor':
                return redirect('/tailor')

        return "Invalid Email or Password"

    return render_template('login.html')

@app.route('/customer')
def customer_dashboard():
    return render_template('customer_dashboard.html')

@app.route('/tailor')
def tailor_dashboard():

    today = datetime.today().date()

    tomorrow = today + timedelta(days=1)

    all_orders = Order.query.all()

    due_today = 0
    due_tomorrow = 0
    overdue = 0

    for order in all_orders:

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
        total=len(all_orders)
    )

@app.route('/new-order', methods=['GET', 'POST'])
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
def orders():

    all_orders = Order.query.all()

    return render_template(
        'orders.html',
        orders=all_orders
    )

@app.route('/update-status/<int:order_id>/<status>')
def update_status(order_id, status):

    order = Order.query.get(order_id)

    order.status = status

    db.session.commit()

    return redirect('/orders')

@app.route('/edit-order/<int:order_id>', methods=['GET', 'POST'])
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

@app.route('/delete-order/<int:order_id>')
def delete_order(order_id):

    order = Order.query.get_or_404(order_id)

    db.session.delete(order)

    db.session.commit()

    return redirect('/orders')

if __name__ == '__main__':

    with app.app_context():
        db.create_all()

    app.run(debug=True)