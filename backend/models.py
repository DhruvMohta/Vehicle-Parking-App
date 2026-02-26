from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

db = SQLAlchemy()

user_role = db.Table('user_role',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('role_id', db.Integer, db.ForeignKey('roles.id'), primary_key=True)
)

class User(db.Model):
    __tablename__='users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False) #basically their email address
    password = db.Column(db.String(120), nullable=False) 
    name= db.Column(db.String(100), nullable=False)
    address=db.Column(db.String(255), nullable=True)
    created_date = db.Column(db.DateTime(timezone=True), server_default=func.now())
    roles = db.relationship('Role', secondary=user_role, backref=db.backref('users', lazy='dynamic'))

class Role(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(255))

class ParkingLot(db.Model):
    __tablename__ = 'parking_lots'
    id = db.Column(db.Integer, primary_key=True)
    prime_location_name = db.Column(db.String(100), unique=True, nullable=False)
    address = db.Column(db.String(255), nullable=False)
    pin_code = db.Column(db.String(10), nullable=False)
    price_per_hour = db.Column(db.Float, nullable=False)
    total_spots = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now())
    spots = db.relationship('ParkingSpot', backref='lot', lazy=True)

    def create_spots(self):
        for i in range(1, self.total_spots + 1):
            spot = ParkingSpot(lot_id=self.id, spot_number=i, status=True)
            db.session.add(spot)
        db.session.commit()

class ParkingSpot(db.Model):
    __tablename__ = 'parking_spots'
    id = db.Column(db.Integer, primary_key=True)
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lots.id'), nullable=False)
    spot_number = db.Column(db.Integer, nullable=False)
    status = db.Column(db.Boolean, nullable=False, default=True) # True = 'available', False = 'occupied'
    __table_args__ = (db.UniqueConstraint('lot_id', 'spot_number', name='_lot_spot_uc'),)

class Reservation(db.Model):
    __tablename__ = 'reservations'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    spot_id = db.Column(db.Integer, db.ForeignKey('parking_spots.id'), nullable=False)
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lots.id'), nullable=False)
    vehicle_number = db.Column(db.String(20), nullable=False)
    parking_timestamp = db.Column(db.DateTime(timezone=True), server_default=func.now())
    leaving_timestamp = db.Column(db.DateTime(timezone=True), nullable=True)
    cost_at_exit = db.Column(db.Float, nullable=True)
    user = db.relationship('User', backref='reservations')
    spot = db.relationship('ParkingSpot', backref='reservations')
    lot = db.relationship('ParkingLot', backref='reservations')