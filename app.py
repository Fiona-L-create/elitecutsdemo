from flask import Flask, render_template, request, jsonify
import sqlite3
import requests
import base64
from datetime import datetime
import smtplib
import os

app = Flask(__name__)

# ==============================
# DATABASE INITIALIZATION
# ==============================
def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT,
        date TEXT,
        time TEXT,
        status TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()


# ==============================
# HOME ROUTE
# ==============================
@app.route('/')
def home():
    return render_template("index.html")


# ==============================
# BOOKING ROUTE
# ==============================
@app.route('/book', methods=['POST'])
def book():

    name = request.form['name']
    phone = request.form['phone']
    date = request.form['date']
    time = request.form['time']

    # Save booking
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO bookings (name, phone, date, time, status) VALUES (?, ?, ?, ?, ?)",
        (name, phone, date, time, "Pending Payment")
    )
    conn.commit()
    conn.close()

    # Send email
    send_email(name, phone, date, time)

    # Send SMS confirmation
    send_sms(phone, name, date, time)

    # Initiate STK Push
    initiate_stk(phone)

    return "Booking received. Complete payment on your phone."


# ==============================
# EMAIL FUNCTION
# ==============================
def send_email(name, phone, date, time):

    sender = "fionawanja308@gmail.com"
    password = "Fiona_Lameck1"

    message = f"""Subject: New Barbershop Booking

New Booking Details:

Name: {name}
Phone: {phone}
Date: {date}
Time: {time}
"""

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, sender, message)
        server.quit()
    except Exception as e:
        print("Email Error:", e)


# ==============================
# AFRICA'S TALKING SMS
# ==============================
def send_sms(phone, name, date, time):

    username = "Fiona Wanja "
    api_key = "viPC2-Qna"

    url = "https://api.africastalking.com/version1/messaging"

    headers = {
        "apiKey": api_key,
        "Content-Type": "application/x-www-form-urlencoded"
    }

    message = f"Hello {name}, your booking for {date} at {time} has been received. Please complete payment."

    data = {
        "username": username,
        "to": phone,
        "message": message
    }

    try:
        requests.post(url, headers=headers, data=data)
    except Exception as e:
        print("SMS Error:", e)


# ==============================
# DARAJA STK PUSH (SANDBOX)
# ==============================
def initiate_stk(phone):

    consumer_key = "AxjV64bQGDiR4eA1MgkriPMV3QAxfo4BvO1HOAy4RNQdqny4"
    consumer_secret = "ep0WoearFnqDkUGHUtQP4bfypmh6wIxPOGwr364keAPWXvkySl2JD1iBZrXCMkrS"
    shortcode = "174379"
    passkey = "bfb279f9aa9bdbcf158e97ddbaea6e2c7e5d9c0a4f9a5e9b9f5b9e9f9b9e9f"

    try:
        # Get access token
        auth_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
        response = requests.get(auth_url, auth=(consumer_key, consumer_secret))
        access_token = response.json()['access_token']

        # Generate password
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        password = base64.b64encode((shortcode + passkey + timestamp).encode()).decode()

        stk_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

        headers = {
            "Authorization": f"Bearer {access_token}"
        }

        data = {
            "BusinessShortCode": shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": "200",
            "PartyA": phone,
            "PartyB": shortcode,
            "PhoneNumber": phone,
            "CallBackURL": "https://your-render-url.onrender.com/callback",
            "AccountReference": "EliteCuts",
            "TransactionDesc": "Booking Deposit"
        }

        requests.post(stk_url, json=data, headers=headers)

    except Exception as e:
        print("STK Error:", e)


# ==============================
# DARAJA CALLBACK ROUTE
# ==============================
@app.route('/callback', methods=['POST'])
def callback():

    data = request.json
    print("Callback Data:", data)

    try:
        result_code = data['Body']['stkCallback']['ResultCode']

        if result_code == 0:
            print("Payment Successful")
        else:
            print("Payment Failed")

    except Exception as e:
        print("Callback Processing Error:", e)

    return jsonify({"ResultCode": 0, "ResultDesc": "Accepted"})


# ==============================
# RUN APP
# ==============================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)