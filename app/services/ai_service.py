import os
import pickle
import pandas as pd
from flask import current_app
from app.models.complaint import Complaint

# Coba import scikit-learn, antisipasi jika belum terinstall
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.pipeline import make_pipeline
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

class AIService:
    def _get_model_path(self):
        # Simpan model di folder static agar mudah diakses path-nya
        return os.path.join(current_app.root_path, 'static', 'ai_model.pkl')

    def is_available(self):
        return SKLEARN_AVAILABLE

    def train_model(self):
        if not SKLEARN_AVAILABLE:
            return False, "Library scikit-learn belum terinstall. Jalankan 'pip install scikit-learn pandas'."

        # Ambil data dari database
        complaints = Complaint.query.all()
        if len(complaints) < 3:
            return False, "Data pengaduan terlalu sedikit untuk melatih AI (minimal 3 data)."

        # Siapkan dataset
        data = []
        for c in complaints:
            # Gabungkan judul dan deskripsi sebagai fitur teks
            text = f"{c.judul} {c.deskripsi}"
            data.append({'text': text, 'category': c.kategori})
        
        df = pd.DataFrame(data)
        
        X = df['text']
        y = df['category']
        
        # Split data jika cukup banyak, jika sedikit gunakan semua untuk training
        if len(df) >= 10:
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        else:
            X_train, y_train = X, y
            X_test, y_test = X, y 

        # Buat Pipeline: Vectorizer -> Naive Bayes Classifier
        model = make_pipeline(TfidfVectorizer(), MultinomialNB())
        model.fit(X_train, y_train)
        
        # Hitung akurasi
        predictions = model.predict(X_test)
        accuracy = accuracy_score(y_test, predictions)
        
        # Simpan model
        model_data = {
            'model': model,
            'accuracy': accuracy,
            'last_trained': pd.Timestamp.now().strftime('%d %B %Y, %H:%M')
        }
        
        with open(self._get_model_path(), 'wb') as f:
            pickle.dump(model_data, f)
            
        return True, f"Model berhasil dilatih dengan akurasi {accuracy*100:.1f}%"

    def reset_model(self):
        path = self._get_model_path()
        if os.path.exists(path):
            os.remove(path)
            return True, "Model AI berhasil direset."
        return False, "Model belum tersedia."

    def get_status(self):
        path = self._get_model_path()
        if os.path.exists(path):
            with open(path, 'rb') as f:
                data = pickle.load(f)
                return {
                    'active': True,
                    'accuracy': round(data.get('accuracy', 0) * 100, 1),
                    'last_trained': data.get('last_trained', '-')
                }
        return {'active': False, 'accuracy': 0, 'last_trained': '-'}

    def predict(self, text):
        path = self._get_model_path()
        if not os.path.exists(path) or not SKLEARN_AVAILABLE:
            return None
        
        try:
            with open(path, 'rb') as f:
                data = pickle.load(f)
                model = data['model']
                return model.predict([text])[0]
        except:
            return None

ai_service = AIService()
