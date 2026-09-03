# Rest API- This is a backend API that follows the 4 rules below.
# 1. It has to have a route.
# 2. It has to have a method (POST/GET/PUT/DELETE).
# 3. It has to have a status code (200, 201, 403, 404, 500).
# 4. It has to return data as JSON (Key : Value pairs).
# 200 -> success, 201 -> created, 400 -> bad request, 401 -> unauthorized, 404 -> Not Found, 409 -> conflict (email exists), 500 -> server error


from flask import Flask, request, jsonify
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from models import Base, Product, User, Purchase, Sale, SalesDetail, Payment
from flask_bcrypt import Bcrypt

app = Flask(__name__)

bcrypt = Bcrypt(app)

# create a connection to the database using sqlalchemy engine
engine = create_engine("sqlite:///./flask_duka_api.db", echo=True)

# create tables into the database using sqlalchemy 
Base.metadata.create_all(engine)

# create a session to do sql transactions
session = Session(engine)


# HOME
@app.route("/")
def home():
    if request.method == "GET":
        data = {"Flask API" : "Version 1"}
        return jsonify(data), 200
    else:
        error = {"Error" : "Method not allowed"}
        return jsonify(error), 405


# PRODUCTS
@app.route("/products",methods = ["GET","POST"])
def products():
    if request.method == "GET":
        # fetch data from the database
        query = select(Product)
        products = session.scalars(query)

        results = []
        for prod in products:
            p = {"id": prod.id,
                 "user_id": prod.user_id,
                 "product_name": prod.product_name,
                 "buying_price": prod.buying_price,
                 "selling_price": prod.selling_price,
                 "created_at": prod.created_at.strftime("%Y-%m-%d %I:%M %p") if prod.created_at else None} 
            results.append(p)
        return jsonify(results), 200
    
    elif request.method == "POST":
        data = request.get_json()
        if not data or not data.get("user_id") or not data.get("product_name") or not data.get("buying_price") or not data.get("selling_price"):
            return jsonify({"Error": "Ensure all fields are set"}), 403
        else:
            # store in the database
            new_product = Product(
                user_id = int(data["user_id"]),
                product_name = data["product_name"],
                buying_price = float(data["buying_price"]),
                selling_price = float(data["selling_price"])
            )
            session.add(new_product)
            session.commit()
            return jsonify({"Message": "A new product has been added successfully"}), 201
    else:
        error = {"Error" : "Method not allowed"}
        return jsonify(error), 405


# PURCHASES
@app.route("/purchases",methods = ["GET","POST"])
def purchases():
    if request.method == "GET":
        query = select(Purchase)
        purchases = session.scalars(query)

        results = []
        for pur in purchases:
            p = {"id": pur.id,
                 "product_id": pur.product_id,
                 "total_cost": pur.total_cost,
                 "created_at": pur.created_at.strftime("%Y-%m-%d %I:%M %p") if pur.created_at else None} 
            results.append(p)
        return jsonify(results), 200
    
    elif request.method == "POST":
        data = request.get_json()
        if not data or not data.get("product_id") or not data.get("total_cost"):
            return jsonify({"Error": "product_id and total_cost required"}), 403
        else:
            # store in the database
            new_purchase = Purchase(
                product_id = data["product_id"],
                total_cost = float(data["total_cost"])
            )
            session.add(new_purchase)
            session.commit()
            return jsonify({"Message": "A new purchase has been made successfully"}), 201
    else:
        error = {"Error" : "Method not allowed"}
        return jsonify(error), 405


# SALES
@app.route("/sales",methods = ["GET","POST"])
def sales():
    if request.method == "GET":
        query = select(Sale)
        sales = session.scalars(query)

        results = []
        for s in sales:
            sl = {"id": s.id,
                 "user_id": s.user_id,
                 "created_at": s.created_at.strftime("%Y-%m-%d %I:%M %p") if s.created_at else None} 
            results.append(sl)
        return jsonify(results), 200
    
    elif request.method == "POST":
        data = request.get_json()
        if not data.get("user_id"):
            return jsonify({"Error": "Ensure all fields are set"}), 403
        else:
            new_sale = Sale(
                user_id = data["user_id"]
            )
            session.add(new_sale)
            session.commit()
            return jsonify({"Message": "Sale created successfully"}), 201
    else:
        error = {"Error" : "Method not allowed"}
        return jsonify(error), 405


# SALES DETAILS
@app.route("/sales-details",methods = ["GET","POST"])
def sales_details():
    if request.method == "GET":
        query = select(SalesDetail)
        sales_details = session.scalars(query)

        results = []
        for sd in sales_details:
            sd = {"id": sd.id,
                 "product_id": sd.product_id,
                 "sale_id": sd.sale_id,
                 "quantity": sd.quantity} 
            results.append(sd)
        return jsonify(results), 200
    
    elif request.method == "POST":
        data = request.get_json()
        if not data or not data.get("product_id") or not data.get("sale_id") or not data.get("quantity"):
            return jsonify({"Error": "Ensure all fields are set"}), 403
        else:
            new_detail = SalesDetail(
                product_id = data["product_id"],
                sale_id = data["sale_id"],
                quantity = int(data["quantity"])
            )
            session.add(new_detail)
            session.commit()
            return jsonify({"Message": "Sales detail added"}), 201
    else:
        error = {"Error" : "Method not allowed"}
        return jsonify(error), 405


# PAYMENTS
@app.route("/payments",methods = ["GET","POST"])
def payments():
    if request.method == "GET":
        query = select(Payment)
        payments = session.scalars(query)

        results = []
        for p in payments:
            p = {"id": p.id,
                 "sale_id": p.sale_id,
                 "payment_method": p.payment_method,
                 "amount_paid": p.amount_paid,
                 "created_at": p.created_at.strftime("%Y-%m-%d %I:%M %p") if p.created_at else None} 
            results.append(p)
        return jsonify(results), 200
    
    elif request.method == "POST":
        data = request.get_json()
        if not data or not data.get("sale_id") or not data.get("payment_method") or not data.get("amount_paid"):
            return jsonify({"Error": "Ensure all fields are set"}), 403
        else:
            new_payment = Payment(
                sale_id = data["sale_id"],
                payment_method = data["payment_method"],
                amount_paid = float(data["amount_paid"])
            )
            session.add(new_payment)
            session.commit()
            return jsonify({"Message": "Payment added successfully"}), 201
    else:
        error = {"Error" : "Method not allowed"}
        return jsonify(error), 405

# USERS
@app.route("/users", methods=["GET"])
def get_users():
    query = select(User)
    users = session.scalars(query)
    results = []
    for u in users:
        results.append({
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "phone_number": u.phone_number,
            "created_at": u.created_at.strftime("%Y-%m-%d %I:%M %p") if u.created_at else None
        })
    return jsonify(results), 200


# REGISTER
@app.route("/register",methods = ["GET","POST"])
def register():
    if request.method == "GET":
        return jsonify({"Error": "Method not allowed"}), 405
    
    elif request.method == "POST":
        data = request.get_json()

        # Check if fields are set
        if not data or not data.get("full_name") or not data.get("email") or not data.get("password"):
            return jsonify({"Error": "Ensure all fields are set"}), 403

        # Check if email exists
        existing = session.scalars(select(User).where(User.email == data["email"])).first()
        if existing:
            return jsonify({"Error": "Email already exists"}), 409

        # Hash password
        hashed_pw = bcrypt.generate_password_hash(data["password"]).decode('utf-8')

        # Store data 
        new_user = User(
            full_name = data["full_name"],
            email = data["email"],
            phone_number = data.get("phone_number", ""),
            password = hashed_pw
        )
        session.add(new_user)
        session.commit()
        return jsonify({"id": new_user.id}), 201


# LOGIN   
@app.route("/login",methods = ["GET","POST"])
def login():
    if request.method == "GET":
        return jsonify({"Error": "Method not allowed"}), 405

    elif request.method == "POST":
        data = request.get_json()

        # Check if fields are set
        if not data or not data.get("email") or not data.get("password"):
            return jsonify({"Error": "email and password required"}), 403

        user = session.scalars(select(User).where(User.email == data["email"])).first()

        # Check matching Bcrypt
        if not user or not bcrypt.check_password_hash(user.password, data["password"]):
            return jsonify({"Error": "Invalid email or password"}), 401

        # Return id 200 if all info is correct
        return jsonify({"id": user.id}), 200

app.run(debug=True)

