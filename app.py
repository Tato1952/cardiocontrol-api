from flask import Flask, request, jsonify
from supabase import create_client
from flask_cors import CORS
import statistics
import os

app = Flask(__name__)
CORS(app)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def calc_pam(s, d):
    return round((s + 2*d)/3, 1)

def classify(s, d):
    if s >= 180 or d >= 110: return "HIPERTENSIÓN GRADO 3"
    if s >= 160 or d >= 100: return "HIPERTENSIÓN GRADO 2"
    if s >= 140 or d >= 90: return "HIPERTENSIÓN GRADO 1"
    if s >= 130 or d >= 85: return "NORMAL ALTA"
    if s >= 120 or d >= 80: return "NORMAL"
    return "ÓPTIMA"

@app.route('/api/users', methods=['GET', 'POST'])
def users():
    if request.method == 'GET':
        result = supabase.table("users").select("*").order("name").execute()
        return jsonify(result.data)
    else:
        data = request.json
        result = supabase.table("users").insert({
            "name": data["name"],
            "age": data.get("age"),
            "sex": data.get("sex"),
            "phone": data.get("phone"),
            "email": data.get("email"),
            "notes": data.get("notes")
        }).execute()
        return jsonify(result.data[0]), 201

@app.route('/api/readings', methods=['GET', 'POST', 'DELETE'])
def readings():
    if request.method == 'GET':
        uid = request.args.get('user_id')
        query = supabase.table("readings").select("*").order("date", desc=True).order("time", desc=True)
        if uid:
            query = query.eq("user_id", int(uid))
        result = query.execute()
        return jsonify(result.data)
    elif request.method == 'POST':
        data = request.json
        pam = calc_pam(int(data["systolic"]), int(data["diastolic"]))
        cls = classify(int(data["systolic"]), int(data["diastolic"]))
        reading = {
            "user_id": int(data["user_id"]),
            "date": data["date"],
            "time": data["time"],
            "systolic": int(data["systolic"]),
            "diastolic": int(data["diastolic"]),
            "pulse": int(data["pulse"]) if data.get("pulse") else None,
            "pam": pam,
            "classification": cls,
            "notes": data.get("notes", "")
        }
        result = supabase.table("readings").insert(reading).execute()
        return jsonify(result.data[0]), 201
    else:
        rid = request.args.get('id')
        result = supabase.table("readings").delete().eq("id", int(rid)).execute()
        return jsonify(result.data)

@app.route('/api/medications', methods=['GET', 'POST', 'DELETE'])
def medications():
    if request.method == 'GET':
        uid = request.args.get('user_id')
        query = supabase.table("medications").select("*")
        if uid:
            query = query.eq("user_id", int(uid))
        result = query.execute()
        return jsonify(result.data)
    elif request.method == 'POST':
        data = request.json
        result = supabase.table("medications").insert({
            "user_id": int(data["user_id"]),
            "name": data["name"],
            "dose": data.get("dose"),
            "frequency": data.get("frequency")
        }).execute()
        return jsonify(result.data[0]), 201
    else:
        mid = request.args.get('id')
        result = supabase.table("medications").delete().eq("id", int(mid)).execute()
        return jsonify(result.data)

@app.route('/api/stats/<int:user_id>')
def stats(user_id):
    result = supabase.table("readings").select("systolic,diastolic,pulse,pam,classification").eq("user_id", user_id).order("date", desc=True).order("time", desc=True).execute()
    readings = result.data
    if not readings:
        return jsonify({})
    
    systolics = [r['systolic'] for r in readings]
    diastolics = [r['diastolic'] for r in readings]
    pulses = [r['pulse'] for r in readings if r.get('pulse')]
    
    return jsonify({
        "count": len(readings),
        "avg_sys": round(statistics.mean(systolics), 1),
        "avg_dia": round(statistics.mean(diastolics), 1),
        "min_sys": min(systolics),
        "max_sys": max(systolics),
        "min_dia": min(diastolics),
        "max_dia": max(diastolics),
        "avg_pulse": round(statistics.mean(pulses), 1) if pulses else None,
        "last_date": readings[0]['date'],
        "last_time": readings[0]['time'],
        "last_sys": readings[0]['systolic'],
        "last_dia": readings[0]['diastolic'],
        "last_pulse": readings[0].get('pulse'),
        "last_pam": readings[0].get('pam'),
        "last_cls": readings[0].get('classification')
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)