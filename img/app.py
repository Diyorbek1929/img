from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'sizning-maxfiy-kalitingiz-12345'  # O'zgartiring!

# Sozlamalar
UPLOAD_FOLDER = 'static/uploads'
DATA_FILE = 'products.json'
ADMIN_PASSWORD = 'admin123'  # Admin paroli
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Papkalarni yaratish
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def load_products():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_products(products):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(products, f, ensure_ascii=False, indent=2)

# HTML shablonlar
HOME_TEMPLATE = '''
<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mahsulotlar Galereyasi</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container { max-width: 1200px; margin: 0 auto; }
        .header {
            background: white;
            padding: 30px;
            border-radius: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
            margin-bottom: 30px;
            text-align: center;
        }
        h1 { color: #333; margin-bottom: 10px; font-size: 2.5em; }
        .admin-link {
            display: inline-block;
            margin-top: 15px;
            padding: 10px 25px;
            background: #667eea;
            color: white;
            text-decoration: none;
            border-radius: 25px;
            transition: all 0.3s;
        }
        .admin-link:hover { background: #5568d3; transform: translateY(-2px); }
        .gallery {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 25px;
        }
        .product-card {
            background: white;
            border-radius: 15px;
            overflow: hidden;
            box-shadow: 0 5px 20px rgba(0,0,0,0.1);
            transition: all 0.3s;
            cursor: pointer;
        }
        .product-card:hover {
            transform: translateY(-10px);
            box-shadow: 0 15px 40px rgba(0,0,0,0.2);
        }
        .product-image {
            width: 100%;
            height: 250px;
            object-fit: cover;
        }
        .product-info {
            padding: 20px;
        }
        .product-id {
            font-size: 1.2em;
            font-weight: bold;
            color: #667eea;
            margin-bottom: 10px;
        }
        .product-date {
            font-size: 0.9em;
            color: #999;
        }
        .copy-btn {
            margin-top: 10px;
            padding: 8px 15px;
            background: #f0f0f0;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            width: 100%;
            font-size: 0.9em;
            transition: all 0.3s;
        }
        .copy-btn:hover { background: #667eea; color: white; }
        .empty {
            text-align: center;
            padding: 60px;
            background: white;
            border-radius: 20px;
            color: #999;
        }
        .toast {
            position: fixed;
            bottom: 30px;
            right: 30px;
            background: #4caf50;
            color: white;
            padding: 15px 25px;
            border-radius: 10px;
            box-shadow: 0 5px 20px rgba(0,0,0,0.3);
            display: none;
            animation: slideIn 0.3s;
        }
        @keyframes slideIn {
            from { transform: translateX(400px); }
            to { transform: translateX(0); }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🖼️ Mahsulotlar Galereyasi</h1>
            <p style="color: #666; margin-top: 10px;">Jami {{ products|length }} ta mahsulot</p>
            <a href="{{ url_for('admin_login') }}" class="admin-link">🔐 Admin Panel</a>
        </div>

        {% if products %}
        <div class="gallery">
            {% for id, product in products.items() %}
            <div class="product-card" onclick="window.location.href='{{ url_for('view_product', product_id=id) }}'">
                <img src="{{ url_for('static', filename='uploads/' + product.filename) }}" 
                     alt="ID: {{ id }}" class="product-image">
                <div class="product-info">
                    <div class="product-id">ID: {{ id }}</div>
                    <div class="product-date">{{ product.date }}</div>
                    <button class="copy-btn" onclick="event.stopPropagation(); copyLink('{{ id }}')">
                        📋 Havolani nusxalash
                    </button>
                </div>
            </div>
            {% endfor %}
        </div>
        {% else %}
        <div class="empty">
            <h2>Hali mahsulotlar mavjud emas</h2>
            <p>Admin panel orqali mahsulot qo'shing</p>
        </div>
        {% endif %}
    </div>

    <div class="toast" id="toast">Havola nusxalandi! ✓</div>

    <script>
        function copyLink(id) {
            const url = window.location.origin + '/product/' + id;
            navigator.clipboard.writeText(url).then(() => {
                const toast = document.getElementById('toast');
                toast.style.display = 'block';
                setTimeout(() => { toast.style.display = 'none'; }, 2000);
            });
        }
    </script>
</body>
</html>
'''

PRODUCT_VIEW_TEMPLATE = '''
<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mahsulot ID: {{ product_id }}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            max-width: 800px;
            width: 100%;
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        h1 { font-size: 2em; margin-bottom: 10px; }
        .content { padding: 40px; text-align: center; }
        .product-image {
            max-width: 100%;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin: 20px 0;
        }
        .info {
            background: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
            margin: 20px 0;
        }
        .info p { margin: 10px 0; color: #666; }
        .buttons {
            display: flex;
            gap: 15px;
            justify-content: center;
            margin-top: 30px;
        }
        .btn {
            padding: 12px 30px;
            border: none;
            border-radius: 25px;
            font-size: 1em;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
            transition: all 0.3s;
        }
        .btn-primary {
            background: #667eea;
            color: white;
        }
        .btn-primary:hover { background: #5568d3; transform: translateY(-2px); }
        .btn-secondary {
            background: #f0f0f0;
            color: #333;
        }
        .btn-secondary:hover { background: #e0e0e0; }
        .not-found {
            text-align: center;
            padding: 60px;
        }
        .not-found h2 { color: #e74c3c; margin-bottom: 20px; }
    </style>
</head>
<body>
    <div class="container">
        {% if product %}
        <div class="header">
            <h1>📦 Mahsulot ID: {{ product_id }}</h1>
        </div>
        <div class="content">
            <img src="{{ url_for('static', filename='uploads/' + product.filename) }}" 
                 alt="ID: {{ product_id }}" class="product-image">
            <div class="info">
                <p><strong>ID:</strong> {{ product_id }}</p>
                <p><strong>Yuklangan sana:</strong> {{ product.date }}</p>
                <p><strong>Fayl nomi:</strong> {{ product.filename }}</p>
            </div>
            <div class="buttons">
                <a href="{{ url_for('home') }}" class="btn btn-primary">🏠 Bosh sahifa</a>
                <button onclick="copyUrl()" class="btn btn-secondary">📋 Havolani nusxalash</button>
            </div>
        </div>
        {% else %}
        <div class="content not-found">
            <h2>❌ Mahsulot topilmadi</h2>
            <p>ID: {{ product_id }} bo'yicha mahsulot mavjud emas</p>
            <a href="{{ url_for('home') }}" class="btn btn-primary" style="margin-top: 20px;">
                🏠 Bosh sahifaga qaytish
            </a>
        </div>
        {% endif %}
    </div>

    <script>
        function copyUrl() {
            navigator.clipboard.writeText(window.location.href).then(() => {
                alert('Havola nusxalandi! ✓');
            });
        }
    </script>
</body>
</html>
'''

ADMIN_LOGIN_TEMPLATE = '''
<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin Panel - Kirish</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .login-box {
            background: white;
            padding: 50px;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            max-width: 400px;
            width: 100%;
        }
        h1 { text-align: center; color: #333; margin-bottom: 30px; font-size: 2em; }
        .form-group { margin-bottom: 20px; }
        label {
            display: block;
            margin-bottom: 8px;
            color: #666;
            font-weight: 500;
        }
        input[type="password"] {
            width: 100%;
            padding: 12px 15px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 1em;
            transition: all 0.3s;
        }
        input[type="password"]:focus {
            outline: none;
            border-color: #667eea;
        }
        button {
            width: 100%;
            padding: 15px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 1.1em;
            cursor: pointer;
            transition: all 0.3s;
        }
        button:hover { background: #5568d3; transform: translateY(-2px); }
        .back-link {
            display: block;
            text-align: center;
            margin-top: 20px;
            color: #667eea;
            text-decoration: none;
        }
        .error {
            background: #fee;
            color: #c33;
            padding: 10px;
            border-radius: 8px;
            margin-bottom: 20px;
            text-align: center;
        }
    </style>
</head>
<body>
    <div class="login-box">
        <h1>🔐 Admin Panel</h1>
        {% if error %}
        <div class="error">{{ error }}</div>
        {% endif %}
        <form method="POST">
            <div class="form-group">
                <label for="password">Parol:</label>
                <input type="password" id="password" name="password" required autofocus>
            </div>
            <button type="submit">Kirish</button>
        </form>
        <a href="{{ url_for('home') }}" class="back-link">← Bosh sahifaga qaytish</a>
    </div>
</body>
</html>
'''

ADMIN_PANEL_TEMPLATE = '''
<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin Panel</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container { max-width: 1200px; margin: 0 auto; }
        .header {
            background: white;
            padding: 30px;
            border-radius: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
            margin-bottom: 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        h1 { color: #333; font-size: 2em; }
        .logout-btn {
            padding: 10px 25px;
            background: #e74c3c;
            color: white;
            text-decoration: none;
            border-radius: 25px;
            transition: all 0.3s;
        }
        .logout-btn:hover { background: #c0392b; }
        .upload-section {
            background: white;
            padding: 40px;
            border-radius: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
            margin-bottom: 30px;
        }
        .form-group { margin-bottom: 25px; }
        label {
            display: block;
            margin-bottom: 10px;
            color: #333;
            font-weight: 600;
        }
        input[type="text"], input[type="file"] {
            width: 100%;
            padding: 12px 15px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 1em;
        }
        input:focus {
            outline: none;
            border-color: #667eea;
        }
        .submit-btn {
            width: 100%;
            padding: 15px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 1.1em;
            cursor: pointer;
            transition: all 0.3s;
        }
        .submit-btn:hover { background: #5568d3; }
        .success, .error {
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            text-align: center;
        }
        .success { background: #d4edda; color: #155724; }
        .error { background: #f8d7da; color: #721c24; }
        .products-list {
            background: white;
            padding: 40px;
            border-radius: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
        }
        .product-item {
            display: flex;
            align-items: center;
            padding: 20px;
            border: 2px solid #f0f0f0;
            border-radius: 15px;
            margin-bottom: 15px;
            transition: all 0.3s;
        }
        .product-item:hover { border-color: #667eea; }
        .product-thumb {
            width: 100px;
            height: 100px;
            object-fit: cover;
            border-radius: 10px;
            margin-right: 20px;
        }
        .product-details { flex: 1; }
        .product-id {
            font-size: 1.3em;
            font-weight: bold;
            color: #667eea;
            margin-bottom: 5px;
        }
        .delete-btn {
            padding: 10px 20px;
            background: #e74c3c;
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s;
        }
        .delete-btn:hover { background: #c0392b; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>⚙️ Admin Panel</h1>
            <a href="{{ url_for('admin_logout') }}" class="logout-btn">Chiqish</a>
        </div>

        <div class="upload-section">
            <h2 style="margin-bottom: 25px;">📤 Yangi mahsulot qo'shish</h2>
            {% if message %}
            <div class="{{ message_type }}">{{ message }}</div>
            {% endif %}
            <form method="POST" enctype="multipart/form-data">
                <div class="form-group">
                    <label for="product_id">Mahsulot ID:</label>
                    <input type="text" id="product_id" name="product_id" 
                           placeholder="Masalan: 12345" required>
                </div>
                <div class="form-group">
                    <label for="image">Rasm yuklash:</label>
                    <input type="file" id="image" name="image" 
                           accept="image/*" required>
                </div>
                <button type="submit" class="submit-btn">Mahsulotni yuklash</button>
            </form>
        </div>

        <div class="products-list">
            <h2 style="margin-bottom: 25px;">📦 Mavjud mahsulotlar ({{ products|length }})</h2>
            {% if products %}
                {% for id, product in products.items() %}
                <div class="product-item">
                    <img src="{{ url_for('static', filename='uploads/' + product.filename) }}" 
                         alt="ID: {{ id }}" class="product-thumb">
                    <div class="product-details">
                        <div class="product-id">ID: {{ id }}</div>
                        <div style="color: #999;">{{ product.date }}</div>
                        <div style="color: #666; margin-top: 5px;">{{ product.filename }}</div>
                    </div>
                    <form method="POST" action="{{ url_for('delete_product', product_id=id) }}" 
                          onsubmit="return confirm('Rostdan ham o\'chirmoqchimisiz?');">
                        <button type="submit" class="delete-btn">🗑️ O'chirish</button>
                    </form>
                </div>
                {% endfor %}
            {% else %}
                <p style="text-align: center; color: #999;">Hali mahsulotlar mavjud emas</p>
            {% endif %}
        </div>
    </div>
</body>
</html>
'''

@app.route('/')
def home():
    products = load_products()
    return render_template_string(HOME_TEMPLATE, products=products)

@app.route('/product/<product_id>')
def view_product(product_id):
    products = load_products()
    product = products.get(product_id)
    return render_template_string(PRODUCT_VIEW_TEMPLATE, 
                                 product=product, 
                                 product_id=product_id)

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        password = request.form.get('password')
        if password == ADMIN_PASSWORD:
            session['admin'] = True
            return redirect(url_for('admin_panel'))
        return render_template_string(ADMIN_LOGIN_TEMPLATE, 
                                     error='Noto\'g\'ri parol!')
    return render_template_string(ADMIN_LOGIN_TEMPLATE)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('home'))

@app.route('/admin', methods=['GET', 'POST'])
def admin_panel():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    message = None
    message_type = None
    
    if request.method == 'POST':
        product_id = request.form.get('product_id', '').strip()
        image = request.files.get('image')
        
        if not product_id or not image:
            message = 'ID va rasmni kiriting!'
            message_type = 'error'
        elif not allowed_file(image.filename):
            message = 'Faqat rasm fayllarini yuklang!'
            message_type = 'error'
        else:
            products = load_products()
            
            # Fayl nomini xavfsiz qilish
            filename = secure_filename(image.filename)
            ext = filename.rsplit('.', 1)[1].lower()
            new_filename = f"{product_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
            
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], new_filename)
            image.save(filepath)
            
            products[product_id] = {
                'filename': new_filename,
                'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            save_products(products)
            message = f'Mahsulot ID: {product_id} muvaffaqiyatli yuklandi!'
            message_type = 'success'
    
    products = load_products()
    return render_template_string(ADMIN_PANEL_TEMPLATE, 
                                 products=products,
                                 message=message,
                                 message_type=message_type)

@app.route('/admin/delete/<product_id>', methods=['POST'])
def delete_product(product_id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    products = load_products()
    if product_id in products:
        # Faylni o'chirish
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], 
                               products[product_id]['filename'])
        if os.path.exists(filepath):
            os.remove(filepath)
        
        del products[product_id]
        save_products(products)
    
    return redirect(url_for('admin_panel'))

# API endpoint - boshqa kodda ishlatish uchun
@app.route('/api/product/<product_id>')
def api_get_product(product_id):
    products = load_products()
    product = products.get(product_id)
    
    if product:
        return jsonify({
            'success': True,
            'id': product_id,
            'image_url': url_for('static', filename='uploads/' + product['filename'], _external=True),
            'date': product['date']
        })
    return jsonify({'success': False, 'error': 'Mahsulot topilmadi'}), 404

if __name__ == '__main__':
    print("🚀 Server ishga tushdi!")
    print("📍 Sayt: http://127.0.0.1:5000")
    print("🔐 Admin: http://127.0.0.1:5000/admin/login")
    print("🔑 Parol: admin123")
    print("\n⏹️  To'xtatish uchun: Ctrl+C\n")
    app.run(debug=True, host='0.0.0.0', port=5000)