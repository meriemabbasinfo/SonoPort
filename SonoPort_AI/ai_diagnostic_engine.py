import librosa
import numpy as np
import os

class AiDiagnosticEngine:
    def __init__(self):
        # قاعدة البيانات: البصمات والعناوين
        self.known_features = []
        self.known_labels = []

    def _clean_audio(self, y):
        """تحسين جودة الصوت الملتقط من الميكروفون"""
        # 1. إزالة فترات الصمت في البداية والنهاية
        y_trimmed, _ = librosa.effects.trim(y)
        # 2. تطبيع الصوت (جعل مستوى الصوت موحداً)
        y_norm = librosa.util.normalize(y_trimmed)
        return y_norm

    def extract_fingerprint(self, file_path):
        """استخراج بصمة رقمية متطورة (40 MFCCs + Delta)"""
        try:
            # تحميل الصوت (مدة 4 ثوانٍ كافية جداً)
            y, sr = librosa.load(file_path, duration=4)
            
            # تنظيف الصوت
            y = self._clean_audio(y)
            
            # استخراج الـ MFCC الأساسي (40 معامل بدل 20 لزيادة الدقة)
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40)
            
            # حساب المتوسط (Mean) والانحراف المعياري (Std) لإضافة بُعد إحصائي
            mfccs_mean = np.mean(mfccs.T, axis=0)
            mfccs_std = np.std(mfccs.T, axis=0)
            
            # دمجهم في "متجه" واحد (Feature Vector)
            feature_vector = np.hstack([mfccs_mean, mfccs_std])
            
            # التطبيع النهائي (Scaling) لجعل القيم بين 0 و 1
            feature_vector = (feature_vector - np.min(feature_vector)) / (np.max(feature_vector) - np.min(feature_vector) + 1e-6)
            
            return feature_vector
        except Exception as e:
            print(f"❌ Erreur lors de l'extraction: {e}")
            return None

    def load_and_train(self, folder_path="training_data_live"):
        """مرحلة التعلم (Apprentissage)"""
        print("\n🧠 Système en phase d'apprentissage...")
        self.known_features = []
        self.known_labels = []

        if not os.path.exists(folder_path):
            print(f"⚠️ Dossier '{folder_path}' introuvable.")
            return

        for filename in os.listdir(folder_path):
            if filename.endswith(".wav"):
                path = os.path.join(folder_path, filename)
                fingerprint = self.extract_fingerprint(path)
                
                if fingerprint is not None:
                    self.known_features.append(fingerprint)
                    label = filename.split('.')[0]
                    self.known_labels.append(label)
                    print(f"✅ Signature apprise: {label}")

        print(f"✨ Apprentissage terminé avec {len(self.known_labels)} classes.")

    def predict_status(self, test_file_path):
        """مرحلة اتخاذ القرار باستخدام ارتباط بيرسون (Pearson Correlation)"""
        if not self.known_features:
            return "NON_ENTRAINE"

        # 1. استخراج بصمة الصوت الجديد
        test_fingerprint = self.extract_fingerprint(test_file_path)
        
        if test_fingerprint is None:
            return "ERREUR_LECTURE"

        # 2. مصفوفة لتخزين نسبة التشابه
        similarities = []

        for known_f in self.known_features:
            # حساب الارتباط (Correlation) بين -1 و 1
            corr = np.corrcoef(test_fingerprint, known_f)[0, 1]
            similarities.append(corr)

        # 3. اختيار الحالة ذات أعلى نسبة تشابه
        max_idx = np.argmax(similarities)
        max_similarity = similarities[max_idx]
        
        # 4. لزيادة الدقة: إذا كان التشابه ضعيفاً جداً (أقل من 0.4)
        if max_similarity < 0.4:
            return "Inconnu (Bruit dominant)"

        return self.known_labels[max_idx]