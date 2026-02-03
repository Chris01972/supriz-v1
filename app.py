import os
import json
import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, render_template, jsonify, request, redirect, url_for
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DATA_FILE = 'data.json'

# --- GESTION DES DONNÉES (JSON) ---
def load_data():
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

# --- FONCTION D'ENVOI EMAIL (SIMULATION POUR DEMO) ---
def send_email_reward(user_email, prize_name, promo_code):
    """
    Pour la démo, on simule l'envoi.
    Pour activer le vrai envoi, il faut un compte Gmail avec 'App Password'.
    """
    print(f"------------------------------------------------")
    print(f"📧 EMAIL ENVOYÉ À : {user_email}")
    print(f"📧 SUJET : Votre gain A VOS MARQUES : {prize_name}")
    print(f"📧 CODE : {promo_code}")
    print(f"------------------------------------------------")
    # Note: Le code réel SMTP est présent mais commenté pour éviter les erreurs si pas configuré
    return True

# --- ROUTES ---

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/admin')
def admin_panel():
    """Console d'administration pour modifier les lots et voir les leads"""
    data = load_data()
    return render_template('admin.html', prizes=data['prizes'], leads=data['leads'])

@app.route('/admin/update_prizes', methods=['POST'])
def update_prizes():
    """Enregistre les modifications depuis la console"""
    new_prizes = request.json
    data = load_data()
    data['prizes'] = new_prizes
    save_data(data)
    return jsonify({"status": "success"})

@app.route('/api/config')
def get_config():
    """Envoie la configuration des lots au Frontend (JS)"""
    data = load_data()
    return jsonify(data['prizes'])

@app.route('/api/spin', methods=['POST'])
def spin_wheel():
    user_data = request.json
    email = user_data.get('email')
    prenom = user_data.get('prenom')
    age = user_data.get('age')
    
    data = load_data()
    prizes = data['prizes']

    # 1. Filtrer les lots qui ont du stock (qty > 0)
    available_prizes = [p for p in prizes if p.get('qty', 0) > 0]
    
    if not available_prizes:
        # Fallback si tout est vide (ne devrait pas arriver)
        winner = prizes[0]
    else:
        # 2. Algorithme de pondération sur les lots disponibles
        rand = random.random()
        cumulative_prob = 0.0
        winner = available_prizes[0] # Défaut
        
        # Recalculer les probas relatives car on a peut-être enlevé des lots
        total_prob = sum(p['prob'] for p in available_prizes)
        
        for prize in available_prizes:
            normalized_prob = prize['prob'] / total_prob
            cumulative_prob += normalized_prob
            if rand <= cumulative_prob:
                winner = prize
                break
    
    # 3. Décrémenter le stock
    for p in data['prizes']:
        if p['id'] == winner['id']:
            p['qty'] -= 1
            break
            
    # 4. Générer code promo
    code_promo = f"{winner['code']}-{random.randint(1000, 9999)}"
    
    # 5. Sauvegarder le Lead
    new_lead = {
        "prenom": prenom,
        "email": email,
        "age": age,
        "gain": winner['label'],
        "code": code_promo
    }
    data['leads'].append(new_lead)
    save_data(data) # Sauvegarde JSON
    
    # 6. Envoyer l'email
    send_email_reward(email, winner['label'], code_promo)

    return jsonify({
        "status": "success",
        "winning_id": winner['id'],
        "prize_name": winner['label'],
        "promo_code": code_promo,
        "remaining_qty": winner['qty']
    })

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)