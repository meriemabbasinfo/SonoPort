import sqlite3
from fastapi import FastAPI, File, UploadFile, HTTPException
import uvicorn
import shutil
import os
from datetime import datetime
# استيراد المحرك الخاص بكِ
from ai_diagnostic_engine import AiDiagnosticEngine

app = FastAPI(title="SonoPort AI - Logic & Data Tier")

# 1. إنشاء نسخة من المحرك
engine = AiDiagnosticEngine()

# --- إعداد قاعدة البيانات ---
def init_db():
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

def save_diagnostic(machine_id, result, confidence):
    conn = sqlite3.connect('sonoport_data.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO diagnostics (timestamp, machine_id, result, confidence)
        VALUES (?, ?, ?, ?)
    ''', (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), machine_id, result, confidence))
    conn.commit()
    conn.close()

# 2. تدريب المحرك عند تشغيل السيرفر
@app.on_event("startup")
async def startup_event():
    init_db()
    print("🚀 Initializing AI Training...")
    if os.path.exists("training_data_live"):
        engine.load_and_train("training_data_live")
    else:
        print("⚠️ Warning: training_data_live folder not found!")

# --- الـ API Endpoints ---

@app.post("/diagnose")
async def diagnose_audio(file: UploadFile = File(...)):
    temp_path = f"temp_{file.filename}"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        # التنبؤ بالحالة
        prediction = engine.predict_status(temp_path)
        
        # حفظ النتيجة في قاعدة البيانات
        save_diagnostic("Moteur_Port_01", prediction, 0.85)
        
        return {
            "status": "success",
            "prediction": prediction,
            "saved_to_db": True
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@app.get("/latest_status")
async def get_latest_status():
    conn = sqlite3.connect('sonoport_data.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    # جلب آخر تشخيص تم تسجيله ليقرأه تطبيق الأندرويد
    cursor.execute('SELECT result, timestamp FROM diagnostics ORDER BY id DESC LIMIT 1')
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    else:
        # حالة افتراضية في حال كانت قاعدة البيانات فارغة
        return {"result": "Optimal", "timestamp": "No data"}

@app.get("/history")
async def get_history():
    conn = sqlite3.connect('sonoport_data.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM diagnostics ORDER BY timestamp DESC')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# --- تشغيل السيرفر ---
# ملاحظة: host="0.0.0.0" ضروري جداً لكي يرى هاتف الـ Galaxy حاسوبك
if __name__ == "__main__":
    import uvicorn
    # تغيير 127.0.0.1 إلى 0.0.0.0 ضروري جداً هنا
    uvicorn.run(app, host="0.0.0.0", port=8000)