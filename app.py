import os
import secrets
import datetime
from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory, flash, abort
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Configurações
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', secrets.token_hex(16))
app.config['PORTAL_PASSWORD'] = os.getenv('PORTAL_PASSWORD', 'SMS98')
app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = int(float(os.getenv('MAX_CONTENT_LENGTH_MB', '200')) * 1024 * 1024)

# Extensões permitidas
ALLOWED_EXTENSIONS = set((os.getenv('ALLOWED_EXTENSIONS', 'pdf,xls,xlsx,csv,doc,docx,ppt,pptx,txt,png,jpg,jpeg')).split(','))

# Cria pasta de uploads
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def require_login(func):
    from functools import wraps
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('login'))
        return func(*args, **kwargs)
    return wrapper


@app.route('/', methods=['GET'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        password = request.form.get('password', '')
        if password == app.config['PORTAL_PASSWORD']:
            session.clear()
            session['logged_in'] = True
            # token simples anti-CSRF para ações POST
            session['csrf_token'] = secrets.token_urlsafe(16)
            return redirect(url_for('dashboard'))
        else:
            flash('Senha incorreta.', 'error')
    return render_template('login.html')


@app.route('/logout')
@require_login
def logout():
    session.clear()
    flash('Sessão encerrada.', 'success')
    return redirect(url_for('login'))


@app.route('/dashboard')
@require_login
def dashboard():
    files = []
    for name in os.listdir(app.config['UPLOAD_FOLDER']):
        path = os.path.join(app.config['UPLOAD_FOLDER'], name)
        if os.path.isfile(path):
            stat = os.stat(path)
            files.append({
                'name': name,
                'size': stat.st_size,
                'mtime': datetime.datetime.fromtimestamp(stat.st_mtime)
            })
    # Ordena por data desc
    files.sort(key=lambda f: f['mtime'], reverse=True)
    return render_template('dashboard.html', files=files, csrf_token=session.get('csrf_token'))


@app.post('/upload')
@require_login
def upload():
    token = request.form.get('csrf_token')
    if token != session.get('csrf_token'):
        abort(403)

    if 'file' not in request.files:
        flash('Nenhum arquivo selecionado.', 'error')
        return redirect(url_for('dashboard'))

    f = request.files['file']
    if f.filename == '':
        flash('Nenhum arquivo selecionado.', 'error')
        return redirect(url_for('dashboard'))

    if not allowed_file(f.filename):
        flash('Tipo de arquivo não permitido.', 'error')
        return redirect(url_for('dashboard'))

    filename = secure_filename(f.filename)
    # Evita colisão: prefixo com timestamp
    ts = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    final_name = f"{ts}__{filename}"
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], final_name)
    f.save(save_path)

    flash('Upload concluído.', 'success')
    return redirect(url_for('dashboard'))


@app.post('/delete/<path:filename>')
@require_login
def delete_file(filename):
    token = request.form.get('csrf_token')
    if token != session.get('csrf_token'):
        abort(403)

    safe_name = os.path.basename(filename)  # impede travessia de diretório
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_name)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        os.remove(file_path)
        flash('Arquivo removido.', 'success')
    else:
        flash('Arquivo não encontrado.', 'error')
    return redirect(url_for('dashboard'))


@app.get('/download/<path:filename>')
@require_login
def download(filename):
    safe_name = os.path.basename(filename)
    return send_from_directory(app.config['UPLOAD_FOLDER'], safe_name, as_attachment=True)


# Healthcheck simples
@app.get('/health')
def health():
    return {'status': 'ok'}


if __name__ == '__main__':
    # Para uso local: python app.py
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 5000)), debug=False)
