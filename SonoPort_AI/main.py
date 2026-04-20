import xmlrpc.client
from odoo_config import ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASS

def send_ai_alert_to_odoo(fault_name, confidence):
    common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common')
    uid = common.authenticate(ODOO_DB, ODOO_USER, ODOO_PASS, {})
    models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object')

    # البحث عن معرف (ID) مدير الصيانة في النظام
    manager_id = models.execute_kw(ODOO_DB, uid, ODOO_PASS, 'res.users', 'search', [[['login', '=', 'admin.sonoport@mail.com']]])

    # إنشاء الطلب وتوجيهه للمدير
    vals = {
        'name': f'⚠️ AI Alert: {fault_name} (Confidence: {confidence}%)',
        'user_id': manager_id[0] if manager_id else uid, # تعيين المدير كمسؤول
        'maintenance_type': 'corrective',
        'priority': '3', # أولوية قصوى
        'description': f'SonoPort AI detected an acoustic anomaly. Please inspect the crane immediately.'
    }
    
    request_id = models.execute_kw(ODOO_DB, uid, ODOO_PASS, 'maintenance.request', 'create', [vals])
    print(f"✅ Alert sent to Maintenance Manager. Request ID: {request_id}")
    # تأكدي أن هذه الأسطر في نهاية الملف تماماً ومحاذية لليسار (خلاف أي def)
if __name__ == "__main__":
    print("--- Testing SonoPort Connection ---")
    try:
        # استدعاء الدالة يدوياً للتجربة
        # استبدلي 'Bearing Damage' بنوع العطل الذي تريدينه
        request_id = send_ai_alert_to_odoo("Bearing Damage", 98.2)
        
        if request_id:
            print(f"✅ SUCCESS! Request ID {request_id} created in Odoo.")
            print("Check Odoo -> Maintenance -> Maintenance Requests now.")
        else:
            print("❌ Failed: Function returned None.")
    except Exception as e:
        print(f"❌ Error occurred: {e}")