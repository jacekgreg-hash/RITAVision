# RITA Vision — Guide d'Utilisation Mobile
**Version V3.9.0 — 29 octobre 2026**

---

**Auteur** : Mistral Vibe  
**Public cible** : Développeurs, administrateurs système, chefs de projet  
**Objectif** : Déployer RITA Vision pour une utilisation mobile

---

## 📋 Table des Matières

1. [Contexte et Objectifs](#1-contexte-et-objectifs)
2. [Propositions pour une Utilisation Mobile](#2-propositions-pour-une-utilisation-mobile)
   - [Solution 1 : Application Mobile + API Centrale (Recommandée)](#solution-1--application-mobile--api-centrale-recommandée)
   - [Solution 2 : API Mistral Uniquement](#solution-2--api-mistral-uniquement)
   - [Solution 3 : Application Mobile avec ONNX](#solution-3--application-mobile-avec-onnx)
   - [Solution 4 : Termux sur Android](#solution-4--termux-sur-android)
3. [Solution Choisie : Application Mobile + API Centrale](#3-solution-choisie--application-mobile--api-centrale)
   - [Architecture](#architecture)
   - [Étapes de Déploiement](#étapes-de-déploiement)
   - [Configuration](#configuration)
   - [Exemple de Code](#exemple-de-code)
4. [Comparatif des Solutions](#4-comparatif-des-solutions)
5. [Checklist de Déploiement](#5-checklist-de-déploiement)
6. [Page de Configuration](#6-page-de-configuration)
7. [Annexes](#7-annexes)

---

---

## 1. Contexte et Objectifs

### 1.1. Problématique
RITA Vision est un système de **classification tarifaire automatique** basé sur :
- **Vision par IA** (description des images)
- **OCR** (reconnaissance de texte)
- **Moteur tarifaire** (classement selon la nomenclature douanière TARIC)

**Problème** : Le système est conçu pour fonctionner sur un **serveur** (Python, FastAPI) et nécessite :
- Des modèles lourds (Florence-2 : ~2 Go, PaddleOCR : ~1 Go)
- Un environnement avec GPU (recommandé) ou CPU puissant
- Des dépendances Python (FastAPI, PIL, etc.)

**Objectif** : Rendre RITA Vision **accessible depuis un téléphone mobile**.

### 1.2. Contraintes Techniques
| Contrainte | Impact | Solution possible |
|-----------|--------|-------------------|
| Modèles lourds | Impossible sur mobile sans GPU | Déport sur serveur |
| Dépendances Python | Incompatibilité avec iOS/Android | API REST ou ONNX |
| Coût des API externes | Budget à maîtriser | Serveur dédié + cache |
| Sécurité | Données sensibles (photos) | Authentification + HTTPS |

---

---

## 2. Propositions pour une Utilisation Mobile

---

### Solution 1 : Application Mobile + API Centrale ✅ **RECOMMANDÉE**

#### Description
- **Serveur** : RITA Vision déployé sur un serveur (cloud, VPS, Raspberry Pi)
- **Client mobile** : Application (Flutter, React Native, ou PWA) qui envoie les photos au serveur
- **Flux** :
  ```
  Téléphone → [Photo] → API RITA (Serveur) → [Classement tarifaire] → Téléphone
  ```

#### Avantages
| Critère | Note | Détails |
|---------|------|---------|
| **Complexité** | ⭐⭐ | Déploiement serveur simple, app mobile basique |
| **Coût** | € | 1 serveur pour N utilisateurs |
| **Performance** | ⚡⚡⚡⚡⚡ | Traitement sur serveur avec GPU |
| **Sécurité** | 🔒🔒🔒 | Authentification, HTTPS, rate limiting |
| **Évolutivité** | 📈📈📈 | Ajout facile de nouveaux modèles |
| **Hors ligne** | ❌ | Nécessite une connexion Internet |

#### Inconvénients
- Nécessite un serveur dédié (ou cloud)
- Coût mensuel si hébergement cloud

#### Technos requises
- **Serveur** : Python 3.10+, FastAPI, Gunicorn, Nginx
- **Client** : Flutter (Dart) ou navigateur web (PWA)

#### Temps estimé
| Étape | Durée | Compétences |
|-------|-------|-------------|
| Déploiement serveur | 2h | Admin système |
| Développement app mobile | 4h | Flutter/Dart |
| Tests | 1h | Développeur |
| **Total** | **7h** | |

---

---

### Solution 2 : API Mistral Uniquement

#### Description
Utiliser **uniquement les API Mistral** (vision + OCR) depuis une application mobile, sans déporter sur un serveur RITA Vision.

#### Avantages
| Critère | Note | Détails |
|---------|------|---------|
| **Complexité** | ⭐ | Pas de serveur à déployer |
| **Coût** | €€€ | Chaque appel à Mistral API a un coût |
| **Performance** | ⚡⚡⚡ | Dépend du réseau et de Mistral |
| **Sécurité** | 🔒🔒 | HTTPS, mais données envoyées à Mistral |
| **Évolutivité** | 📈📈 | Limitée par les quotas Mistral |
| **Hors ligne** | ❌ | Nécessite Internet |

#### Inconvénients
- **Coût variable** : ~$0.002 par appel (à vérifier sur [Mistral Pricing](https://mistral.ai/pricing/))
- **Moins sécurisé** : Les photos sont envoyées à un tiers (Mistral)
- **Pas de persistance** : Aucune historique des analyses
- **Logique tarifaire à implémenter** : Il faut recoder le moteur tarifaire dans l'app mobile

#### Technos requises
- **Client** : Flutter/Dart ou Kotlin/Swift
- **API** : Mistral Vision API, Mistral OCR API

#### Temps estimé
| Étape | Durée | Compétences |
|-------|-------|-------------|
| Création app mobile | 6h | Flutter/Dart |
| Intégration API Mistral | 2h | Développeur |
| Implémentation moteur tarifaire | 8h | Développeur |
| **Total** | **16h** | |

---

---

### Solution 3 : Application Mobile avec ONNX

#### Description
Convertir les modèles (Florence-2, PaddleOCR) en **format ONNX** et les exécuter directement sur le téléphone via **ONNX Runtime**.

#### Avantages
| Critère | Note | Détails |
|---------|------|---------|
| **Complexité** | ⭐⭐⭐⭐ | Conversion ONNX + intégration mobile |
| **Coût** | € | Pas de coût d'API, mais coût de développement |
| **Performance** | ⚡⚡ | Dépend du téléphone (lent sans GPU) |
| **Sécurité** | 🔒🔒🔒 | Données locales, pas d'envoi externe |
| **Évolutivité** | 📈 | Difficile à maintenir |
| **Hors ligne** | ✅ | Fonctionne sans Internet |

#### Inconvénients
- **Très complexe** : Nécessite une expertise en ML mobile
- **Modèles lourds** : Florence-2 pèse ~2 Go → peut ne pas tenir sur tous les téléphones
- **Performance limitée** : Lente sur les téléphones sans GPU
- **Maintenance difficile** : Mise à jour des modèles complexe

#### Technos requises
- **Modèles** : PyTorch → ONNX
- **Mobile** : ONNX Runtime (Android/iOS)
- **Langages** : Kotlin (Android), Swift (iOS), C++

#### Temps estimé
| Étape | Durée | Compétences |
|-------|-------|-------------|
| Conversion ONNX | 4h | Data Scientist |
| Intégration Android | 10h | Développeur Android |
| Intégration iOS | 10h | Développeur iOS |
| Implémentation moteur tarifaire | 8h | Développeur |
| **Total** | **32h** | |

---

---

### Solution 4 : Termux sur Android

#### Description
Installer **Termux** (terminal Android) et exécuter RITA Vision directement sur le téléphone.

#### Avantages
| Critère | Note | Détails |
|---------|------|---------|
| **Complexité** | ⭐⭐⭐ | Configuration Termux + Python |
| **Coût** | Gratuit | Pas de coût supplémentaire |
| **Performance** | ⚡ | Très lent sans GPU |
| **Sécurité** | 🔒 | Données locales |
| **Évolutivité** | 📈 | Limitée par les ressources du téléphone |
| **Hors ligne** | ✅ | Fonctionne sans Internet |

#### Inconvénients
- **Très lent** : Termux n'a pas de GPU → Florence-2 sera très lent (plusieurs minutes par image)
- **Mémoire limitée** : Risque de crash sur les téléphones avec < 4 Go RAM
- **Pas adapté pour le grand public** : Interface en ligne de commande
- **Pas de persistance** : Base SQLite non optimisée pour mobile

#### Technos requises
- **App** : Termux (Android uniquement)
- **Environnement** : Python 3.10+, pip

#### Temps estimé
| Étape | Durée | Compétences |
|-------|-------|-------------|
| Configuration Termux | 1h | Utilisateur technique |
| Déploiement RITA | 1h | Développeur |
| **Total** | **2h** | |

---

---

## 3. Solution Choisie : Application Mobile + API Centrale

### 3.1. Justification du Choix

| Critère | Poids | Solution 1 | Solution 2 | Solution 3 | Solution 4 |
|---------|-------|------------|------------|------------|------------|
| **Complexité** | 30% | ⭐⭐ (8/10) | ⭐ (10/10) | ⭐⭐⭐⭐ (2/10) | ⭐⭐⭐ (4/10) |
| **Coût** | 25% | € (7/10) | €€€ (3/10) | € (6/10) | Gratuit (10/10) |
| **Performance** | 20% | ⚡⚡⚡⚡⚡ (10/10) | ⚡⚡⚡ (7/10) | ⚡⚡ (5/10) | ⚡ (3/10) |
| **Sécurité** | 15% | 🔒🔒🔒 (10/10) | 🔒🔒 (7/10) | 🔒🔒🔒 (9/10) | 🔒 (5/10) |
| **Évolutivité** | 10% | 📈📈📈 (10/10) | 📈📈 (7/10) | 📈 (5/10) | 📈 (3/10) |
| **Total** | **100%** | **9.5/10** | **6.8/10** | **5.6/10** | **5.9/10** |

**Vainqueur : Solution 1 avec 9.5/10**

---

### 3.2. Architecture

```
┌─────────────────────┐       ┌─────────────────────────────────────────────────┐
│                     │       │                                             │
│   📱 TÉLÉPHONE       │──────▶│                    SERVEUR                      │
│                     │       │                                             │
│  ┌───────────────┐  │       │  ┌─────────────────────────────────────────┐   │
│  │               │  │       │  │                                         │   │
│  │  Application   │  │       │  │  ┌─────────────┐  ┌─────────────┐       │   │
│  │  Mobile       │  │       │  │  │             │  │             │       │   │
│  │  (Flutter/PWA)│  │       │  │  │  FastAPI   │  │  RITA Vision │       │   │
│  │               │  │       │  │  │  (Uvicorn) │  │  (Engine)    │       │   │
│  └───────────────┘  │       │  │  └─────────────┘  └─────────────┘       │   │
│        ▲           │       │  │                                         │   │
│        │           │       │  │  ┌─────────────┐  ┌─────────────┐       │   │
│  📷 Photo       │       │  │  │  Florence-2  │  │  PaddleOCR  │       │   │
│  📤 Envoi HTTP  │──────▶│  │  │  (CPU/GPU)  │  │  (Service)   │       │   │
│  📥 Résultat     │◀──────│  │  └─────────────┘  └─────────────┘       │   │
│  (JSON)         │       │  │                                         │   │
│  🔐 X-API-Key   │       │  │  ┌─────────────┐                             │   │
│                 │       │  │  │  SQLite      │  (Persistance)               │   │
│                 │       │  │  │  (Analyses)   │                             │   │
│                 │       │  │  └─────────────┘                             │   │
└─────────────────────┘       └─────────────────────────────────────────────────┘
```

---

### 3.3. Étapes de Déploiement

#### Étape 1 : Préparer le Serveur

##### 1.1. Choisir une plateforme
| Plateforme | Coût | Recommandé | Notes |
|------------|------|------------|-------|
| **VPS (OVH, DigitalOcean)** | ~5-20€/mois | ✅ | GPU disponible (ex: OVH GPU) |
| **Raspberry Pi 4/5** | ~100-150€ | ✅ | Local, économe |
| **AWS EC2 (g4dn.xlarge)** | ~0.50-2€/h | ⚠️ | GPU NVIDIA, cher |
| **Google Cloud** | Variable | ⚠️ | GPU disponible |
| **Azure** | Variable | ⚠️ | GPU disponible |

**Recommandation** : **Raspberry Pi 5 (16 Go RAM) + SSD** pour un usage local/réseau interne.

##### 1.2. Installer les dépendances

**Sur Ubuntu/Debian** :
```bash
# Mettre à jour le système
sudo apt update && sudo apt upgrade -y

# Installer Python 3.10+ et dépendances
sudo apt install -y python3 python3-pip python3-venv git nginx

# Installer ONNX Runtime (optionnel, pour optimisation)
pip install onnxruntime

# Installer les dépendances GPU (si disponible)
sudo apt install -y nvidia-cuda-toolkit  # Pour NVIDIA
```

**Sur Raspberry Pi (OS 64-bit)** :
```bash
# Installer Python 3.11
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip python3-venv git

# Installer les dépendances pour PaddleOCR
pip install paddleocr paddlepaddle
```

##### 1.3. Cloner et configurer RITA Vision

```bash
# Cloner le dépôt
cd /opt
sudo git clone https://github.com/votre-repo/RITA_Vision_V3_MISTRAL.git
sudo chown -R $USER:$USER RITA_Vision_V3_MISTRAL
cd RITA_Vision_V3_MISTRAL

# Créer un environnement virtuel
python3 -m venv venv
source venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt
pip install -r requirements_florence.txt

# Configurer l'environnement (.env)
cat > .env << EOF
# Moteurs
VISION_ENGINE=florence
OCR_ENGINE=paddle
TEXT_LLM_PROVIDER=ollama

# Authentification (OBLIGATOIRE pour la production)
RITA_API_AUTH_ENABLED=1
RITA_API_KEY=votre_clé_sécurisée_générée_avec_openssl_rand_hex_32

# Rate limiting
RITA_RATE_LIMIT=120

# Journalisation
RITA_LOG_ACCESS=1
RITA_LOG_DIR=/var/log/rita

# Persistance
RITA_DB_PATH=/var/lib/rita/rita.sqlite

# Répertoire de données
RITA_DATA_PATH=/var/lib/rita
EOF

# Générer la base tarifaire (si non existante)
python tools/import_taric.py

# Créer les répertoires de données
sudo mkdir -p /var/log/rita /var/lib/rita
sudo chown -R $USER:$USER /var/log/rita /var/lib/rita
```

##### 1.4. Configurer Gunicorn + Nginx

**Fichier `rita.service` (systemd)** :
```ini
[Unit]
Description=RITA Vision API Server
After=network.target

[Service]
User=rita
Group=rita
WorkingDirectory=/opt/RITA_Vision_V3_MISTRAL
Environment="PATH=/opt/RITA_Vision_V3_MISTRAL/venv/bin"
ExecStart=/opt/RITA_Vision_V3_MISTRAL/venv/bin/gunicorn -w 4 -k uvicorn.workers.UvicornWorker server.main:app --bind 0.0.0.0:8000
Restart=always

[Install]
WantedBy=multi-user.target
```

**Installation** :
```bash
# Créer un utilisateur dédié
sudo adduser rita
sudo usermod -aG sudo rita

# Copier le service
sudo cp rita.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable rita
sudo systemctl start rita

# Configurer Nginx
sudo apt install -y nginx
sudo nano /etc/nginx/sites-available/rita
```

**Fichier `/etc/nginx/sites-available/rita`** :
```nginx
server {
    listen 80;
    server_name rita.votre-domaine.com;

    # Redirection HTTPS
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name rita.votre-domaine.com;

    ssl_certificate /etc/letsencrypt/live/rita.votre-domaine.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/rita.votre-domaine.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
    }

    # Limite de taille des uploads
    client_max_body_size 20M;
}
```

**Activer Nginx** :
```bash
sudo ln -s /etc/nginx/sites-available/rita /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

##### 1.5. Configurer Let's Encrypt (HTTPS)

```bash
# Installer Certbot
sudo apt install -y certbot python3-certbot-nginx

# Obtenir un certificat
sudo certbot --nginx -d rita.votre-domaine.com

# Renouvellement automatique
sudo certbot renew --dry-run
```

##### 1.6. Démarrer PaddleOCR Service

```bash
# Dans un screen/tmux
screen -S paddle_ocr
source /opt/RITA_Vision_V3_MISTRAL/venv/bin/activate
cd /opt/RITA_Vision_V3_MISTRAL
%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe tools/paddle_ocr_service.py
# Ctrl+A, D pour détacher
```

##### 1.7. Vérifier le déploiement

```bash
# Vérifier que l'API répond
curl http://localhost:8000/health

# Vérifier que Nginx proxy fonctionne
curl https://rita.votre-domaine.com/health

# Vérifier PaddleOCR
curl http://localhost:8010/health
```

---

### 3.4. Configuration

#### Fichier `.env` complet

```ini
# --- Recherche web ---
SEARXNG_URL=http://127.0.0.1:8080

# --- Moteurs interchangeables ---
VISION_ENGINE=florence
OCR_ENGINE=paddle
TEXT_LLM_PROVIDER=ollama

# --- API Mistral (si VISION_ENGINE=mistral ou OCR_ENGINE=mistral) ---
MISTRAL_API_KEY=votre_clé_mistral
MISTRAL_VISION_MODEL=mistral-large-latest
MISTRAL_OCR_MODEL=mistral-ocr-latest
MISTRAL_TEXT_MODEL=mistral-small-latest

# --- Vision (Florence-2) ---
FLORENCE_MODEL=microsoft/Florence-2-base
FLORENCE_DEVICE=cpu
FLORENCE_DTYPE=float32
FLORENCE_NUM_BEAMS=3
RITA_PRELOAD=1

# --- OCR (PaddleOCR) ---
PADDLE_OCR_URL=http://127.0.0.1:8010
PADDLE_OCR_TIMEOUT=30
PADDLE_OCR_MIN_SCORE=0.50

# --- LLM texte (Ollama) ---
OLLAMA_TEXT_URL=http://127.0.0.1:11434/api/generate
TEXT_MODEL=qwen3:0.6b

# --- Recherche externe ---
EXTERNAL_DEADLINE_S=20
EXTERNAL_IMAGE_WORKERS=4
EXTERNAL_MAX_IMAGES=24

# --- Sécurité (NOUVELLES EN V3.9.0) ---
RITA_API_AUTH_ENABLED=1
RITA_API_KEY=votre_clé_sécurisée
RITA_RATE_LIMIT=120
RITA_LOG_ACCESS=1
RITA_LOG_DIR=/var/log/rita
RITA_LOG_REQUEST_BODY=0

# --- Persistance ---
RITA_DB_PATH=/var/lib/rita/rita.sqlite
MAX_UPLOAD_MB=15

# --- Chemin des données ---
RITA_DATA_PATH=/var/lib/rita
```

---

### 3.5. Exemple de Code

#### Application Flutter Complète

**Fichier `pubspec.yaml`** :
```yaml
name: rita_mobile
description: Application mobile pour RITA Vision
publish_to: 'none'
version: 1.0.0+1

environment:
  sdk: '>=3.0.0 <4.0.0'

dependencies:
  flutter:
    sdk: flutter
  http: ^0.13.5
  image_picker: ^0.8.7
  camera: ^0.10.0+1
  permission_handler: ^10.4.0
  shared_preferences: ^2.2.1
  intl: ^0.18.1

dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^2.0.0

flutter:
  uses-material-design: true
  assets:
    - assets/
```

---

**Fichier `lib/main.dart`** :
```dart
import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';
import 'package:permission_handler/permission_handler.dart';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'RITA Vision Mobile',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.blue),
        useMaterial3: true,
      ),
      home: const RITAHomePage(),
    );
  }
}

class RITAHomePage extends StatefulWidget {
  const RITAHomePage({super.key});

  @override
  State<RITAHomePage> createState() => _RITAHomePageState();
}

class _RITAHomePageState extends State<RITAHomePage> {
  final ImagePicker _picker = ImagePicker();
  String _apiUrl = 'https://rita.votre-domaine.com/api/v1/analysis';
  String _apiKey = 'votre_clé_api';
  String _result = '';
  bool _loading = false;
  File? _imageFile;

  Future<void> _pickImage() async {
    // Demander la permission
    var status = await Permission.camera.request();
    if (!status.isGranted) {
      status = await Permission.storage.request();
      if (!status.isGranted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Permission reférée')),
        );
        return;
      }
    }

    final XFile? image = await _picker.pickImage(
      source: ImageSource.camera,
      preferredCameraDevice: CameraDevice.rear,
    );

    if (image != null) {
      setState(() {
        _imageFile = File(image.path);
      });
    }
  }

  Future<void> _analyzeImage() async {
    if (_imageFile == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Veuillez sélectionner une image')),
      );
      return;
    }

    setState(() {
      _loading = true;
      _result = 'Analyse en cours...';
    });

    try {
      var request = http.MultipartRequest('POST', Uri.parse(_apiUrl));
      request.headers['X-API-Key'] = _apiKey;
      request.files.add(
        await http.MultipartFile.fromPath(
          'image',
          _imageFile!.path,
        ),
      );

      var response = await request.send();
      if (response.statusCode == 200) {
        var responseBody = await response.stream.bytesToString();
        var jsonResult = jsonDecode(responseBody);
        
        setState(() {
          _loading = false;
          _result = _formatResult(jsonResult);
        });
      } else {
        var error = await response.stream.bytesToString();
        setState(() {
          _loading = false;
          _result = 'Erreur ${response.statusCode}: $error';
        });
      }
    } catch (e) {
      setState(() {
        _loading = false;
        _result = 'Erreur: $e';
      });
    }
  }

  String _formatResult(dynamic json) {
    if (json is! Map<String, dynamic>) {
      return json.toString();
    }

    final produit = json['produit'] ?? {};
    final classement = json['classement'] ?? {};
    final candidats = classement['candidats'] ?? [];
    
    final sb = StringBuffer();
    sb.writeln('=== RÉSULTAT D\'ANALYSE ===');
    sb.writeln();
    sb.writeln('**Produit:**');
    sb.writeln('  - Objet: ${produit['objet'] ?? 'Non identifié'}');
    sb.writeln('  - Marque: ${produit['marque'] ?? 'Non identifiée'}');
    sb.writeln('  - Couleurs: ${produit['couleurs']?.join(', ') ?? 'Non détectées'}');
    sb.writeln();
    
    if (candidats.isNotEmpty) {
      final top = candidats[0];
      sb.writeln('**Classement tarifaire:**');
      sb.writeln('  - Code: ${top['code'] ?? 'Non trouvé'}');
      sb.writeln('  - Désignation: ${top['designation'] ?? ''}');
      sb.writeln('  - Confiance: ${top['confiance'] ?? 0}');
      sb.writeln();
    }

    sb.writeln('**Statut:** ${classement['statut'] ?? 'Inconnu'}');
    if (classement['questions'] != null && classement['questions'].isNotEmpty) {
      sb.writeln();
      sb.writeln('**Questions:**');
      for (var q in classement['questions']) {
        sb.writeln('  - ${q['question']}');
      }
    }

    return sb.toString();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('RITA Vision Mobile'),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () {
              // TODO: Ajouter une page de configuration
            },
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Zone d'image
            if (_imageFile != null) ...[
              Image.file(
                _imageFile!,
                height: 200,
                fit: BoxFit.cover,
              ),
              const SizedBox(height: 16),
            ],

            // Boutons
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: [
                ElevatedButton.icon(
                  onPressed: _pickImage,
                  icon: const Icon(Icons.camera_alt),
                  label: const Text('Prendre photo'),
                ),
                ElevatedButton.icon(
                  onPressed: _analyzeImage,
                  icon: const Icon(Icons.analyze),
                  label: const Text('Analyser'),
                ),
              ],
            ),

            const SizedBox(height: 24),

            // Résultat
            if (_loading) ...[
              const Center(child: CircularProgressIndicator()),
              const SizedBox(height: 16),
            ],

            if (_result.isNotEmpty) ...[
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16.0),
                  child: Text(
                    _result,
                    style: const TextStyle(fontFamily: 'monospace'),
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
```

---

### 3.6. Version Web (PWA)

Pour une solution encore plus simple, créer un fichier `index.html` :

```html
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RITA Vision Mobile</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { padding: 20px; }
        #preview { max-width: 100%; max-height: 300px; object-fit: cover; }
        #result { white-space: pre-wrap; font-family: monospace; background: #f8f9fa; padding: 15px; border-radius: 5px; }
        .btn-group { margin-bottom: 20px; }
    </style>
</head>
<body>
    <div class="container">
        <h1 class="text-center mb-4">RITA Vision Mobile</h1>
        
        <div class="card mb-4">
            <div class="card-body text-center">
                <img id="preview" class="img-fluid mb-3" style="display: none;" />
                <div class="btn-group">
                    <button onclick="takePhoto()" class="btn btn-primary">
                        <i class="bi bi-camera"></i> Prendre une photo
                    </button>
                    <button onclick="selectFile()" class="btn btn-secondary">
                        <i class="bi bi-image"></i> Sélectionner un fichier
                    </button>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header">
                <h5>Résultat de l'analyse</h5>
            </div>
            <div class="card-body">
                <div id="loading" class="text-center" style="display: none;">
                    <div class="spinner-border text-primary" role="status"></div>
                    <span> Analyse en cours...</span>
                </div>
                <div id="result"></div>
            </div>
        </div>

        <div class="card mt-4">
            <div class="card-header">
                <h5>Configuration</h5>
            </div>
            <div class="card-body">
                <div class="mb-3">
                    <label for="apiUrl" class="form-label">URL de l'API</label>
                    <input type="text" class="form-control" id="apiUrl" 
                           value="https://rita.votre-domaine.com/api/v1/analysis" placeholder="https://...">
                </div>
                <div class="mb-3">
                    <label for="apiKey" class="form-label">Clé API</label>
                    <input type="password" class="form-control" id="apiKey" placeholder="Votre clé API">
                </div>
            </div>
        </div>
    </div>

    <script>
        let currentFile;

        function selectFile() {
            const input = document.createElement('input');
            input.type = 'file';
            input.accept = 'image/*';
            input.capture = 'environment';
            input.onchange = (e) => {
                const file = e.target.files[0];
                if (file) {
                    currentFile = file;
                    const reader = new FileReader();
                    reader.onload = (event) => {
                        document.getElementById('preview').src = event.target.result;
                        document.getElementById('preview').style.display = 'block';
                    };
                    reader.readAsDataURL(file);
                }
            };
            input.click();
        }

        function takePhoto() {
            const input = document.createElement('input');
            input.type = 'file';
            input.accept = 'image/*';
            input.capture = 'camera';
            input.onchange = (e) => {
                const file = e.target.files[0];
                if (file) {
                    currentFile = file;
                    const reader = new FileReader();
                    reader.onload = (event) => {
                        document.getElementById('preview').src = event.target.result;
                        document.getElementById('preview').style.display = 'block';
                    };
                    reader.readAsDataURL(file);
                }
            };
            input.click();
        }

        async function analyze() {
            if (!currentFile) {
                alert('Veuillez sélectionner une image');
                return;
            }

            const apiUrl = document.getElementById('apiUrl').value;
            const apiKey = document.getElementById('apiKey').value;

            if (!apiUrl || !apiKey) {
                alert('Veuillez configurer l\'URL de l\'API et la clé API');
                return;
            }

            document.getElementById('loading').style.display = 'block';
            document.getElementById('result').textContent = '';

            try {
                const formData = new FormData();
                formData.append('image', currentFile);

                const response = await fetch(apiUrl, {
                    method: 'POST',
                    headers: {
                        'X-API-Key': apiKey
                    },
                    body: formData
                });

                if (response.ok) {
                    const result = await response.json();
                    document.getElementById('result').textContent = formatResult(result);
                } else {
                    const error = await response.text();
                    document.getElementById('result').textContent = `Erreur ${response.status}: ${error}`;
                }
            } catch (error) {
                document.getElementById('result').textContent = `Erreur: ${error}`;
            } finally {
                document.getElementById('loading').style.display = 'none';
            }
        }

        function formatResult(data) {
            let output = '=== RÉSULTAT D\'ANALYSE ===\n\n';
            
            if (data.produit) {
                output += '**Produit:**\n';
                output += `  - Objet: ${data.produit.objet || 'Non identifié'}\n`;
                output += `  - Marque: ${data.produit.marque || 'Non identifiée'}\n`;
                if (data.produit.couleurs) {
                    output += `  - Couleurs: ${data.produit.couleurs.join(', ')}\n`;
                }
                output += '\n';
            }

            if (data.classement && data.classement.candidats) {
                output += '**Classement tarifaire:**\n';
                const top = data.classement.candidats[0];
                output += `  - Code: ${top.code || 'Non trouvé'}\n`;
                output += `  - Désignation: ${top.designation || ''}\n`;
                output += `  - Confiance: ${top.confiance || 0}\n`;
                output += '\n';
            }

            if (data.classement && data.classement.statut) {
                output += `**Statut:** ${data.classement.statut}\n`;
            }

            if (data.classement && data.classement.questions) {
                output += '\n**Questions:**\n';
                data.classement.questions.forEach(q => {
                    output += `  - ${q.question}\n`;
                });
            }

            return output;
        }

        // Rendre le bouton Analyser disponible
        document.addEventListener('DOMContentLoaded', () => {
            const analyzeBtn = document.createElement('button');
            analyzeBtn.className = 'btn btn-success mt-3';
            analyzeBtn.innerHTML = '<i class="bi bi-search"></i> Analyser';
            analyzeBtn.onclick = analyze;
            
            const btnGroup = document.querySelector('.btn-group');
            if (btnGroup) {
                btnGroup.appendChild(analyzeBtn);
            }
        });
    </script>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css">
</body>
</html>
```

---

## 4. Comparatif des Solutions

| Critère | Solution 1 | Solution 2 | Solution 3 | Solution 4 |
|---------|-----------|-----------|-----------|-----------|
| **Complexité de déploiement** | ⭐⭐ | ⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| **Coût mensuel** | € (serveur) | €€€ (API calls) | € (développement) | Gratuit |
| **Performance** | ⚡⚡⚡⚡⚡ | ⚡⚡⚡ | ⚡⚡ | ⚡ |
| **Sécurité** | 🔒🔒🔒 | 🔒🔒 | 🔒🔒🔒 | 🔒 |
| **Hors ligne** | ❌ | ❌ | ✅ | ✅ |
| **Évolutivité** | 📈📈📈 | 📈📈 | 📈 | 📈 |
| **Maintenance** | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ |
| **Temps de développement** | 7h | 16h | 32h | 2h |
| **Public cible** | Entreprises | Développeurs | Experts ML | Développeurs |
| **Recommandation** | ✅ **Oui** | ⚠️ Si pas de serveur | ❌ Non | ❌ Non |

---

## 5. Checklist de Déploiement

### ✅ Avant le déploiement

- [ ] **Serveur prêt** :
  - [ ] Système d'exploitation installé (Ubuntu 22.04+, Raspberry Pi OS 64-bit)
  - [ ] Python 3.10+ installé
  - [ ] Git installé
  - [ ] Accès SSH configuré

- [ ] **RITA Vision installé** :
  - [ ] Dépôt cloné
  - [ ] Environnement virtuel créé
  - [ ] Dépendances installées (`pip install -r requirements.txt`)
  - [ ] Base tarifaire générée (`python tools/import_taric.py`)

- [ ] **Sécurité configurée** :
  - [ ] `RITA_API_AUTH_ENABLED=1`
  - [ ] `RITA_API_KEY` définie (clé sécurisée)
  - [ ] `RITA_RATE_LIMIT` configuré (ex: 120)
  - [ ] `RITA_LOG_ACCESS=1` (optionnel)

- [ ] **Services configurés** :
  - [ ] Gunicorn pour FastAPI
  - [ ] Nginx pour le reverse proxy
  - [ ] Let's Encrypt pour HTTPS
  - [ ] PaddleOCR service démarré (port 8010)
  - [ ] SearXNG démarré (si recherche web utilisée)

- [ ] **Tests validés** :
  - [ ] `curl http://localhost:8000/health` → 200 OK
  - [ ] `curl https://votre-domaine.com/health` → 200 OK
  - [ ] `curl -H "X-API-Key: ..." https://votre-domaine.com/api/v1/analysis -F "image=@test.jpg"` → 200 OK

### ✅ Après le déploiement

- [ ] **Application mobile** :
  - [ ] Développée (Flutter ou PWA)
  - [ ] Configurée avec l'URL et la clé API
  - [ ] Testée sur Android/iOS

- [ ] **Monitoring** :
  - [ ] Logs vérifiés (`/var/log/rita/access.log`)
  - [ ] Rate limiting testé (60 requêtes/min)
  - [ ] Authentification testée (401/403/200)

- [ ] **Documentation** :
  - [ ] Guide utilisateur écrit
  - [ ] Configuration sauvegardée
  - [ ] Procédures de secours documentées

---

## 6. Page de Configuration

Cette page est la **référence complète des variables de configuration** de RITA Vision.
Toute la configuration se fait via un fichier `.env` à la racine du dépôt :

```bash
cp .env.example .env   # puis éditer .env
# .env.local (optionnel) surcharge .env — pratique en dev, il est ignoré par git
```

> ⚠️ **Ne jamais committer le vrai `.env`** (clés API, secrets). Après toute modification,
> redémarrer le serveur : `venv/Scripts/python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8000`

### 6.1. Sécurité (obligatoire avant toute exposition publique)

| Variable | Défaut | Description |
|----------|--------|-------------|
| `RITA_API_AUTH_ENABLED` | `0` | `1` = toutes les requêtes exigent l'en-tête `X-API-Key` (prod), `0` = dev local uniquement |
| `RITA_API_KEY` | *(vide)* | Clé attendue si l'auth est activée. Générer avec `openssl rand -hex 32` |
| `RITA_RATE_LIMIT` | `60` | Requêtes par minute et par IP (`0` = désactivé) |
| `RITA_LOG_ACCESS` | `0` | `1` = journal JSON par requête dans `RITA_LOG_DIR/access.log` |
| `RITA_LOG_DIR` | `data/logs` | Répertoire des logs d'accès |
| `RITA_LOG_REQUEST_BODY` | `0` | `1` = loggue aussi les corps de requête (**déconseillé**, RGPD) |

### 6.2. Moteurs d'analyse (interchangeables)

| Variable | Défaut | Description |
|----------|--------|-------------|
| `VISION_ENGINE` | `mistral` | Vision : `mistral` (API) ou `florence` (local, gratuit) |
| `OCR_ENGINE` | `mistral` | OCR : `mistral` (API) ou `paddle` (service local) |
| `TEXT_LLM_PROVIDER` | `ollama` | LLM texte : `ollama` (local) ou `mistral` |
| `MISTRAL_API_KEY` | *(vide)* | Clé API Mistral (obligatoire si un moteur = `mistral`) |
| `MISTRAL_VISION_MODEL` / `MISTRAL_OCR_MODEL` / `MISTRAL_TEXT_MODEL` | `pixtral-12b-2409` / `mistral-ocr-latest` / `mistral-small-latest` | Modèles Mistral utilisés |
| `FLORENCE_MODEL` / `FLORENCE_DEVICE` / `FLORENCE_DTYPE` / `FLORENCE_NUM_BEAMS` | `microsoft/Florence-2-base` / `cpu` / `float32` / `3` | Vision locale Florence-2 |
| `RITA_PRELOAD` | `1` | `1` = précharger Florence au démarrage, `0` = chargement à la première requête |
| `PADDLE_OCR_URL` / `PADDLE_OCR_TIMEOUT` / `PADDLE_OCR_MIN_SCORE` | `http://127.0.0.1:8010` / `30` / `0.50` | Service PaddleOCR ; lignes OCR sous le score sont écartées des preuves |
| `OLLAMA_TEXT_URL` / `TEXT_MODEL` / `TEXT_LLM_TIMEOUT` / `TEXT_LLM_MAX_ITEMS` | `http://127.0.0.1:11434/api/generate` / `qwen3:0.6b` / `35` / `8` | LLM texte local (extraction de modèles) |

### 6.3. Recherche externe (conditionnelle)

La recherche web (SearXNG, puis DuckDuckGo en secours) ne se déclenche que si le
score local est inférieur au seuil ci-dessous ; analyses typiques : 1–6 s.

| Variable | Défaut | Description |
|----------|--------|-------------|
| `RITA_EXTERNAL_SEARCH_SKIP_SCORE` | `0.82` | Seuil : au-dessus, pas de recherche externe |
| `SEARXNG_URL` | `http://127.0.0.1:8080` | Instance SearXNG (recherche web primaire) |
| `BRAVE_SEARCH_API_KEY` | *(vide)* | Clé Brave Search (secours) |
| `EXTERNAL_DEADLINE_S` | `20` | Budget temps total de la recherche externe (s) |
| `EXTERNAL_IMAGE_WORKERS` / `EXTERNAL_MAX_IMAGES` | `4` / `24` | Parallélisme et nombre max d'images web comparées |

### 6.4. Limites, cache et hygiène

| Variable | Défaut | Description |
|----------|--------|-------------|
| `MAX_UPLOAD_MB` | `15` | Taille maximale d'une image uploadée (Mo) |
| `WEB_IMAGE_CACHE_MAX_FILES` / `WEB_IMAGE_CACHE_MAX_AGE_DAYS` / `WEB_IMAGE_CACHE_PURGE_EVERY` | `300` / `7` / `50` | Cache des images web téléchargées |
| `STOPWORD_FREQ_MIN` / `STOPWORD_FREQ_PCT` | `5000` / `0.05` | Seuils de la stoplist fréquentielle FR (par milliard / % des libellés) |
| `NICE_CLASSES` | *(vide)* | Liste de classes de Nice (ex. `9,25`) pour restreindre le classement |

### 6.5. Marques EUTM (EUIPO) et coûts estimés (§22)

| Variable | Défaut | Description |
|----------|--------|-------------|
| `EUIPO_CLIENT_ID` / `EUIPO_CLIENT_SECRET` | *(vide)* | Credentials du portail développeur EUIPO (inscription KYC sur `dev.euipo.europa.eu`), utilisés par `python tools/import_brands.py --fetch` |
| `EUIPO_API_BASE` / `EUIPO_TOKEN_URL` | portail EUIPO | Endpoints API EUIPO (surchariables rarement utiles) |
| `RITA_TARIF_VISION_EUR` / `RITA_TARIF_OCR_EUR` / `RITA_TARIF_WEB_EUR` / `RITA_TARIF_LLM_EUR` | `0` | Coûts unitaires (EUR) injectés dans `cout_estime_eur` de la réponse §22 |

### 6.6. Persistance

| Variable | Défaut | Description |
|----------|--------|-------------|
| `RITA_DB_PATH` | `data/rita.sqlite` | Base SQLite de persistance |
| `RITA_FISCAL_DB_PATH` | `data/tariff/fiscal.sqlite` | Base tarifaire (générée par `tools/import_taric.py`) |

### 6.7. Configuration côté application mobile

L'app mobile doit être configurée avec **l'URL de base de l'API** et, en production,
la **clé API** envoyée dans l'en-tête `X-API-Key` de chaque requête :

```dart
// lib/config.dart — exemple
const String apiBaseUrl = 'https://rita.votre-domaine.com'; // ou http://10.0.2.2:8000 en dev Android

final response = await http.post(
  Uri.parse('$apiBaseUrl/api/v1/analysis'),
  headers: {'X-API-Key': apiKey}, // obligatoire si RITA_API_AUTH_ENABLED=1
  body: imageBytes,
);
```

> En développement local, pointez vers `http://10.0.2.2:8000` (émulateur Android)
> ou l'IP LAN du serveur, avec `RITA_API_AUTH_ENABLED=0`.

---

## 7. Annexes

### 7.1. Générer une clé API sécurisée

```bash
# Linux/macOS
openssl rand -hex 32

# Windows (PowerShell)
-join ((48..57) + (65..90) + (97..122) | Get-Random -Count 32 | % {[char]$_})
```

### 7.2. Commandes utiles

```bash
# Redémarrer les services
sudo systemctl restart rita nginx

# Voir les logs
sudo tail -f /var/log/rita/access.log
sudo journalctl -u rita -f

# Tester l'API
curl -v https://rita.votre-domaine.com/health
curl -H "X-API-Key: votre_clé" -F "image=@test.jpg" https://rita.votre-domaine.com/api/v1/analysis

# Mettre à jour RITA Vision
cd /opt/RITA_Vision_V3_MISTRAL
git pull
source venv/bin/activate
pip install -r requirements.txt -r requirements_florence.txt
sudo systemctl restart rita
```

### 7.3. Dépannage

| Problème | Cause possible | Solution |
|----------|----------------|----------|
| API ne répond pas | Gunicorn non démarré | `sudo systemctl status rita` |
| 502 Bad Gateway | Nginx mal configuré | `sudo nginx -t` |
| 401 Unauthorized | Clé API manquante | Vérifier `RITA_API_KEY` |
| 403 Forbidden | Clé API invalide | Régénérer la clé |
| 429 Too Many Requests | Rate limit dépassé | Attendre ou augmenter `RITA_RATE_LIMIT` |
| 500 Internal Error | Erreur serveur | `sudo journalctl -u rita -n 50` |
| Image non traitée | PaddleOCR non démarré | `curl http://localhost:8010/health` |
| lent | Pas de GPU | Utiliser `VISION_ENGINE=mistral` |

### 7.4. Ressources

- **Documentation officielle** : [RITA Vision README](../README.md)
- **Changelog** : [CHANGELOG_V3_9_0.md](../CHANGELOG_V3_9_0.md)
- **RGPD** : [RGPD.md](../RGPD.md)
- **Flutter** : [https://flutter.dev](https://flutter.dev)
- **FastAPI** : [https://fastapi.tiangolo.com](https://fastapi.tiangolo.com)

---

---

*Document généré par Mistral Vibe — V3.9.0 — 29/10/2026*
*Pour ouvrir ce document dans LibreOffice : Fichier → Ouvrir → Sélectionner ce fichier*
