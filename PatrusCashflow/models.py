from datetime import datetime
from app import db
from flask_dance.consumer.storage.sqla import OAuthConsumerMixin
from flask_login import UserMixin
from sqlalchemy import UniqueConstraint
from werkzeug.security import generate_password_hash, check_password_hash

# User model for both Replit Auth and Local Auth
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.String, primary_key=True)
    email = db.Column(db.String, unique=True, nullable=True)
    first_name = db.Column(db.String, nullable=True)
    last_name = db.Column(db.String, nullable=True)
    profile_image_url = db.Column(db.String, nullable=True)
    
    # Local authentication fields
    password_hash = db.Column(db.String(256), nullable=True)
    is_admin = db.Column(db.Boolean, default=False)
    auth_type = db.Column(db.String(20), default='replit')  # 'replit' or 'local'
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationship with transactions
    transactions = db.relationship('Transaction', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Set password hash for local authentication"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password for local authentication"""
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)
    
    @property
    def full_name(self):
        """Get full name"""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name or self.last_name or self.email or self.id

# OAuth model for Replit Auth
class OAuth(OAuthConsumerMixin, db.Model):
    user_id = db.Column(db.String, db.ForeignKey(User.id))
    browser_session_key = db.Column(db.String, nullable=False)
    user = db.relationship(User)

    __table_args__ = (UniqueConstraint(
        'user_id',
        'browser_session_key',
        'provider',
        name='uq_user_browser_session_key_provider',
    ),)

# Transaction Categories
class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255))
    is_default = db.Column(db.Boolean, default=True)
    
    # Relationship with transactions
    transactions = db.relationship('Transaction', backref='category', lazy=True)

# Cash Flow Transactions
class Transaction(db.Model):
    __tablename__ = 'transactions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    
    # Transaction details
    description = db.Column(db.String(255), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # 'entrada' or 'saida'
    transaction_date = db.Column(db.Date, nullable=False, default=datetime.now().date())
    
    # Transportation specific fields
    vehicle_plate = db.Column(db.String(20))
    trip_number = db.Column(db.String(50))
    route = db.Column(db.String(255))
    driver_name = db.Column(db.String(100))
    
    # Additional fields
    notes = db.Column(db.Text)
    receipt_number = db.Column(db.String(100))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

# Cash Opening for daily balance tracking
class CashOpening(db.Model):
    __tablename__ = 'cash_openings'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    opening_date = db.Column(db.Date, nullable=False, default=datetime.now().date())
    opening_balance = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    closing_balance = db.Column(db.Numeric(10, 2), nullable=True)
    is_closed = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationship
    user = db.relationship('User', backref='cash_openings')
    
    def calculate_closing_balance(self):
        """Calculate closing balance based on opening balance and transactions"""
        from sqlalchemy import func
        
        # Get total entradas for this date
        entradas = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == self.user_id,
            Transaction.transaction_type == 'entrada',
            Transaction.transaction_date == self.opening_date
        ).scalar() or 0
        
        # Get total saidas for this date
        saidas = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == self.user_id,
            Transaction.transaction_type == 'saida',
            Transaction.transaction_date == self.opening_date
        ).scalar() or 0
        
        return self.opening_balance + entradas - saidas

# Initialize default categories
def init_default_categories():
    default_categories = [
        {'name': 'Combustível', 'description': 'Gastos com combustível dos veículos'},
        {'name': 'Manutenção', 'description': 'Manutenção e reparos dos veículos'},
        {'name': 'Pedágios', 'description': 'Taxas de pedágio'},
        {'name': 'Salários', 'description': 'Pagamento de motoristas e funcionários'},
        {'name': 'Fretes', 'description': 'Receita de fretes e transportes'},
        {'name': 'Seguro', 'description': 'Seguros dos veículos'},
        {'name': 'Licenciamento', 'description': 'Taxas de licenciamento e documentação'},
        {'name': 'Alimentação', 'description': 'Despesas com alimentação em viagem'},
        {'name': 'Hospedagem', 'description': 'Despesas com hospedagem'},
        {'name': 'Multas', 'description': 'Multas de trânsito'},
        {'name': 'Outros', 'description': 'Outras despesas diversas'}
    ]
    
    for cat_data in default_categories:
        existing = Category.query.filter_by(name=cat_data['name']).first()
        if not existing:
            category = Category(**cat_data)
            db.session.add(category)
    
    db.session.commit()

def init_admin_user():
    """Initialize default admin user"""
    admin_email = "admin@patrus.com"
    existing_admin = User.query.filter_by(email=admin_email).first()
    
    if not existing_admin:
        admin = User()
        admin.id = "admin_local"
        admin.email = admin_email
        admin.first_name = "Administrador"
        admin.last_name = "Sistema"
        admin.auth_type = "local"
        admin.is_admin = True
        admin.set_password("admin123")  # Default password - should be changed
        
        db.session.add(admin)
        db.session.commit()
        print("Admin user created: admin@patrus.com / admin123")
