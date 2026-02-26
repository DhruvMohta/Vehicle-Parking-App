from flask import Flask, render_template, request, flash, redirect, url_for, session
from flask import current_app as app
from .models import *
from functools import wraps
import random, math
from datetime import datetime

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('You need to log in first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def home():
    if 'user_id' in session:
        if session.get('is_admin'):
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('user_dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET','POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('user_dashboard'))
    if request.method =='POST':
        username= request.form.get('username')
        password= request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.password==password:
            session['user_id'] = user.id
            session['username'] = user.username
            session['name'] = user.name
            session['is_admin'] = 'admin' in [role.name for role in user.roles]
            flash('Login succesful!', 'success')
            if session['is_admin']:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid username or password!', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('user_dashboard'))
    if request.method == 'POST':
        name = request.form.get('name')
        username = request.form.get('username')
        password = request.form.get('password')
        address = request.form.get('address')
        user_exists = User.query.filter_by(username=username).first()
        if user_exists:
            flash('An account with this email already exists.', 'warning')
            return redirect(url_for('register'))
        new_user = User(name=name, username=username, password=password, address=address)
        user_role = Role.query.filter_by(name='user').first()
        if user_role:
            new_user.roles.append(user_role)
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/user_dashboard')
@login_required
def user_dashboard():
    user = User.query.get(session['user_id'])
    parking_lots = ParkingLot.query.all()
    for lot in parking_lots:
        available_spots = ParkingSpot.query.filter_by(
            lot_id=lot.id, 
            status=True
        ).count()
        lot.available_spots = available_spots
    return render_template('user_dashboard.html', user=user, parking_lots=parking_lots)

@app.route('/admin_dashboard')
@login_required
def admin_dashboard():
    if not session.get('is_admin'):
        flash('Admin access required.', 'danger')
        return redirect(url_for('user_dashboard'))
    user=User.query.get(session['user_id'])
    
    search_query = request.args.get('search', '').strip()
    search_filter = request.args.get('filter', 'prime_location')
    if search_query:
        parking_lots = ParkingLot.query.filter(
            db.or_(
                ParkingLot.prime_location_name.contains(search_query),
                ParkingLot.pin_code.contains(search_query)
            )
        ).all()
    else:
        parking_lots = ParkingLot.query.all()

    for lot in parking_lots:
        available_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status=True).count()
        occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status=False).count()
        lot.available_spots = available_spots
        lot.occupied_spots = occupied_spots
    
    return render_template('admin_dashboard.html', 
                         user=user, 
                         parking_lots=parking_lots,
                         search_query=search_query,
                         search_filter=search_filter,
                         total_lots=ParkingLot.query.count())

@app.route('/add_parking_lot', methods=['POST'])
@login_required
def add_parking_lot():
    if not session.get('is_admin'):
        flash('Admin access required.', 'danger')
        return redirect(url_for('user_dashboard'))
    prime_location_name = request.form.get('prime_location_name')
    address = request.form.get('address')
    pin_code = request.form.get('pin_code')
    price_per_hour = float(request.form.get('price_per_hour'))
    total_spots = int(request.form.get('total_spots'))
    existing_lot = ParkingLot.query.filter_by(prime_location_name=prime_location_name).first()
    if existing_lot:
        flash('A parking lot with this location name already exists.', 'warning')
        return redirect(url_for('admin_dashboard'))
    new_lot = ParkingLot(
        prime_location_name=prime_location_name,
        address=address,
        pin_code=pin_code,
        price_per_hour=price_per_hour,
        total_spots=total_spots
    )
    db.session.add(new_lot)
    db.session.commit()
    new_lot.create_spots()
    flash(f'Parking lot "{prime_location_name}" created successfully with {total_spots} spots!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/edit_lot/<int:lot_id>', methods=['GET', 'POST'])
@login_required
def edit_lot(lot_id):
    if not session.get('is_admin'):
        flash('Admin access required.', 'danger')
        return redirect(url_for('user_dashboard'))
    
    lot = ParkingLot.query.get_or_404(lot_id)
    
    if request.method == 'POST':
        old_total_spots = lot.total_spots
        new_total_spots = int(request.form.get('total_spots'))
        
        lot.prime_location_name = request.form.get('prime_location_name')
        lot.address = request.form.get('address')
        lot.pin_code = request.form.get('pin_code')
        lot.price_per_hour = float(request.form.get('price_per_hour'))

        if new_total_spots != old_total_spots:
            if new_total_spots > old_total_spots:
                max_spot_num = db.session.query(db.func.max(ParkingSpot.spot_number)).filter_by(lot_id=lot_id).scalar() or 0
                num_to_add = new_total_spots - old_total_spots
                for i in range(num_to_add):
                    new_spot = ParkingSpot(lot_id=lot_id, spot_number=max_spot_num + 1 + i, status=True)
                    db.session.add(new_spot)
                lot.total_spots = new_total_spots
                flash(f'Added {num_to_add} new parking spots.', 'info')
                
            elif new_total_spots < old_total_spots:
                highest_occupied_spot = db.session.query(db.func.max(ParkingSpot.spot_number)).filter_by(
                    lot_id=lot_id, status=False
                ).scalar() or 0
                
                if new_total_spots < highest_occupied_spot:
                    flash(f'Cannot reduce spots below spot #{highest_occupied_spot} because it is currently occupied.', 'danger')
                    return redirect(url_for('edit_lot', lot_id=lot_id))
                
                spots_with_history = db.session.query(ParkingSpot).filter(
                    ParkingSpot.lot_id == lot_id,
                    ParkingSpot.spot_number > new_total_spots,
                    ParkingSpot.id.in_(
                        db.session.query(Reservation.spot_id).distinct()
                    )
                ).count()
                
                if spots_with_history > 0:
                    flash(f'Cannot reduce spots to {new_total_spots}. {spots_with_history} spots beyond this number have reservation history and cannot be deleted.', 'danger')
                    return redirect(url_for('edit_lot', lot_id=lot_id))
                
                spots_to_remove = ParkingSpot.query.filter_by(lot_id=lot_id).filter(
                    ParkingSpot.spot_number > new_total_spots
                ).order_by(ParkingSpot.spot_number.desc()).all()
                
                for spot in spots_to_remove:
                    db.session.delete(spot)
                
                lot.total_spots = new_total_spots
                db.session.commit()
                flash(f'Removed {old_total_spots - new_total_spots} parking spots.', 'info')
        
        remaining_spots = ParkingSpot.query.filter_by(lot_id=lot_id).order_by(ParkingSpot.spot_number).all()
        for idx, spot in enumerate(remaining_spots, start=1):
            spot.spot_number = idx
        db.session.commit()
        flash('Parking lot updated successfully!', 'success')
        return redirect(url_for('edit_lot', lot_id=lot_id))
    
    
    parking_spots = ParkingSpot.query.filter_by(lot_id=lot_id).order_by(ParkingSpot.spot_number).all()
    
    occupied_reservations = {}
    for spot in parking_spots:
        if not spot.status:  
            reservation = Reservation.query.filter_by(
                spot_id=spot.id, 
                leaving_timestamp=None  
            ).first()
            if reservation:
                occupied_reservations[spot.id] = reservation
    
    return render_template('parking_lot.html', 
                         lot=lot, 
                         parking_spots=parking_spots,
                         occupied_reservations=occupied_reservations)

@app.route('/delete_lot/<int:lot_id>', methods=['POST'])
@login_required
def delete_lot(lot_id):
    if not session.get('is_admin'):
        flash('Admin access required.', 'danger')
        return redirect(url_for('user_dashboard'))
    lot = ParkingLot.query.get_or_404(lot_id)
    occupied_spots = ParkingSpot.query.filter_by(lot_id=lot_id, status=False).count()
    if occupied_spots > 0:
        flash(f'Cannot delete parking lot. {occupied_spots} spots are currently occupied.', 'danger')
        return redirect(url_for('admin_dashboard'))
    ParkingSpot.query.filter_by(lot_id=lot_id).delete()
    db.session.delete(lot)
    db.session.commit()
    flash(f'Parking lot "{lot.prime_location_name}" deleted successfully.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/delete_spot/<int:spot_id>', methods=['POST'])
@login_required
def delete_spot(spot_id):
    if not session.get('is_admin'):
        flash('Admin access required.', 'danger')
        return redirect(url_for('user_dashboard'))
    
    spot = ParkingSpot.query.get_or_404(spot_id)
    lot_id = spot.lot_id
    
    if not spot.status:  
        flash('Cannot delete occupied parking spot.', 'danger')
        return redirect(url_for('edit_lot', lot_id=lot_id))
    
    existing_reservations = Reservation.query.filter_by(spot_id=spot_id).count()
    if existing_reservations > 0:
        flash(f'Cannot delete spot #{spot.spot_number}. It has {existing_reservations} reservation(s) in history. This would break data integrity.', 'danger')
        return redirect(url_for('edit_lot', lot_id=lot_id))
    
    db.session.delete(spot)
    
    lot = ParkingLot.query.get(lot_id)
    lot.total_spots = lot.total_spots - 1
    
    db.session.commit()
    
    flash(f'Parking spot #{spot.spot_number} deleted successfully.', 'success')
    return redirect(url_for('edit_lot', lot_id=lot_id))

@app.route('/book_spot/<int:lot_id>', methods=['GET', 'POST'])
@login_required
def book_spot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)
    
    if request.method == 'POST':
        vehicle_number = request.form.get('vehicle_number')
        spot_id=request.form.get('spot_id')

        selected_spot = ParkingSpot.query.get(spot_id)
        if not selected_spot or not selected_spot.status:
            flash('Selected parking spot is no longer available.', 'danger')
            return redirect(url_for('user_dashboard'))
        
        selected_spot.status = False
        parking_timestamp = datetime.now()
        
        new_reservation = Reservation(
            user_id=session['user_id'],
            spot_id=selected_spot.id,
            lot_id=lot_id,
            vehicle_number=vehicle_number,
            parking_timestamp=parking_timestamp
        )
        
        db.session.add(new_reservation)
        db.session.commit()
        
        flash(f'Parking spot booked successfully! You have been assigned Spot #{selected_spot.spot_number} for vehicle {vehicle_number}.', 'success')
        return redirect(url_for('user_dashboard'))
    
    available_spots = ParkingSpot.query.filter_by(lot_id=lot_id, status=True).all()
    
    if not available_spots:
        flash('No parking spots available in this lot.', 'danger')
        return redirect(url_for('user_dashboard'))
    
    selected_spot = random.choice(available_spots)
    user = User.query.get(session['user_id'])
    
    return render_template('booking_spot.html', lot=lot, selected_spot=selected_spot, user=user)

@app.route('/parking_summary')
@login_required
def parking_summary():
    user_reservations = Reservation.query.filter_by(user_id=session['user_id']).order_by(
        Reservation.parking_timestamp.desc()
    ).all()
    return render_template('parking_summary.html', reservations=user_reservations)

@app.route('/release_spot/<int:reservation_id>', methods=['GET', 'POST'])
@login_required
def release_spot(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)

    if reservation.user_id != session['user_id']:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('parking_summary'))
    
    if reservation.leaving_timestamp:
        flash('This parking spot has already been released.', 'warning')
        return redirect(url_for('parking_summary'))
    
    from datetime import datetime
    current_time = datetime.now()
    duration_hours = (current_time - reservation.parking_timestamp).total_seconds() / 3600
    duration_hours_billed = math.ceil(duration_hours)
    cost = duration_hours_billed * reservation.lot.price_per_hour
    if request.method == 'POST':
        reservation.leaving_timestamp = current_time
        reservation.cost_at_exit = cost
        spot = reservation.spot
        spot.status = True
        db.session.commit()
        flash(f'Parking spot released successfully! Total cost: ₹{cost:.2f}', 'success')
        return redirect(url_for('parking_summary'))
    
    return render_template('release_spot.html', reservation=reservation, current_cost=cost,
                         duration_hours=duration_hours,
                         duration_hours_billed=duration_hours_billed,
                         current_time=current_time)

@app.route('/users')
@login_required
def users():
    if not session.get('is_admin'):
        flash('Admin access required', 'danger')
        return redirect(url_for('user_dashboard'))
    all_users=User.query.all()
    total_users=len(all_users)
    admin_count = sum(1 for user in all_users if any(role.name == 'admin' for role in user.roles))
    user_count = total_users - admin_count
    
    return render_template('Users.html', 
                         users=all_users,
                         total_users=total_users,
                         admin_count=admin_count,
                         user_count=user_count)

@app.route('/admin_summary')
@login_required
def admin_summary():
    if not session.get('is_admin'):
        flash('Admin access required.', 'danger')
        return redirect(url_for('user_dashboard'))
    
    # Basic statistics
    total_lots = ParkingLot.query.count()
    total_spots = db.session.query(db.func.sum(ParkingLot.total_spots)).scalar() or 0
    occupied_spots = ParkingSpot.query.filter_by(status=False).count()
    available_spots = total_spots - occupied_spots
    
    # Revenue data by parking lot with additional lot info
    revenue_by_lot = db.session.query(
        ParkingLot.prime_location_name,
        ParkingLot.address,
        ParkingLot.price_per_hour,
        db.func.sum(Reservation.cost_at_exit).label('total_revenue')
    ).join(Reservation).filter(
        Reservation.cost_at_exit.isnot(None)
    ).group_by(ParkingLot.id).all()
    
    # Occupancy by parking lot
    occupancy_by_lot = db.session.query(
        ParkingLot.prime_location_name,
        ParkingLot.total_spots,
        db.func.count(db.case((ParkingSpot.status == False, 1))).label('occupied_spots')
    ).outerjoin(ParkingSpot).group_by(ParkingLot.id).all()
    
    return render_template('admin_summary.html',
                         total_lots=total_lots,
                         total_spots=total_spots,
                         occupied_spots=occupied_spots,
                         available_spots=available_spots,
                         revenue_by_lot=revenue_by_lot,
                         occupancy_by_lot=occupancy_by_lot)

@app.route('/spot_details/<int:spot_id>')
@login_required
def spot_details(spot_id):
    if not session.get('is_admin'):
        flash('Admin access required.', 'danger')
        return redirect(url_for('user_dashboard'))
    
    spot = ParkingSpot.query.get_or_404(spot_id)
    lot = spot.lot
    reservation = None
    duration_hours = None  # Ensure variable is always defined
    
    # If spot is occupied, get the active reservation
    if not spot.status:
        reservation = Reservation.query.filter_by(
            spot_id=spot.id, 
            leaving_timestamp=None
        ).first()

        
        if reservation:
            from datetime import datetime
            current_time = datetime.now()
            duration_seconds = (current_time - reservation.parking_timestamp).total_seconds()
            duration_hours = duration_seconds / 3600
    
    return render_template('spot_details.html', 
                         spot=spot, 
                         lot=lot, 
                         reservation=reservation,
                         duration_hours=duration_hours)

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        new_name = request.form.get('name')
        new_username = request.form.get('username')
        new_password = request.form.get('password')
        new_address = request.form.get('address')
        
        if new_username != user.username:
            existing_user = User.query.filter_by(username=new_username).first()
            if existing_user:
                flash('This email is already registered with another account.', 'danger')
                return render_template('edit_profile.html', user=user)
        
        user.name = new_name
        user.address = new_address
        
        if not session.get('is_admin'):
            if new_username != user.username:
                existing_user = User.query.filter_by(username=new_username).first()
                if existing_user:
                    flash('This email is already registered with another account.', 'danger')
                    return render_template('edit_profile.html', user=user)
            
            user.username = new_username
            
            if new_password:
                user.password = new_password
                
            session['username'] = user.username
        session['name'] = user.name
        
        db.session.commit()
        if session.get('is_admin'):
            flash('Admin profile updated successfully! (Email and password remain protected)', 'success')
        else:
            flash('Profile updated successfully!', 'success')
        
        if session.get('is_admin'):
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('user_dashboard'))
    
    return render_template('edit_profile.html', user=user)