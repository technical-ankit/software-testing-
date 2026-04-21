from flask import Flask, render_template, request, redirect, session

app = Flask(__name__)
app.secret_key = "secret123"

# ---------------- DATABASE ----------------
users = {
    "admin": {"password":"admin123","balance":0,"transactions":[],"role":"admin","locked":False,"attempts":0,"daily_transfer":0},
    "ankit": {"password":"1234","balance":5000,"transactions":[],"role":"user","locked":False,"attempts":0,"daily_transfer":0},
    "rahul": {"password":"1234","balance":3000,"transactions":[],"role":"user","locked":False,"attempts":0,"daily_transfer":0},
    "deepak": {"password":"1234","balance":7000,"transactions":[],"role":"user","locked":False,"attempts":0,"daily_transfer":0},
    "ashwin": {"password":"1234","balance":2000,"transactions":[],"role":"user","locked":False,"attempts":0,"daily_transfer":0},
    "saketh": {"password":"1234","balance":4000,"transactions":[],"role":"user","locked":False,"attempts":0,"daily_transfer":0}
}

requests_db = []

@app.route('/')
def home():
    return redirect('/login')

# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']
        role = request.form['role']

        if u not in users:
            return "User not found!"

        user = users[u]

        if user["locked"]:
            return "Account locked!"

        if user["password"] != p:
            user["attempts"] += 1
            if user["attempts"] >= 3:
                user["locked"] = True
                return "Account locked after 3 attempts!"
            return "Invalid credentials!"

        user["attempts"] = 0
        session['user'] = u

        if role == "admin" and user["role"] == "admin":
            return redirect('/admin')
        elif role == "user" and user["role"] == "user":
            return redirect('/dashboard')
        else:
            return "Wrong role selected!"

    return render_template('login.html')

# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']

        if u in users:
            return "User exists!"

        users[u] = {"password":p,"balance":0,"transactions":[],"role":"user","locked":False,"attempts":0,"daily_transfer":0}
        return redirect('/login')

    return render_template('register.html')

# ---------------- DASHBOARD ----------------
@app.route('/dashboard', methods=['GET','POST'])
def dashboard():
    if 'user' not in session:
        return redirect('/login')

    u = session['user']
    data = users[u]

    if request.method == 'POST':
        action = request.form['action']
        amount = int(request.form['amount'])

        if amount <= 0:
            return "Invalid amount!"

        if action == 'deposit':
            data['balance'] += amount
            data['transactions'].append(f"Deposited ₹{amount}")

        elif action == 'withdraw':
            if amount > data['balance']:
                return "Insufficient balance!"
            data['balance'] -= amount
            data['transactions'].append(f"Withdrew ₹{amount}")

        elif action == 'transfer':
            r = request.form['receiver']

            if r not in users:
                return "User not found!"
            if amount > data['balance']:
                return "Insufficient balance!"
            if data["daily_transfer"] + amount > 10000:
                return "Daily limit exceeded!"

            data['balance'] -= amount
            users[r]['balance'] += amount
            data["daily_transfer"] += amount

            data['transactions'].append(f"Sent ₹{amount} to {r}")
            users[r]['transactions'].append(f"Received ₹{amount} from {u}")

    return render_template('dashboard.html', balance=data['balance'], transactions=data['transactions'])

# ---------------- REQUEST MONEY ----------------
@app.route('/request_money', methods=['POST'])
def request_money():
    sender = session['user']
    receiver = request.form['receiver']
    amount = int(request.form['amount'])

    if receiver not in users:
        return "User not found!"

    requests_db.append({"from":sender,"to":receiver,"amount":amount,"status":"pending"})
    return redirect('/dashboard')

@app.route('/requests')
def view_requests():
    user = session['user']
    user_requests = [r for r in requests_db if r["to"] == user]
    return render_template('requests.html', requests=user_requests)

@app.route('/accept/<int:i>')
def accept(i):
    r = requests_db[i]

    if r["status"] != "pending":
        return "Already processed!"

    sender = r["from"]
    receiver = r["to"]
    amount = r["amount"]

    if users[receiver]["balance"] < amount:
        return "Not enough balance!"

    users[receiver]["balance"] -= amount
    users[sender]["balance"] += amount

    users[receiver]["transactions"].append(f"Paid ₹{amount} to {sender}")
    users[sender]["transactions"].append(f"Received ₹{amount} from {receiver}")

    r["status"] = "accepted"
    return redirect('/requests')

@app.route('/reject/<int:i>')
def reject(i):
    requests_db[i]["status"] = "rejected"
    return redirect('/requests')

# ---------------- CHANGE PASSWORD ----------------
@app.route('/change_password', methods=['GET','POST'])
def change_password():
    user = users[session['user']]

    if request.method == 'POST':
        if request.form['old'] != user["password"]:
            return "Wrong old password!"
        user["password"] = request.form['new']
        return "Password updated!"

    return render_template('change_password.html')

# ---------------- PROFILE ----------------
@app.route('/profile', methods=['GET','POST'])
def profile():
    user = users[session['user']]

    if request.method == 'POST':
        user["email"] = request.form['email']
        user["phone"] = request.form['phone']
        return "Updated!"

    return render_template('profile.html')

# ---------------- DELETE ACCOUNT ----------------
@app.route('/delete')
def delete():
    u = session['user']
    users.pop(u)
    session.pop('user')
    return redirect('/login')

# ---------------- ADMIN ----------------
@app.route('/admin')
def admin():
    if users[session['user']]["role"] != "admin":
        return "Unauthorized!"
    return render_template('admin.html', users=users)

@app.route('/unlock/<u>')
def unlock(u):
    users[u]["locked"] = False
    users[u]["attempts"] = 0
    return redirect('/admin')

@app.route('/delete_user/<u>')
def delete_user(u):
    users.pop(u)
    return redirect('/admin')

# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.pop('user')
    return redirect('/login')

if __name__ == '__main__':
    app.run(debug=True)