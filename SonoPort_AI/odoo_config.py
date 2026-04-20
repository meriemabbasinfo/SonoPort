import xmlrpc.client

# محتوى ملف odoo_config.py
ODOO_URL = "http://localhost:8069"
ODOO_DB = "SonoPort_DB"  # تأكدي من كتابة اسم قاعدة البيانات هنا
ODOO_USER = "admin.sonoport@mail.com" # أو الإيميل الذي تستخدمينه للدخول
ODOO_PASS = "SonoPort2026" # كلمة المرور التي وضعناها في XML أو كلمة مرورك



def get_odoo_connection():
    try:
        # 1. الاتصال بمركز المصادقة
        common = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/common')
        uid = common.authenticate(DB, USER, PASS, {})
        
        if uid:
            print(f"✅ تم الاتصال بنجاح! معرف المستخدم: {uid}")
            # 2. إرجاع كائن لتنفيذ العمليات (Models) والمعرف
            models = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/object')
            return models, uid
        else:
            print("❌ فشل الاتصال: تأكدي من اسم المستخدم أو كلمة السر")
            return None, None
    except Exception as e:
        print(f"⚠️ خطأ في الاتصال: {e}")
        return None, None
    # هذا الجزء للاختبار فقط (سيتم حذفه لاحقاً)
if __name__ == "__main__":
    models, uid = get_odoo_connection()
    if uid:
        print(f"🚀 Success! Connection established with User ID: {uid}")