import sqlite3
import xmlrpc.client
from fastapi import FastAPI, File, UploadFile, HTTPException, Body
import uvicorn
from datetime import datetime
import os
import shutil

# استيراد المحرك الخاص بكِ (تأكدي أن الملف في نفس المجلد)
try:
    from ai_diagnostic_engine import AiDiagnosticEngine
except ImportError:
    print("❌ Error: ai_diagnostic_engine.py not found!")

app = FastAPI(title="SonoPort AI - Central API Bridge")

# --- 1. إعدادات الاتصال والذكاء الاصطناعي ---
engine = AiDiagnosticEngine()

ODOO_URL = "http://localhost:8069"
DB = "SonoPort_DB"
USER = "meriemabbasinformatique@gmail.com"
PASS = "SonoPort2026"

def init_db():
    """تهيئة قاعدة البيانات المحلية للأرشفة"""
    conn = sqlite3.connect('sonoport_data.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS diagnostics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            machine_id TEXT,
            result TEXT,
            confidence REAL
        )
    ''')
    conn.commit()
    conn.close()

@app.on_event("startup")
async def startup_event():
    init_db()
    if os.path.exists("training_data_live"):
        engine.load_and_train("training_data_live")
        print("🚀 [SYSTEM] AI Engine Trained & Ready.")
    else:
        print("⚠️ [SYSTEM] Training folder not found. Engine running on defaults.")

# --- Endpoints ---

@app.get("/latest_status")
async def get_latest_status():
    """يجلب التنبيه الحالي لتطبيق الأندرويد"""
    try:
        common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common', allow_none=True)
        uid = common.authenticate(DB, USER, PASS, {})
        models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object', allow_none=True)

        tasks = models.execute_kw(DB, uid, PASS, 'maintenance.request', 'search_read',
            [[['archive', '=', False], ['kanban_state', '!=', 'done']]],
            {'fields': ['name', 'create_date'], 'limit': 1, 'order': 'id desc'})

        if tasks:
            raw_name = tasks[0]['name'].replace("🚨 AI ALERT: ", "").replace("⚠️ AI Alert: ", "")
            return {"result": raw_name, "timestamp": tasks[0]['create_date']}
        
        return {"result": "Normal", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    except Exception as e:
        print(f"❌ [ODOO ERROR]: {e}")
        return {"result": "Server Error", "timestamp": str(e)}

@app.post("/diagnose")
async def diagnose_audio(file: UploadFile = File(...)):
    """تحليل الصوت وإرسال تنبيه لـ Odoo فوراً"""
    temp_path = f"temp_{file.filename}"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        # 1. التنبؤ باستخدام الذكاء الاصطناعي
        prediction = engine.predict_status(temp_path)
        print(f"🔍 [AI] Result: {prediction}")

        # 2. الأرشفة في SQLite
        conn = sqlite3.connect('sonoport_data.db')
        conn.execute('INSERT INTO diagnostics (timestamp, machine_id, result, confidence) VALUES (?, ?, ?, ?)',
                     (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Moteur_Port_01", prediction, 0.95))
        conn.commit()
        conn.close()

        # 3. الربط مع Odoo عند وجود عطل
        if prediction.lower() != "normal":
            try:
                common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common', allow_none=True)
                uid = common.authenticate(DB, USER, PASS, {})
                models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object', allow_none=True)
                
                new_id = models.execute_kw(DB, uid, PASS, 'maintenance.request', 'create', [{
                    'name': f"🚨 AI ALERT: {prediction}",
                    'priority': '3',
                    'maintenance_type': 'corrective',
                    'description': f"Acoustic anomaly detected: {prediction}\nDate: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                    'kanban_state': 'blocked' # يجعل البطاقة تظهر باللون الأحمر في Odoo
                }])
                print(f"✅ [ODOO] Alert created! ID: {new_id}")
            except Exception as odoo_e:
                print(f"❌ [ODOO SYNC FAILED]: {odoo_e}")

        return {"status": "success", "prediction": prediction}
    
    except Exception as e:
        print(f"❌ [GENERAL ERROR]: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@app.post("/complete_task")
async def complete_task(task_id: int = None, feedback: str = Body(...)):
    """إغلاق المهمة من تطبيق الأندرويد"""
    try:
        common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common', allow_none=True)
        uid = common.authenticate(DB, USER, PASS, {})
        models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object', allow_none=True)

        target_id = task_id
        if not target_id:
            task_list = models.execute_kw(DB, uid, PASS, 'maintenance.request', 'search', [[['archive', '=', False]]])
            if task_list: target_id = task_list[0]

        if target_id:
            models.execute_kw(DB, uid, PASS, 'maintenance.request', 'write', [
                [target_id], {
                    'description': f"🔧 TECH FEEDBACK: {feedback}",
                    'archive': True,
                    'kanban_state': 'done'
                }
            ])
            print(f"✅ [ODOO] Task {target_id} closed by technician.")
            return {"status": "success", "message": "Odoo Updated"}
        return {"status": "error", "message": "No active task"}
    except Exception as e:
        print(f"❌ [ODOO SYNC ERROR]: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # تشغيل السيرفر على 0.0.0.0 للسماح للهاتف بالاتصال
    uvicorn.run(app, host="0.0.0.0", port=8000)