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

app = Flask(__name__)

# create a connection to the database using sqlalchemy engine
engine = create_engine("sqlite:///./flask_duka_api.db", echo=True)

# create tables into the database using sqlalchemy 
Base.metadata.create_all(engine)

# create a session to do sql transactions
session = Session(engine)

user = {"id": 1,
        "full_name": "Hussna",
        "email": "husna1@gmail.com",
        "phone_number": "0700539097",
        "password": "husna1"}


@app.before_request
def before_request():
    try:
        print("A request is coming in!")
        new_user = User(user)
        session.add(new_user)
        session.commit()
        return jsonify({"Message": "User added successfully"})
    except:
        print("Error found")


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
                 "product_name": prod.product_name,
                 "buying_price": prod.buying_price,
                 "selling_price": prod.selling_price,
                 "created_at": prod.created_at.strftime("%Y-%m-%d %I:%M %p") if prod.created_at else None} 
            results.append(p)
        return jsonify(results), 200
    
    elif request.method == "POST":
        data = request.get_json()
        if data["product_name"] == "" or data["buying_price"] == "" or data["selling_price"] == "":
            return jsonify({"Error": "Ensure all fields are set"}), 403
        else:
            # store in the database
            new_product = Product(
                user_id = user["id"],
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
        if data["product_id"] == "" or data["total_cost"] == "":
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
        if data["user_id"] == "":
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
        if data["product_id"] == "" or data["sale_id"] == "" or data["quantity"] == "":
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
        if data["sale_id"] == "" or data["payment_method"] == "" or data["amount_paid"] == "":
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
    

app.run(debug=True)

