from flask import Flask, render_template, request, redirect, url_for
from config import Config
from models import db, User, AnalysisHistory
from flask_migrate import Migrate
import random # We need this just for our fake confidence score today
from flask import jsonify # Make sure to add this to your imports at the top!
from flask_jwt_extended import create_access_token, set_access_cookies, get_jwt_identity, jwt_required, JWTManager


app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
migrate = Migrate(app, db)
jwt = JWTManager(app)

# Basic Route for Testing
@app.route('/')
def index():
    return "The Sentiment App is Alive!"


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # We allow logging in with either username or email
        login_id = request.form.get('login_id') 
        password = request.form.get('password')

        # Check if user exists by username OR email
        user = User.query.filter((User.username == login_id) | (User.email == login_id)).first()

        # Validate user and password
        if user and user.check_password(password):
            # Create a new token for the session
            access_token = create_access_token(identity=str(user.id))
            response = redirect(url_for('analyze'))
            set_access_cookies(response, access_token)
            return response
        else:
            return "Invalid username/email or password", 401

    return render_template('login.html')


@app.route('/analyze', methods=['GET', 'POST'])
@jwt_required() # 🔒 This locks the page! Only logged-in users can enter.
def analyze():
    result = None
    
    if request.method == 'POST':
        text_input = request.form.get('text_input')
        current_user_id = get_jwt_identity() # Gets the ID of the logged-in user
        
        # --- MOCK AI LOGIC (Replace with real ML model later) ---
        # If the text contains the word "good", it's positive. Otherwise, negative.
        sentiment = "Positive" if "good" in text_input.lower() else "Negative"
        confidence = round(random.uniform(0.70, 0.99), 2) # Fake score between 70% and 99%
        
        # Save this analysis to the PostgreSQL database
        new_analysis = AnalysisHistory(
            user_id=current_user_id,
            input_text=text_input,
            sentiment_label=sentiment,
            confidence_score=confidence
        )
        db.session.add(new_analysis)
        db.session.commit()
        
        # Package the result to send to the HTML page
        result = {
            "text": text_input,
            "sentiment": sentiment,
            "confidence": int(confidence * 100)
        }

    return render_template('analyze.html', result=result)


@app.route('/history')
@jwt_required() # 🔒 Locks the page for logged-in users only
def history():
    current_user_id = get_jwt_identity()
    
    # Query the database: Get all records for this user, order by newest first
    user_history = AnalysisHistory.query.filter_by(user_id=current_user_id)\
                                        .order_by(AnalysisHistory.timestamp.desc()).all()
    
    return render_template('history.html', history=user_history)


@app.route('/profile')
@jwt_required()
def profile():
    current_user_id = get_jwt_identity()
    
    # Fetch the user's details
    user = User.query.get(current_user_id)
    
    # Calculate simple usage statistics
    total_analyses = AnalysisHistory.query.filter_by(user_id=current_user_id).count()
    
    return render_template('profile.html', user=user, total_analyses=total_analyses)

@app.route('/register', methods=['GET', 'POST'])
def register():
    # If the user clicks the "Register" button (submitting the form)
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        # 1. Check if username already exists to prevent database errors
        if User.query.filter_by(username=username).first():
            return "Username already exists", 400

        # 2. Create the new user and securely hash their password
        new_user = User(username=username, email=email)
        new_user.set_password(password)

        # 3. Save the new user to the PostgreSQL database
        db.session.add(new_user)
        db.session.commit()

        # 4. Generate a login token so they don't have to log in manually after registering
        access_token = create_access_token(identity=str(new_user.id))
        response = redirect(url_for('analyze'))
        set_access_cookies(response, access_token)
        
        return response

    # If the user is just visiting the page, show them the HTML form
    return render_template('register.html')
 
@app.route('/api/analyze', methods=['POST'])
@jwt_required()
def api_analyze():
    # 1. Get the JSON data sent from our JavaScript
    data = request.get_json()
    text_input = data.get('text')
    
    if not text_input:
        return jsonify({"error": "No text provided"}), 400

    current_user_id = get_jwt_identity()

    # 2. Mock AI Logic (Replace with your ML model later)
    sentiment = "Positive" if "good" in text_input.lower() else "Negative"
    confidence = round(random.uniform(0.70, 0.99), 2)

    # 3. Save to Database
    new_analysis = AnalysisHistory(
        user_id=current_user_id,
        input_text=text_input,
        sentiment_label=sentiment,
        confidence_score=confidence
    )
    db.session.add(new_analysis)
    db.session.commit()

    # 4. Return the data as JSON
    return jsonify({
        "sentiment": sentiment,
        "confidence": int(confidence * 100),
        "text": text_input
    }), 200



if __name__ == '__main__':
    app.run(debug=True)
   