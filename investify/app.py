from flask import Flask, render_template, request, redirect, session, jsonify
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import MySQLdb.cursors
import random

app = Flask(__name__)
app.secret_key = "investify_secret_key"

# =========================
# MYSQL CONFIG
# =========================

app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root"
app.config["MYSQL_PASSWORD"] = "24252627"
app.config["MYSQL_DB"] = "investify"

mysql = MySQL(app)

# =========================
# MARKET STATUS FUNCTION
# =========================

def market_status():
    now = datetime.now()
    day = now.weekday()

    current_time = now.strftime("%I:%M %p")

    open_time = now.replace(hour=9, minute=15, second=0)
    close_time = now.replace(hour=15, minute=30, second=0)

    market_open = False

    if day < 5:
        if open_time <= now <= close_time:
            market_open = True

    next_day = now

    if day == 4 and now > close_time:
        next_day = now.replace(day=now.day + 3)
    elif day == 5:
        next_day = now.replace(day=now.day + 2)
    elif day == 6:
        next_day = now.replace(day=now.day + 1)
    elif now > close_time:
        next_day = now.replace(day=now.day + 1)

    return {
        "market_open": market_open,
        "current_time": current_time,
        "next_day": next_day.strftime("%A, %B %d")
    }

# =========================
# HOME
# =========================

@app.route("/")
def home():

    if "loggedin" not in session:
        return redirect("/login")

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    user_id = session["id"]

    cursor.execute("SELECT * FROM wallet WHERE user_id=%s", (user_id,))
    wallet = cursor.fetchone()

    if not wallet:
        cursor.execute("INSERT INTO wallet(user_id,balance) VALUES(%s,%s)", (user_id, 0))
        mysql.connection.commit()

        cursor.execute("SELECT * FROM wallet WHERE user_id=%s", (user_id,))
        wallet = cursor.fetchone()

    cursor.execute("SELECT * FROM transactions WHERE user_id=%s ORDER BY id DESC", (user_id,))
    transactions = cursor.fetchall()

    cursor.execute("SELECT * FROM watchlist WHERE user_id=%s", (user_id,))
    watchlist = cursor.fetchall()

    quotes = [
        "Price is what you pay. Value is what you get. — Warren Buffett",
        "The intelligent investor is a realist. — Benjamin Graham",
        "The stock market is filled with individuals who know the price of everything. — Philip Fisher"
    ]

    stocks = [
        {"name":"Reliance","price":"₹2,850","growth":"+2.5%"},
        {"name":"TCS","price":"₹4,020","growth":"+1.8%"},
        {"name":"Infosys","price":"₹1,540","growth":"+1.2%"},
        {"name":"HDFC","price":"₹1,780","growth":"+2.1%"},
        {"name":"Tata Motors","price":"₹980","growth":"+3.8%"},
    ]

    return render_template(
        "index.html",
        username=session["username"],
        wallet=wallet,
        transactions=transactions,
        quote=random.choice(quotes),
        stocks=stocks,
        market=market_status(),
        watchlist=watchlist
    )

# =========================
# SIGNUP
# =========================

@app.route("/signup", methods=["GET", "POST"])
def signup():

    message = ""

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        account = cursor.fetchone()

        if account:
            message = "Email already exists"
        else:

            cursor.execute(
                "INSERT INTO users(username,email,password) VALUES(%s,%s,%s)",
                (username, email, password)
            )

            mysql.connection.commit()

            return redirect("/login")

    return render_template("signup.html", message=message)

# =========================
# LOGIN
# =========================

@app.route("/login", methods=["GET", "POST"])
def login():

    message = ""

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        if user and check_password_hash(user["password"], password):

            session["loggedin"] = True
            session["id"] = user["id"]
            session["username"] = user["username"]

            return redirect("/")

        else:
            message = "Invalid Email or Password"

    return render_template("login.html", message=message)

# =========================
# LOGOUT
# =========================

@app.route("/logout")
def logout():

    session.clear()
    return redirect("/login")

# =========================
# ADD FUNDS
# =========================

@app.route("/wallet/add", methods=["POST"])
def add_funds():

    amount = float(request.form["amount"])

    user_id = session["id"]

    cursor = mysql.connection.cursor()

    cursor.execute(
        "UPDATE wallet SET balance = balance + %s WHERE user_id=%s",
        (amount, user_id)
    )

    cursor.execute(
        "INSERT INTO transactions(user_id,type,stock_name,amount,status) VALUES(%s,%s,%s,%s,%s)",
        (user_id, "Add Funds", "-", amount, "Success")
    )

    mysql.connection.commit()

    return redirect("/")

# =========================
# WITHDRAW
# =========================

@app.route("/wallet/withdraw", methods=["POST"])
def withdraw_funds():

    amount = float(request.form["amount"])

    user_id = session["id"]

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    cursor.execute("SELECT * FROM wallet WHERE user_id=%s", (user_id,))
    wallet = cursor.fetchone()

    if wallet["balance"] >= amount:

        cursor.execute(
            "UPDATE wallet SET balance = balance - %s WHERE user_id=%s",
            (amount, user_id)
        )

        cursor.execute(
            "INSERT INTO transactions(user_id,type,stock_name,amount,status) VALUES(%s,%s,%s,%s,%s)",
            (user_id, "Withdraw", "-", amount, "Success")
        )

        mysql.connection.commit()

    return redirect("/")

# =========================
# BUY STOCK
# =========================

@app.route("/buy", methods=["POST"])
def buy():

    stock = request.form["stock"]
    amount = request.form["amount"]

    user_id = session["id"]

    cursor = mysql.connection.cursor()

    cursor.execute(
        "INSERT INTO transactions(user_id,type,stock_name,amount,status) VALUES(%s,%s,%s,%s,%s)",
        (user_id, "BUY", stock, amount, "Completed")
    )

    mysql.connection.commit()

    return redirect("/")

# =========================
# SELL STOCK
# =========================

@app.route("/sell", methods=["POST"])
def sell():

    stock = request.form["stock"]
    amount = request.form["amount"]

    user_id = session["id"]

    cursor = mysql.connection.cursor()

    cursor.execute(
        "INSERT INTO transactions(user_id,type,stock_name,amount,status) VALUES(%s,%s,%s,%s,%s)",
        (user_id, "SELL", stock, amount, "Completed")
    )

    mysql.connection.commit()

    return redirect("/")

# =========================
# WATCHLIST
# =========================

@app.route("/watchlist", methods=["POST"])
def watchlist():

    stock = request.form["stock"]

    user_id = session["id"]

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    cursor.execute(
        "SELECT * FROM watchlist WHERE user_id=%s AND stock_name=%s",
        (user_id, stock)
    )

    existing = cursor.fetchone()

    if existing:
        cursor.execute(
            "DELETE FROM watchlist WHERE user_id=%s AND stock_name=%s",
            (user_id, stock)
        )
    else:
        cursor.execute(
            "INSERT INTO watchlist(user_id,stock_name) VALUES(%s,%s)",
            (user_id, stock)
        )

    mysql.connection.commit()

    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)