import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify
from flask_cors import CORS
import pymysql
import json
from urllib.parse import urlparse
from datetime import datetime

load_dotenv()
DATABASE_URL = os.environ.get("MYSQL_PUBLIC_URL")
if DATABASE_URL:
    url = urlparse(DATABASE_URL)

    MYSQL_HOST = url.hostname
    MYSQL_PORT = url.port
    MYSQL_USER = url.username
    MYSQL_PASSWORD = url.password
    MYSQL_DB = url.path.lstrip("/")
else:
    MYSQL_HOST = "localhost"
    MYSQL_PORT = 3306
    MYSQL_USER = "root"
    MYSQL_PASSWORD = ""
    MYSQL_DB = "railway"

app = Flask(__name__)
CORS(app)

# Koneksi database
def get_db_connection():
    return pymysql.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB,
        port=MYSQL_PORT,
        cursorclass=pymysql.cursors.DictCursor
    )

# Helper function untuk respons
def create_response(success, message, data=None):
    return jsonify({
        'success': success,
        'message': message,
        'data': data
    })

# -------------------- ROUTES --------------------
# Register
@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return create_response(False, 'Username dan password diperlukan')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Cek apakah username sudah ada
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            conn.close()
            return create_response(False, 'Username sudah terdaftar')
        
        # Simpan user baru (password tidak di-hash sesuai permintaan)
        cursor.execute(
            "INSERT INTO users (username, password) VALUES (%s, %s)",
            (username, password)
        )
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        
        return create_response(True, 'Registrasi berhasil', {'user_id': user_id})
    
    except Exception as e:
        return create_response(False, f'Error: {str(e)}')

# Login
@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, username FROM users WHERE username = %s AND password = %s",
            (username, password)
        )
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return create_response(True, 'Login berhasil', user)
        else:
            return create_response(False, 'Username atau password salah')
    
    except Exception as e:
        return create_response(False, f'Error: {str(e)}')

# Simpan data negara
@app.route('/api/country-data', methods=['POST'])
def save_country_data():
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        
        required_fields = ['population', 'urbanization_rate', 'fuel_dependency', 
                          'income_level', 'political_stability']
        
        for field in required_fields:
            if field not in data:
                return create_response(False, f'Field {field} diperlukan')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO country_data 
            (user_id, population, urbanization_rate, fuel_dependency, 
             income_level, political_stability)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            user_id,
            data['population'],
            data['urbanization_rate'],
            data['fuel_dependency'],
            data['income_level'],
            data['political_stability']
        ))
        
        country_data_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return create_response(True, 'Data negara berhasil disimpan', 
                              {'country_data_id': country_data_id})
    
    except Exception as e:
        return create_response(False, f'Error: {str(e)}')

# Simulasi kebijakan
@app.route('/api/simulate', methods=['POST'])
def simulate_policy():
    try:
        data = request.get_json()
        
        # Validasi input
        required_fields = ['user_id', 'country_data_id', 'policy_type', 
                          'percentage_change', 'policy_target', 'time_frame']
        
        for field in required_fields:
            if field not in data:
                return create_response(False, f'Field {field} diperlukan')
        
        # Ambil data negara untuk simulasi
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM country_data WHERE id = %s
        """, (data['country_data_id'],))
        
        country_data = cursor.fetchone()
        if not country_data:
            conn.close()
            return create_response(False, 'Data negara tidak ditemukan')
        
        # Lakukan simulasi berdasarkan logika probabilistik
        simulation_result = run_simulation(country_data, data)
        
        # Simpan hasil simulasi
        cursor.execute("""
            INSERT INTO policy_simulations 
            (user_id, country_data_id, policy_type, percentage_change, 
             policy_target, time_frame, short_term_impact, long_term_impact,
             risk_probability, confidence_level)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data['user_id'],
            data['country_data_id'],
            data['policy_type'],
            data['percentage_change'],
            data['policy_target'],
            data['time_frame'],
            simulation_result['short_term_impact'],
            simulation_result['long_term_impact'],
            simulation_result['risk_probability'],
            simulation_result['confidence_level']
        ))
        
        sim_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        simulation_result['simulation_id'] = sim_id
        return create_response(True, 'Simulasi berhasil', simulation_result)
    
    except Exception as e:
        return create_response(False, f'Error: {str(e)}')

def run_simulation(country_data, policy_data):
    """
    Fungsi simulasi berdasarkan logika probabilistik sederhana
    """
    policy_type = policy_data['policy_type']
    percentage_change = float(policy_data['percentage_change'])
    fuel_dependency = country_data['fuel_dependency']
    income_level = country_data['income_level']
    political_stability = country_data['political_stability']
    
    # Inisialisasi variabel hasil
    risk_probability = 0.0
    impacts = []
    confidence = "medium"
    
    # Logika untuk setiap jenis kebijakan
    if policy_type == "Subsidi BBM":
        # Dampak berdasarkan ketergantungan BBM
        if fuel_dependency == "high":
            risk_probability += 40
            impacts.append("Tekanan fiskal meningkat signifikan")
            
            if percentage_change > 3:
                risk_probability += 20
                impacts.append("Defisit anggaran meningkat")
                
        elif fuel_dependency == "medium":
            risk_probability += 25
            impacts.append("Tekanan fiskal moderat")
            
        else:  # low
            risk_probability += 10
            impacts.append("Tekanan fiskal minimal")
        
        # Dampak jangka pendek
        short_term = [
            "Harga BBM turun",
            "Biaya transportasi berkurang",
            "Dayabeli masyarakat meningkat"
        ]
        
        # Dampak jangka panjang
        long_term = [
            "Ketergantungan BBM mungkin meningkat",
            "Anggaran subsidi membebani APBN",
            "Insentif untuk energi alternatif berkurang"
        ]
        
        confidence = "high" if fuel_dependency == "high" else "medium"
        
    elif policy_type == "Pajak":
        # Logika untuk pajak
        if percentage_change > 0:  # Peningkatan pajak
            risk_probability += 30
            impacts.append("Potensi penurunan konsumsi")
            
            if income_level in ["low", "lower-middle"]:
                risk_probability += 20
                impacts.append("Beban ekonomi kelompok rentan meningkat")
                
            short_term = [
                "Penerimaan negara meningkat",
                "Konsumsi mungkin menurun sementara"
            ]
            
            long_term = [
                "Investasi mungkin terdampak",
                "Distribusi pendapatan bisa membaik",
                "Layanan publik meningkat dengan pendanaan lebih"
            ]
            
        else:  # Penurunan pajak
            risk_probability += 15
            short_term = [
                "Dayabeli meningkat",
                "Investasi mungkin meningkat"
            ]
            
            long_term = [
                "Pertumbuhan ekonomi potensial",
                "Penerimaan negara berkurang"
            ]
        
        confidence = "medium"
        
    elif policy_type == "Bantuan Sosial":
        # Logika bantuan sosial
        risk_probability = 15
        
        if income_level in ["low", "lower-middle"]:
            impacts.append("Pengurangan kemiskinan efektif")
            risk_probability -= 5
            
        short_term = [
            "Kemiskinan berkurang",
            "Konsumsi kelompok rentan meningkat"
        ]
        
        long_term = [
            "Ketergantungan bantuan perlu diantisipasi",
            "Human capital bisa meningkat"
        ]
        
        confidence = "high"
        
    elif policy_type == "Upah Minimum":
        # Logika upah minimum
        risk_probability = 35
        
        if income_level == "low":
            risk_probability += 10
            impacts.append("Beban pengusaha kecil meningkat")
            
        short_term = [
            "Dayabeli pekerja meningkat",
            "Biaya produksi meningkat"
        ]
        
        long_term = [
            "Potensi inflasi upah",
            "Kesenjangan upah bisa berkurang",
            "PHK mungkin terjadi di sektor formal"
        ]
        
        confidence = "medium"
    
    # Adjust risk berdasarkan stabilitas politik
    if political_stability == "low":
        risk_probability += 15
        impacts.append("Risiko implementasi tinggi")
        confidence = "low"
    elif political_stability == "high":
        risk_probability -= 10
        confidence = "high"
    
    # Normalisasi probabilitas risiko (0-100)
    risk_probability = max(0, min(100, risk_probability))
    
    # Tambahkan dampak spesifik ke hasil
    if impacts:
        short_term.append("Perhatian: " + "; ".join(impacts))
    
    return {
        'short_term_impact': "; ".join(short_term),
        'long_term_impact': "; ".join(long_term),
        'risk_probability': round(risk_probability, 2),
        'confidence_level': confidence
    }

# Get history simulasi
@app.route('/api/history/<int:user_id>', methods=['GET'])
def get_history(user_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT ps.*, cd.population, cd.income_level, cd.political_stability
            FROM policy_simulations ps
            JOIN country_data cd ON ps.country_data_id = cd.id
            WHERE ps.user_id = %s
            ORDER BY ps.simulation_date DESC
        """, (user_id,))
        
        simulations = cursor.fetchall()
        conn.close()
        
        # Konversi datetime ke string
        for sim in simulations:
            if 'simulation_date' in sim and sim['simulation_date']:
                sim['simulation_date'] = sim['simulation_date'].isoformat()
        
        return create_response(True, 'History ditemukan', simulations)
    
    except Exception as e:
        return create_response(False, f'Error: {str(e)}')

# Get data negara user
@app.route('/api/country-data/user/<int:user_id>', methods=['GET'])
def get_user_country_data(user_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM country_data 
            WHERE user_id = %s 
            ORDER BY created_at DESC 
            LIMIT 1
        """, (user_id,))
        
        country_data = cursor.fetchone()
        conn.close()
        
        if country_data and 'created_at' in country_data:
            country_data['created_at'] = country_data['created_at'].isoformat()
        
        return create_response(True, 'Data ditemukan', country_data)
    
    except Exception as e:
        return create_response(False, f'Error: {str(e)}')

if __name__ == '__main__':
    app.run()