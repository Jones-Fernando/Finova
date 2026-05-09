from flask import Flask, render_template, request, redirect, url_for, jsonify, session, g
import sqlite3
from datetime import datetime
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'chave_secreta'  # Para sessões
CORS(app)  # Habilitar CORS para todas as rotas

DATABASE = 'gastos.db'

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.execute('''CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL,
            nome TEXT NOT NULL
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS despesas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            valor REAL NOT NULL,
            categoria TEXT NOT NULL,
            data DATE NOT NULL
        )''')

        # Criar usuário padrão se não existir
        usuario = db.execute('SELECT * FROM usuarios WHERE email = ?', ('admin@example.com',)).fetchone()
        if not usuario:
            hashed_senha = generate_password_hash('123456')
            db.execute('INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)',
                       ('Administrador', 'admin@example.com', hashed_senha))
            db.commit()
            usuario = db.execute('SELECT * FROM usuarios WHERE email = ?', ('admin@example.com',)).fetchone()

        # Garantir coluna usuario_id em despesas e migrar despesas antigas
        columns = [row[1] for row in db.execute('PRAGMA table_info(despesas)').fetchall()]
        if 'usuario_id' not in columns:
            db.execute('ALTER TABLE despesas ADD COLUMN usuario_id INTEGER')
            admin_id = usuario['id'] if usuario else 1
            db.execute('UPDATE despesas SET usuario_id = ? WHERE usuario_id IS NULL', (admin_id,))
        
        db.commit()

init_db()

@app.route('/')
def home():
    if 'usuario_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('password')
        
        db = get_db()
        usuario = db.execute('SELECT * FROM usuarios WHERE email = ?', (email,)).fetchone()
        
        if usuario and check_password_hash(usuario['senha'], senha):
            session['usuario_id'] = usuario['id']
            session['usuario_nome'] = usuario['nome']
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', erro='Email ou senha incorretos')
    return render_template('login.html')

@app.route('/cadastrar', methods=['GET', 'POST'])
def cadastrar():
    if request.method == 'POST':
        nome = request.form.get('name')
        email = request.form.get('email')
        senha = request.form.get('password')
        confirm_senha = request.form.get('confirm_password')
        
        if not nome or not email or not senha:
            return render_template('cadastrar.html', erro='Todos os campos são obrigatórios')
        
        if senha != confirm_senha:
            return render_template('cadastrar.html', erro='Senhas não coincidem')
        
        if len(senha) < 6:
            return render_template('cadastrar.html', erro='Senha deve ter pelo menos 6 caracteres')
        
        db = get_db()
        try:
            hashed_senha = generate_password_hash(senha)
            db.execute('INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)',
                       (nome, email, hashed_senha))
            db.commit()
            return render_template('cadastrar.html', sucesso='Conta criada com sucesso! <a href="/login">Fazer login</a>')
        except sqlite3.IntegrityError:
            return render_template('cadastrar.html', erro='Email já cadastrado')
    return render_template('cadastrar.html')

@app.route('/recuperar', methods=['GET', 'POST'])
def recuperar():
    if request.method == 'POST':
        email = request.form.get('email')
        
        if not email:
            return render_template('recuperar.html', erro='Email é obrigatório')
        
        db = get_db()
        usuario = db.execute('SELECT * FROM usuarios WHERE email = ?', (email,)).fetchone()
        
        if usuario:
            # Para demonstração, gerar nova senha (em produção, enviar por email)
            nova_senha = 'temp123'  # Senha temporária
            hashed_senha = generate_password_hash(nova_senha)
            db.execute('UPDATE usuarios SET senha = ? WHERE id = ?', (hashed_senha, usuario['id']))
            db.commit()
            return render_template('recuperar.html', mensagem=f'Senha temporária enviada para {email}. Nova senha: {nova_senha}')
        else:
            return render_template('recuperar.html', erro='Email não encontrado')
    return render_template('recuperar.html')

@app.route('/dashboard')
def dashboard():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))

    db = get_db()
    now = datetime.now()
    mes_atual = f"{now.year}-{now.month:02d}"
    total = db.execute(
        'SELECT SUM(valor) FROM despesas WHERE usuario_id = ? AND strftime("%Y-%m", data) = ?',
        (session['usuario_id'], mes_atual)
    ).fetchone()[0] or 0

    ultimas = db.execute(
        'SELECT * FROM despesas WHERE usuario_id = ? ORDER BY data DESC LIMIT 5',
        (session['usuario_id'],)
    ).fetchall()

    return render_template('dashboard.html', nome=session['usuario_nome'], total_mes=total, ultimas_despesas=ultimas)

@app.route('/adicionar_despesa', methods=['GET', 'POST'])
def adicionar_despesa():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        nome = request.form.get('nome')
        valor = request.form.get('valor')
        categoria = request.form.get('categoria')
        data_str = request.form.get('data')

        if not nome or not valor or not categoria or not data_str:
            return render_template('adicionar_despesa.html', erro='Todos os campos são obrigatórios')
        try:
            valor_float = float(valor)
        except ValueError:
            return render_template('adicionar_despesa.html', erro='Valor inválido')

        if valor_float < 0:
            return render_template('adicionar_despesa.html', erro='Valor não pode ser negativo')

        db = get_db()
        db.execute('INSERT INTO despesas (usuario_id, nome, valor, categoria, data) VALUES (?, ?, ?, ?, ?)',
                   (session['usuario_id'], nome, valor_float, categoria, data_str))
        db.commit()
        return redirect(url_for('ver_despesas'))

    return render_template('adicionar_despesa.html')

@app.route('/editar_despesa/<int:id>', methods=['GET', 'POST'])
def editar_despesa(id):
    if 'usuario_id' not in session:
        return redirect(url_for('login'))

    db = get_db()
    despesa = db.execute('SELECT * FROM despesas WHERE id = ? AND usuario_id = ?',
                         (id, session['usuario_id'])).fetchone()
    if not despesa:
        return redirect(url_for('ver_despesas'))

    if request.method == 'POST':
        nome = request.form.get('nome')
        valor = request.form.get('valor')
        categoria = request.form.get('categoria')
        data_str = request.form.get('data')

        if not nome or not valor or not categoria or not data_str:
            return render_template('editar_despesa.html', despesa=despesa, erro='Todos os campos são obrigatórios')
        try:
            valor_float = float(valor)
        except ValueError:
            return render_template('editar_despesa.html', despesa=despesa, erro='Valor inválido')

        if valor_float < 0:
            return render_template('editar_despesa.html', despesa=despesa, erro='Valor não pode ser negativo')

        db.execute('UPDATE despesas SET nome = ?, valor = ?, categoria = ?, data = ? WHERE id = ? AND usuario_id = ?',
                   (nome, valor_float, categoria, data_str, id, session['usuario_id']))
        db.commit()
        return redirect(url_for('ver_despesas'))

    return render_template('editar_despesa.html', despesa=despesa)

@app.route('/ver_despesas')
def ver_despesas():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))

    db = get_db()
    despesas = db.execute('SELECT * FROM despesas WHERE usuario_id = ? ORDER BY data DESC',
                          (session['usuario_id'],)).fetchall()
    return render_template('ver_despesas.html', despesas=despesas)

@app.route('/deletar_despesa/<int:id>', methods=['POST'])
def deletar_despesa(id):
    if 'usuario_id' not in session:
        return redirect(url_for('login'))

    db = get_db()
    db.execute('DELETE FROM despesas WHERE id = ? AND usuario_id = ?', (id, session['usuario_id']))
    db.commit()
    return redirect(url_for('ver_despesas'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# API Endpoints para Controle de Gastos

def login_required(f):
    def wrapper(*args, **kwargs):
        if 'usuario_id' not in session:
            return jsonify({'error': 'Não autorizado'}), 401
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

@app.route('/api/despesas', methods=['GET'])
@login_required
def get_despesas():
    db = get_db()
    despesas = db.execute('SELECT * FROM despesas WHERE usuario_id = ? ORDER BY data DESC', (session['usuario_id'],)).fetchall()
    return jsonify([dict(row) for row in despesas])

@app.route('/api/despesas', methods=['POST'])
@login_required
def create_despesa():
    data = request.get_json()
    nome = data.get('nome')
    valor = data.get('valor')
    categoria = data.get('categoria')
    data_str = data.get('data')
    
    if not all([nome, valor, categoria, data_str]):
        return jsonify({'error': 'Todos os campos são obrigatórios'}), 400
    
    if valor < 0:
        return jsonify({'error': 'Valor não pode ser negativo'}), 400
    
    db = get_db()
    db.execute('INSERT INTO despesas (usuario_id, nome, valor, categoria, data) VALUES (?, ?, ?, ?, ?)',
               (session['usuario_id'], nome, valor, categoria, data_str))
    db.commit()
    return jsonify({'message': 'Despesa criada com sucesso'}), 201

@app.route('/api/despesas/<int:id>', methods=['GET'])
@login_required
def get_despesa(id):
    db = get_db()
    despesa = db.execute('SELECT * FROM despesas WHERE id = ? AND usuario_id = ?', (id, session['usuario_id'])).fetchone()
    if despesa:
        return jsonify(dict(despesa))
    return jsonify({'error': 'Despesa não encontrada'}), 404

@app.route('/api/despesas/<int:id>', methods=['PUT'])
@login_required
def update_despesa(id):
    data = request.get_json()
    nome = data.get('nome')
    valor = data.get('valor')
    categoria = data.get('categoria')
    data_str = data.get('data')
    
    if not all([nome, valor, categoria, data_str]):
        return jsonify({'error': 'Todos os campos são obrigatórios'}), 400
    
    if valor < 0:
        return jsonify({'error': 'Valor não pode ser negativo'}), 400
    
    db = get_db()
    db.execute('UPDATE despesas SET nome = ?, valor = ?, categoria = ?, data = ? WHERE id = ? AND usuario_id = ?',
               (nome, valor, categoria, data_str, id, session['usuario_id']))
    db.commit()
    return jsonify({'message': 'Despesa atualizada com sucesso'})

@app.route('/api/despesas/<int:id>', methods=['DELETE'])
@login_required
def delete_despesa(id):
    db = get_db()
    db.execute('DELETE FROM despesas WHERE id = ? AND usuario_id = ?', (id, session['usuario_id']))
    db.commit()
    return jsonify({'message': 'Despesa excluída com sucesso'})

@app.route('/api/despesas/total_mes', methods=['GET'])
@login_required
def get_total_mes():
    now = datetime.now()
    mes_atual = f"{now.year}-{now.month:02d}"
    db = get_db()
    total = db.execute('SELECT SUM(valor) FROM despesas WHERE usuario_id = ? AND strftime("%Y-%m", data) = ?', 
                       (session['usuario_id'], mes_atual)).fetchone()[0]
    return jsonify({'total': total or 0})

@app.route('/api/despesas/search', methods=['GET'])
@login_required
def search_despesas():
    query = request.args.get('query', '')
    db = get_db()
    despesas = db.execute('SELECT * FROM despesas WHERE usuario_id = ? AND (nome LIKE ? OR categoria LIKE ?) ORDER BY data DESC',
                          (session['usuario_id'], f'%{query}%', f'%{query}%')).fetchall()
    return jsonify([dict(row) for row in despesas])

@app.route('/api/dashboard', methods=['GET'])
@login_required
def get_dashboard():
    db = get_db()
    
    # Total do mês
    now = datetime.now()
    mes_atual = f"{now.year}-{now.month:02d}"
    total = db.execute('SELECT SUM(valor) FROM despesas WHERE usuario_id = ? AND strftime("%Y-%m", data) = ?', 
                       (session['usuario_id'], mes_atual)).fetchone()[0] or 0
    
    # Últimas 5 despesas
    ultimas = db.execute('SELECT * FROM despesas WHERE usuario_id = ? ORDER BY data DESC LIMIT 5', 
                         (session['usuario_id'],)).fetchall()
    
    return jsonify({
        'total_mes': total,
        'ultimas_despesas': [dict(row) for row in ultimas]
    })

if __name__ == '__main__':
    app.run(debug=True)