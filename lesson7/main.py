from flask import Flask, render_template, render_template_string, request
import requests
import json
import os

app = Flask(__name__)
PHP_API_URL = "https://justconsole.tech/python/api.php?table=users"
data_file = 'data.json'

def load_users():
    if not os.path.exists(data_file):
        return []
    with open(data_file, 'r', encoding='utf-8') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_users(users):
    with open(data_file, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

users = load_users()

def get_user(email, password):
    for user in users:
        if user.get('email') == email and user.get('password') == password:
            return user
    return None

def create_new_user(fullname, email, password):
    # простий захист від дублікатів
    for u in users:
        if u.get('email') == email:
            return None  # уже існує
    new_id = str(len(users) + 1)
    user = {'id': new_id, 'username': fullname, 'email': email, 'password': password}
    users.append(user)
    save_users(users)
    return user

@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        user = get_user(email, password)
        if user:
            return render_template('user.html', fullname=user.get('username'))
        return render_template('index.html', error='Неправильний логін або пароль')
    return render_template('index.html')

@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'POST':
        fullname = request.form.get('fullname', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        if not fullname or not email or not password:
            return render_template('submit.html', error='Всі поля обовʼязкові')
        created = create_new_user(fullname, email, password)
        if not created:
            return render_template('submit.html', error='Користувач з таким email вже існує')
        return render_template('user.html', fullname=fullname)
    return render_template('submit.html')

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Паролі користувачів</title>
</head>
<body>
<h1>Паролі користувачів (masked)</h1>
{% for user in users %}
<p><strong>ім'я користувача:</strong> {{ user.username }} |
   <strong>пароль:</strong> {{ user.password }}</p>
{% endfor %}
</body>
</html>
"""

@app.route('/password', methods=['GET'])
def get_users():
    try:
        resp = requests.get(PHP_API_URL, timeout=5)
        resp.raise_for_status()
        remote_users = resp.json()
        # маскування паролів: залишаємо перші 2 символи, решта як зірочки
        for u in remote_users:
            p = u.get('password', '')
            if len(p) <= 2:
                u['password'] = '*' * len(p)
            else:
                u['password'] = p[:2] + '*' * (len(p)-2)
        return render_template_string(HTML_TEMPLATE, users=remote_users)
    except requests.RequestException as e:
        return f"<p>Помилка при підключенні до сервера: {e}</p>"

if __name__ == '__main__':
    app.run(debug=True, port=5001)
