import librosa
import numpy as np

def extract_voice_features(file_path):
    # Load audio
    y, sr = librosa.load(file_path, sr=16000)
    
    # Extract MFCC features (Mel-frequency cepstral coefficients)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
    
    # Average across time for a single fixed-length vector
    features = np.mean(mfcc.T, axis=0)
    return features

def compare_voices(voice1_path, voice2_path):
    feat1 = extract_voice_features(voice1_path)
    feat2 = extract_voice_features(voice2_path)

    # Cosine similarity
    sim = np.dot(feat1, feat2) / (np.linalg.norm(feat1) * np.linalg.norm(feat2))
    return float(sim)
