from flask import render_template, request, redirect, url_for, flash, session, send_file
from flask_login import current_user, login_user, logout_user
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import func, and_, extract
from functools import wraps
import uuid
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from app import app, db
from models import Transaction, Category, User, CashOpening, init_default_categories
from replit_auth import require_login, make_replit_blueprint

# Register Replit Auth blueprint
app.register_blueprint(make_replit_blueprint(), url_prefix="/auth")

# Make session permanent
@app.before_request
def make_session_permanent():
    session.permanent = True

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/dashboard')
@require_login
def dashboard():
    # Initialize default categories if needed
    with app.app_context():
        init_default_categories()
    
    user_id = current_user.id
    
    # Calculate summary statistics
    today = date.today()
    current_month = today.month
    current_year = today.year
    
    # Total balance
    entradas = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == 'entrada'
    ).scalar() or Decimal('0')
    
    saidas = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == 'saida'
    ).scalar() or Decimal('0')
    
    saldo_total = entradas - saidas
    
    # Monthly statistics
    entradas_mes = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == 'entrada',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).scalar() or Decimal('0')
    
    saidas_mes = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == 'saida',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).scalar() or Decimal('0')
    
    # Recent transactions
    recent_transactions = Transaction.query.filter_by(user_id=user_id)\
        .order_by(Transaction.created_at.desc()).limit(5).all()
    
    # Top categories this month
    top_categories = db.session.query(
        Category.name,
        func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == 'saida',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).group_by(Category.name).order_by(func.sum(Transaction.amount).desc()).limit(5).all()
    
    return render_template('dashboard.html',
                         saldo_total=saldo_total,
                         entradas=entradas,
                         saidas=saidas,
                         entradas_mes=entradas_mes,
                         saidas_mes=saidas_mes,
                         recent_transactions=recent_transactions,
                         top_categories=top_categories)

@app.route('/transactions')
@require_login
def transactions():
    user_id = current_user.id
    
    # Get filter parameters
    category_filter = request.args.get('category', '')
    type_filter = request.args.get('type', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    page = request.args.get('page', 1, type=int)
    
    # Build query
    query = Transaction.query.filter_by(user_id=user_id)
    
    if category_filter:
        query = query.filter(Transaction.category_id == category_filter)
    
    if type_filter:
        query = query.filter(Transaction.transaction_type == type_filter)
    
    if date_from:
        query = query.filter(Transaction.transaction_date >= datetime.strptime(date_from, '%Y-%m-%d').date())
    
    if date_to:
        query = query.filter(Transaction.transaction_date <= datetime.strptime(date_to, '%Y-%m-%d').date())
    
    # Paginate results
    transactions_pagination = query.order_by(Transaction.transaction_date.desc())\
        .paginate(page=page, per_page=20, error_out=False)
    
    # Get categories for filter dropdown
    categories = Category.query.all()
    
    return render_template('transactions.html',
                         transactions=transactions_pagination.items,
                         pagination=transactions_pagination,
                         categories=categories,
                         current_filters={
                             'category': category_filter,
                             'type': type_filter,
                             'date_from': date_from,
                             'date_to': date_to
                         })

@app.route('/transactions/add', methods=['GET', 'POST'])
@require_login
def add_transaction():
    if request.method == 'POST':
        try:
            transaction = Transaction()
            transaction.user_id = current_user.id
            transaction.category_id = request.form['category_id']
            transaction.description = request.form['description']
            transaction.amount = Decimal(request.form['amount'])
            transaction.transaction_type = request.form['transaction_type']
            transaction.transaction_date = datetime.strptime(request.form['transaction_date'], '%Y-%m-%d').date()
            transaction.vehicle_plate = request.form.get('vehicle_plate', '')
            transaction.trip_number = request.form.get('trip_number', '')
            transaction.route = request.form.get('route', '')
            transaction.driver_name = request.form.get('driver_name', '')
            transaction.notes = request.form.get('notes', '')
            transaction.receipt_number = request.form.get('receipt_number', '')
            
            db.session.add(transaction)
            db.session.commit()
            
            flash('Transação adicionada com sucesso!', 'success')
            return redirect(url_for('transactions'))
            
        except Exception as e:
            flash(f'Erro ao adicionar transação: {str(e)}', 'error')
    
    categories = Category.query.all()
    return render_template('add_transaction.html', categories=categories)

@app.route('/transactions/edit/<int:transaction_id>', methods=['GET', 'POST'])
@require_login
def edit_transaction(transaction_id):
    transaction = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        try:
            transaction.category_id = request.form['category_id']
            transaction.description = request.form['description']
            transaction.amount = Decimal(request.form['amount'])
            transaction.transaction_type = request.form['transaction_type']
            transaction.transaction_date = datetime.strptime(request.form['transaction_date'], '%Y-%m-%d').date()
            transaction.vehicle_plate = request.form.get('vehicle_plate', '')
            transaction.trip_number = request.form.get('trip_number', '')
            transaction.route = request.form.get('route', '')
            transaction.driver_name = request.form.get('driver_name', '')
            transaction.notes = request.form.get('notes', '')
            transaction.receipt_number = request.form.get('receipt_number', '')
            transaction.updated_at = datetime.now()
            
            db.session.commit()
            flash('Transação atualizada com sucesso!', 'success')
            return redirect(url_for('transactions'))
            
        except Exception as e:
            flash(f'Erro ao atualizar transação: {str(e)}', 'error')
    
    categories = Category.query.all()
    return render_template('edit_transaction.html', transaction=transaction, categories=categories)

@app.route('/transactions/delete/<int:transaction_id>', methods=['POST'])
@require_login
def delete_transaction(transaction_id):
    transaction = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first_or_404()
    
    try:
        db.session.delete(transaction)
        db.session.commit()
        flash('Transação excluída com sucesso!', 'success')
    except Exception as e:
        flash(f'Erro ao excluir transação: {str(e)}', 'error')
    
    return redirect(url_for('transactions'))

@app.route('/reports')
@require_login
def reports():
    user_id = current_user.id
    
    # Monthly report for current year
    current_year = date.today().year
    monthly_data = []
    
    for month in range(1, 13):
        entradas = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == 'entrada',
            extract('month', Transaction.transaction_date) == month,
            extract('year', Transaction.transaction_date) == current_year
        ).scalar() or Decimal('0')
        
        saidas = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == 'saida',
            extract('month', Transaction.transaction_date) == month,
            extract('year', Transaction.transaction_date) == current_year
        ).scalar() or Decimal('0')
        
        monthly_data.append({
            'month': month,
            'month_name': [
                '', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
                'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'
            ][month],
            'entradas': entradas,
            'saidas': saidas,
            'saldo': entradas - saidas
        })
    
    # Category summary
    category_summary = db.session.query(
        Category.name,
        func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.user_id == user_id,
        extract('year', Transaction.transaction_date) == current_year
    ).group_by(Category.name, Transaction.transaction_type).all()
    
    return render_template('reports.html',
                         monthly_data=monthly_data,
                         category_summary=category_summary,
                         current_year=current_year)

# Admin decorators and functions
def require_admin(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Acesso negado. Esta área é restrita para administradores.', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# Local user login (for both admin and regular users)
@app.route('/login', methods=['GET', 'POST'])
def local_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email, auth_type='local').first()
        
        if user and user.check_password(password) and user.is_active:
            login_user(user)
            flash('Login realizado com sucesso!', 'success')
            
            # Redirect admin users to admin dashboard, regular users to main dashboard
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('dashboard'))
        else:
            flash('Email ou senha incorretos.', 'error')
    
    return render_template('local_login.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email, auth_type='local').first()
        
        if user and user.check_password(password) and user.is_active:
            login_user(user)
            flash('Login realizado com sucesso!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Email ou senha incorretos.', 'error')
    
    return render_template('admin/login.html')

@app.route('/logout')
def user_logout():
    logout_user()
    flash('Logout realizado com sucesso!', 'success')
    return redirect(url_for('index'))

@app.route('/admin/logout')
def admin_logout():
    logout_user()
    flash('Logout realizado com sucesso!', 'success')
    return redirect(url_for('index'))

@app.route('/admin')
@app.route('/admin/dashboard')
@require_admin
def admin_dashboard():
    # Admin statistics
    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    total_transactions = Transaction.query.count()
    total_categories = Category.query.count()
    
    # Recent users
    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    
    # Recent transactions from all users
    recent_transactions = Transaction.query.order_by(Transaction.created_at.desc()).limit(10).all()
    
    return render_template('admin/dashboard.html',
                         total_users=total_users,
                         active_users=active_users,
                         total_transactions=total_transactions,
                         total_categories=total_categories,
                         recent_users=recent_users,
                         recent_transactions=recent_transactions)

@app.route('/admin/users')
@require_admin
def admin_users():
    page = request.args.get('page', 1, type=int)
    users = User.query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False)
    
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/add', methods=['GET', 'POST'])
@require_admin
def admin_add_user():
    if request.method == 'POST':
        try:
            # Check if email already exists
            existing_user = User.query.filter_by(email=request.form['email']).first()
            if existing_user:
                flash('Este email já está em uso.', 'error')
                return render_template('admin/add_user.html')
            
            user = User()
            user.id = str(uuid.uuid4())
            user.email = request.form['email']
            user.first_name = request.form['first_name']
            user.last_name = request.form['last_name']
            user.auth_type = 'local'
            user.is_admin = request.form.get('is_admin') == 'on'
            user.set_password(request.form['password'])
            
            db.session.add(user)
            db.session.commit()
            
            flash('Usuário criado com sucesso!', 'success')
            return redirect(url_for('admin_users'))
            
        except Exception as e:
            flash(f'Erro ao criar usuário: {str(e)}', 'error')
    
    return render_template('admin/add_user.html')

@app.route('/admin/users/<user_id>/toggle')
@require_admin
def admin_toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('Você não pode desativar sua própria conta.', 'error')
    else:
        user.is_active = not user.is_active
        db.session.commit()
        status = 'ativado' if user.is_active else 'desativado'
        flash(f'Usuário {status} com sucesso!', 'success')
    
    return redirect(url_for('admin_users'))

# Cash Opening Routes
@app.route('/cash-opening')
@require_login
def cash_opening_list():
    user_id = current_user.id
    page = request.args.get('page', 1, type=int)
    
    openings = CashOpening.query.filter_by(user_id=user_id)\
        .order_by(CashOpening.opening_date.desc())\
        .paginate(page=page, per_page=10, error_out=False)
    
    # Check if today has an opening
    today = date.today()
    today_opening = CashOpening.query.filter_by(
        user_id=user_id, 
        opening_date=today
    ).first()
    
    return render_template('cash_opening/list.html', 
                         openings=openings, 
                         today_opening=today_opening)

@app.route('/cash-opening/add', methods=['GET', 'POST'])
@require_login
def add_cash_opening():
    if request.method == 'POST':
        try:
            opening_date = datetime.strptime(request.form['opening_date'], '%Y-%m-%d').date()
            
            # Check if opening already exists for this date
            existing = CashOpening.query.filter_by(
                user_id=current_user.id,
                opening_date=opening_date
            ).first()
            
            if existing:
                flash('Já existe uma abertura de caixa para esta data.', 'error')
                return render_template('cash_opening/add.html')
            
            opening = CashOpening()
            opening.user_id = current_user.id
            opening.opening_date = opening_date
            opening.opening_balance = Decimal(request.form['opening_balance'])
            opening.notes = request.form.get('notes', '')
            
            db.session.add(opening)
            db.session.commit()
            
            flash('Abertura de caixa registrada com sucesso!', 'success')
            return redirect(url_for('cash_opening_list'))
            
        except Exception as e:
            flash(f'Erro ao registrar abertura: {str(e)}', 'error')
    
    return render_template('cash_opening/add.html')

@app.route('/cash-opening/<int:opening_id>/close', methods=['POST'])
@require_login
def close_cash_opening(opening_id):
    opening = CashOpening.query.filter_by(
        id=opening_id, 
        user_id=current_user.id
    ).first_or_404()
    
    if opening.is_closed:
        flash('Este caixa já foi fechado.', 'error')
    else:
        opening.closing_balance = opening.calculate_closing_balance()
        opening.is_closed = True
        db.session.commit()
        flash('Caixa fechado com sucesso!', 'success')
    
    return redirect(url_for('cash_opening_list'))

# Export Routes
@app.route('/export/transactions')
@require_login
def export_transactions():
    user_id = current_user.id
    
    # Get filter parameters
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    # Build query
    query = Transaction.query.filter_by(user_id=user_id)
    
    if date_from:
        query = query.filter(Transaction.transaction_date >= datetime.strptime(date_from, '%Y-%m-%d').date())
    
    if date_to:
        query = query.filter(Transaction.transaction_date <= datetime.strptime(date_to, '%Y-%m-%d').date())
    
    transactions = query.order_by(Transaction.transaction_date.desc()).all()
    
    # Create Excel file
    wb = Workbook()
    ws = wb.active
    ws.title = "Transações"
    
    # Headers
    headers = ['Data', 'Descrição', 'Categoria', 'Tipo', 'Valor', 'Placa Veículo', 
               'Número Viagem', 'Rota', 'Motorista', 'Recibo', 'Observações']
    
    # Style headers
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    
    # Data rows
    for row, transaction in enumerate(transactions, 2):
        ws.cell(row=row, column=1, value=transaction.transaction_date.strftime('%d/%m/%Y'))
        ws.cell(row=row, column=2, value=transaction.description)
        ws.cell(row=row, column=3, value=transaction.category.name)
        ws.cell(row=row, column=4, value=transaction.transaction_type.title())
        ws.cell(row=row, column=5, value=float(transaction.amount))
        ws.cell(row=row, column=6, value=transaction.vehicle_plate or '')
        ws.cell(row=row, column=7, value=transaction.trip_number or '')
        ws.cell(row=row, column=8, value=transaction.route or '')
        ws.cell(row=row, column=9, value=transaction.driver_name or '')
        ws.cell(row=row, column=10, value=transaction.receipt_number or '')
        ws.cell(row=row, column=11, value=transaction.notes or '')
    
    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Save to BytesIO
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    filename = f"transacoes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename
    )
