from flask import Flask, g
from backend.models import * 
app = None

def init_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = '123456789987654321'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vehicle_parking_app.db'
    app.debug = True    
    db.init_app(app)
    
    with app.app_context():    
        from backend import controllers
        db.create_all() 
        
        admin_role=Role.query.filter_by(name='admin').first()
        user_role=Role.query.filter_by(name='user').first()

        if not admin_role:
            admin_role = Role(name='admin', description='Administrator Namaste')
            db.session.add(admin_role)
        if not user_role:
            user_role = Role(name='user', description='Namaste User')
            db.session.add(user_role)

        admin_user = User.query.filter_by(username='admin@parkaro.com').first()
        if not admin_user:
            admin_user = User(
                name='Administrator',
                username='admin@parkaro.com',
                password='admin',
                address='System Admin'
            )
            admin_user.roles.append(admin_role)
            db.session.add(admin_user)
        db.session.commit()

    print('Park Karo ab! Admin: admin@parkaro.com Password: admin')
    return app

app = init_app()


if __name__ == '__main__':
    app.run(debug=True)