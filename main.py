from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required, create_access_token, get_jwt_identity, verify_jwt_in_request
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from models import Base, Product, User, Purchase, Sale, SalesDetail, Payment
from flask_bcrypt import Bcrypt
import sentry_sdk
from sentry_sdk.integrations.flask import FlaskIntegration
from mpesa import make_stk_push
from generate_receipts import create_pdf

sentry_sdk.init(
    dsn="https://bc2da717aeef1559e61924bb06216d6d@o4512049724129280.ingest.us.sentry.io/4512049762205696",
    integrations=[FlaskIntegration()],
    send_default_pii=True,
    traces_sample_rate=1.0,
)

app = Flask(__name__)

CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=True)

app.config["JWT_SECRET_KEY"] = "myduka-super-secret-key-2026-abcdefgbhyrdhkihgffsdd12234hghjuuyfdfghhh"

jwt = JWTManager(app)

bcrypt = Bcrypt(app)

# create a connection to the database using sqlalchemy engine
engine = create_engine("sqlite:///./flask_duka_api.db", echo=True)

# create tables into the database using sqlalchemy 
Base.metadata.create_all(engine)

# create a session to do sql transactions
session = Session(engine)

allowed_methods=["GET","POST","PUT","DELETE","PATCH","HEAD","OPTIONS"]


@app.before_request
def before_request():
    try:
        pass
    except:
        pass


# HOME
@app.route("/",methods = allowed_methods)
def home():
    if request.method == "GET":
        return jsonify({"Flask API" : "Version 1"}), 200
    else:
        return jsonify({"Error" : "Method not allowed"}), 405


# REGISTER
@app.route("/register",methods = allowed_methods)
def register():
    if request.method == "OPTIONS":
        return jsonify({"status":"ok"}), 200
    
    if request.method == "POST":
        data = request.get_json()

        # Check if fields are set
        if not data or not data.get("full_name") or not data.get("email") or not data.get("password"):
            return jsonify({"Error": "Ensure all fields are set"}), 403

        # Check if email exists
        existing = session.scalars(select(User).where(User.email == data["email"])).first()
        if existing:
            return jsonify({"Error": "Email already exists"}), 403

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

        token = create_access_token(identity=str(new_user.id))

        return jsonify({
            "id": new_user.id,
            "full_name": new_user.full_name,
            "email": new_user.email,
            "Message": "User added successfully",
            "access_token": token,
            "url": "http://127.0.0.1:5000/products"
}), 201

    return jsonify({"Error": "Method not allowed"}), 405


# LOGIN   
@app.route("/login",methods = allowed_methods)
def login():
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    elif request.method == "POST":
        data = request.get_json()

        # Check if fields are set
        if not data or not data.get("email") or not data.get("password"):
            return jsonify({"Error": "email and password required"}), 403

        user = session.scalars(select(User).where(User.email == data["email"])).first()

        # Check matching Bcrypt
        if not user or not bcrypt.check_password_hash(user.password, data["password"]):
            return jsonify({"Error": "Invalid email or password"}), 401

        token = create_access_token(identity=str(user.id))

        # Return id 200 if all info is correct
        return jsonify({
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "access_token": token}), 200


# USERS
@app.route("/users", methods = allowed_methods)
@jwt_required()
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


# PRODUCTS
@app.route("/products", methods = allowed_methods)
@jwt_required(optional=True)
def products():
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    current_user_id = int(get_jwt_identity())
    if request.method == "GET":
        query = select(Product).where(Product.user_id == current_user_id)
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
        if not data or not data.get("product_name") or not data.get("buying_price") or not data.get("selling_price"):
            return jsonify({"Error": "Ensure all fields are set"}), 403
        else:
            new_product = Product(
                user_id = current_user_id,
                product_name = data["product_name"],
                buying_price = float(data["buying_price"]),
                selling_price = float(data["selling_price"])
            )
            session.add(new_product)
            session.commit()
            return jsonify({"Message": "A new product has been added successfully"}), 201
    else:
        return jsonify({"Error": "Method not allowed"}), 405


# UPDATE PRODUCT 
@app.route("/products/<int:id>", methods = allowed_methods)
@jwt_required(optional=True)
def update_product(id):
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    current_user_id = int(get_jwt_identity())
    
    if request.method == "PUT":
        prod = session.get(Product, id)
        if not prod or prod.user_id != current_user_id:
            return jsonify({"Error": "Product not found"}), 404
        
        data = request.get_json()
        if not data:
            return jsonify({"Error": "Ensure all fields are set"}), 403
        
        if data.get("product_name"):
            prod.product_name = data["product_name"]
        if data.get("amount"):
            prod.selling_price = float(data["amount"])
        if data.get("buying_price"):
            prod.buying_price = float(data["buying_price"])
        if data.get("selling_price"):
            prod.selling_price = float(data["selling_price"])
        
        session.commit()
        return jsonify({"Message": "Product updated successfully"}), 200
    else:
        return jsonify({"Error": "Method not allowed"}), 405


# PURCHASES
@app.route("/purchases",methods = allowed_methods)
@jwt_required()
def purchases():
    current_user_id = int(get_jwt_identity())
    if request.method == "GET":
        query = select(Purchase).where(Purchase.user_id == current_user_id)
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
                user_id = current_user_id,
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
@app.route("/sales", methods = allowed_methods)
@jwt_required(optional=True)
def sales():
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200
        
    verify_jwt_in_request()
    current_user_id = int(get_jwt_identity())

    if request.method == "GET":
        # joining Sale + SalesDetail 
        query = select(Sale).where(Sale.user_id == current_user_id)
        sales = session.scalars(query).all()
        
        results = []
        for s in sales:
            # details
            detail_q = select(SalesDetail).where(SalesDetail.sale_id == s.id)
            details = session.scalars(detail_q).all()
            for d in details:
                prod = session.get(Product, d.product_id)
                results.append({
                    "id": s.id,
                    "product_name": prod.product_name if prod else "Unknown",
                    "quantity": d.quantity,
                    "created_at": s.created_at.strftime("%Y-%m-%d %I:%M %p") if s.created_at else None
                })
        return jsonify(results), 200

    elif request.method == "POST":
        data = request.get_json()
        product_id = data.get('product_id') 
        quantity = data.get('quantity')

        if not product_id or not quantity:
            return jsonify({"Error": "product_id and quantity required"}), 400

        # 1. 
        new_sale = Sale(user_id=current_user_id)
        session.add(new_sale)
        session.flush()  # gets new_sale.id without commit

        # 2. 
        new_detail = SalesDetail(
            sale_id=new_sale.id,
            product_id=int(product_id),
            quantity=int(quantity)
        )
        session.add(new_detail)
        session.commit()

        return jsonify({"Message": "Sale created successfully"}), 201
    else:
        error = {"Error" : "Method not allowed"}
        return jsonify(error), 405
        

# SALES DETAILS
@app.route("/sales-details",methods = allowed_methods)
@jwt_required()
def sales_details():
    current_user_id = int(get_jwt_identity())
    if request.method == "GET":
        query = select(SalesDetail).join(Sale).where(Sale.user_id == current_user_id)
        sales_details = session.scalars(query)

        results = []
        for detail in sales_details:
            sd = {"id": detail.id,
                 "product_id": detail.product_id,
                 "sale_id": detail.sale_id,
                 "quantity": detail.quantity} 
            results.append(sd)
        return jsonify(results), 200
    
    elif request.method == "POST":
        data = request.get_json()
        sale = session.get(Sale, data["sale_id"])
        if not sale or sale.user_id != current_user_id:
            return jsonify({"Error": "Not allowed"}), 403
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
# @app.route("/payments",methods = allowed_methods)
# @jwt_required()
# def payments():
#     current_user_id = int(get_jwt_identity())
#     if request.method == "GET":
#         query = select(Payment).join(Sale).where(Sale.user_id == current_user_id)
#         payments = session.scalars(query)

#         results = []
#         for p in payments:
#             pay = {"id": p.id,
#                  "sale_id": p.sale_id,
#                  "payment_method": p.payment_method,
#                  "amount_paid": p.amount_paid,
#                  "created_at": p.created_at.strftime("%Y-%m-%d %I:%M %p") if p.created_at else None} 
#             results.append(pay)
#         return jsonify(results), 200
    
#     elif request.method == "POST":
#         data = request.get_json()
#         sale = session.get(Sale, data["sale_id"])
#         if not sale or sale.user_id != current_user_id:
#             return jsonify({"Error": "Not allowed"}), 403
#         else:
#             new_payment = Payment(
#                 sale_id = data["sale_id"],
#                 payment_method = data["payment_method"],
#                 amount_paid = float(data["amount_paid"])
#             )
#             session.add(new_payment)
#             session.commit()
#             return jsonify({"Message": "Payment added successfully"}), 201
#     else:
#         error = {"Error" : "Method not allowed"}
#         return jsonify(error), 405


# PAYMENTS
@app.route("/payments",methods=allowed_methods)
def get_payments():
    query = select(Payment)
    payments = session.scalars(query).all()
    return payments


# STK PUSH
@app.route("/stk_push",methods = allowed_methods)
def stk_push():
    try:
        payload=request.get_json()
        print(payload)
        response = make_stk_push(payload)
        new_payment = Payment(sale_id=payload["sale_id"],
                              amount_paid=payload["amount_paid"],
                              phone_number=payload["phone_number"],
                              mrid=response.get("MerchantRequestID"),
                              crid=response.get("CheckoutRequestID"),
                              status="pending")
        session.add(new_payment)
        session.commit()
        return jsonify({"message": "stk push initiated"}), 201

    except Exception as e:
        print("stk push error")
        return jsonify({"message": "stk push failed"}), 405


# SAF CALLBACK
@app.route('/saf-callback', methods=allowed_methods)
def saf_callback():
    try:
        payload=request.get_json()
        body=payload.get(
            'Body',{}
        )
        stkCallback=body.get('stkCallback',{})
        result_code=stkCallback.get('ResultCode')
        mrid = stkCallback.get('MerchantRequestID')
        crid = stkCallback.get('CheckoutRequestID')

        payment=session.scalars(select(Payment).where(Payment.mrid == mrid, Payment.crid == crid)).first()

        if payment:
            if result_code == 0:
                callback_metadata = stkCallback.get('CallbackMetadata', {}).get('Item', [])
                for item in callback_metadata:
                    if item.get('Name') == 'MpesaReceiptNumber':
                        payment.transaction_code = item.get('Value')
                payment.status = "completed"
            else:
                payment.status = "failed"

            # Commit payment status FIRST — this is critical
            session.commit()

            text = f"Trans Code: {payment.transaction_code}, Amount:{payment.amount_paid}, Date:{payment.created_at}"
            create_pdf(text, payment.transaction_code)

    except Exception as e:
        print({"Error for callback",e})
        session.rollback()
    print("--------callback finished---------",flush=True)
    return {"message":"callback received"}


app.run(debug=True)


