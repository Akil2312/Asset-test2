from flask import Flask, render_template, request, session, redirect, url_for
import openpyxl
import configparser
import bcrypt

app = Flask(__name__)
app.secret_key = 'supersecretkey'

# ----------------- Read config -----------------
cfg = configparser.ConfigParser()
cfg.read('config.txt')
EXCEL_FILE = cfg.get('DEFAULT', 'EXCEL_FILE')

# ----------------- Utility functions -----------------
def load_users():
    wb = openpyxl.load_workbook(EXCEL_FILE)
    ws = wb['Users']
    users = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        users.append({'username': row[0], 'password_hash': row[1], 'role': row[2]})
    return users

def load_assets():
    wb = openpyxl.load_workbook(EXCEL_FILE)
    ws = wb['Assets']
    assets = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        assets.append({'id': row[0], 'username': row[1], 'name': row[2], 'status': row[3]})
    return assets

def update_asset_status(asset_id, status):
    wb = openpyxl.load_workbook(EXCEL_FILE)
    ws = wb['Assets']
    for row in ws.iter_rows(min_row=2):
        if str(row[0].value) == str(asset_id):
            row[3].value = status
    wb.save(EXCEL_FILE)

# ----------------- Routes -----------------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password'].encode('utf-8')
        user = next((u for u in load_users() if u['username'] == username), None)
        if user and bcrypt.checkpw(password, user['password_hash'].encode('utf-8')):
            session['user'] = user
            session['username'] = user['username']
            role = user['role'].lower()
            if role == 'approver':
                return redirect(url_for('approver'))
            elif role == 'ituser':
                return redirect(url_for('ituser'))
            else:
                return redirect(url_for('enduser'))
        return render_template('login.html', error="Invalid credentials")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ----------------- Approver -----------------
@app.route('/approver')
def approver():
    if 'user' not in session:
        return redirect('/')
    assets = [a for a in load_assets() if a['status'] == 'Pending Approval']
    return render_template('approver.html', assets=assets)

@app.route('/approver_action', methods=['POST'])
def approver_action():
    if 'user' not in session:
        return redirect('/')
    asset_id = request.form['asset_id']
    action = request.form['action']  # Approved or Rejected
    update_asset_status(asset_id, action)
    return redirect(url_for('approver'))

# ----------------- IT User (UPDATED) -----------------
@app.route('/ituser', methods=['GET', 'POST'])
def ituser():
    if 'user' not in session:
        return redirect('/')

    searched_user = None
    assets = []

    if request.method == 'POST':
        searched_user = request.form.get('username')

        all_assets = load_assets()
        assets = [a for a in all_assets if a['username'] == searched_user]

        # ----------------- QUICK UPDATE (original feature) -----------------
        if 'asset_id' in request.form and 'status' in request.form:
            asset_id = request.form['asset_id']
            status = request.form['status']
            update_asset_status(asset_id, status)

            all_assets = load_assets()
            assets = [a for a in all_assets if a['username'] == searched_user]
            return render_template("ituser.html", assets=assets, searched_user=searched_user)

        # ----------------- SAVE or SUBMIT (multi-select) -----------------
        action = request.form.get("action")
        selected_items = request.form.getlist("selected_assets")

        if action in ("save", "submit") and selected_items:
            for asset_id in selected_items:
                new_status = request.form.get(f"status_{asset_id}")

                if new_status:
                    if action == "submit":
                        update_asset_status(asset_id, "Pending Approval")
                    else:
                        update_asset_status(asset_id, new_status)

            all_assets = load_assets()
            assets = [a for a in all_assets if a['username'] == searched_user]

    return render_template("ituser.html", assets=assets, searched_user=searched_user)

# ----------------- End User -----------------
@app.route('/enduser')
def enduser():
    if 'user' not in session():
        return redirect('/')
    username = session['user']['username']
    assets = [a for a in load_assets() if a['username'] == username]
    return render_template('enduser.html', assets=assets)

# ----------------- Run App -----------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)