# 📱 Guide de déploiement mobile - RITA Vision V3.9.1

**Date :** 30 octobre 2024  
**Version :** 1.0  
**Statut :** Documentation officielle pour le passage à la version mobile

---

## 🎯 Sommaire

1. [Prérequis](#-prérequis)
2. [Configuration du projet Flutter](#-configuration-du-projet-flutter)
3. [Connexion au serveur backend](#-connexion-au-serveur-backend)
4. [Génération des fichiers nécessaires](#-génération-des-fichiers-nécessaires)
5. [Lancement de l'application](#-lancement-de-lapplication)
6. [Vérification de la connexion](#-vérification-de-la-connexion)
7. [Dépannage](#-dépannage)
8. [Configuration réseau avancée](#-configuration-réseau-avancée)
9. [Historique des étapes](#-historique-des-étapes)

---

## 📋 1️⃣ Prérequis

### Sur votre PC (backend)
- ✅ **Serveur RITA Vision V3.9.1** opérationnel
- ✅ **Clé API Mistral** configurée dans `.env.local` (optionnel mais recommandé)
- ✅ **Port 8000** accessible sur votre réseau local

### Sur votre machine de développement
- [Flutter SDK](https://flutter.dev/docs/get-started/install) **>= 3.0.0**
- [Dart SDK](https://dart.dev/get-dart) **>= 3.0.0**
- Un **émulateur Android/iOS** ou un **téléphone physique**
- **Git** installé

### Vérification des prérequis
```bash
flutter doctor
```
*Tous les checks doivent être ✅ (sauf éventuellement Android Studio/Xcode si vous n'en avez pas besoin)*

---

## 🛠️ 2️⃣ Configuration du projet Flutter

### Cloner ou naviguer vers le projet mobile
```bash
cd /c/Users/jacek/Downloads/RITA_Vision_V3_MISTRAL/RITA_Vision_V3_MISTRAL/mobile/rita_mobile
```

### Installer les dépendances
```bash
flutter pub get
```

### Structure du projet
```
rita_mobile/
├── lib/
│   ├── api/
│   │   └── rita_client.dart      # Client API pour communiquer avec RITA
│   ├── models/
│   │   └── analysis_result.dart  # Modèles de données (freezed)
│   ├── screens/
│   │   ├── home_screen.dart      # Écran principal
│   │   └── result_screen.dart    # Écran de résultats
│   ├── utils/
│   │   └── constants.dart        # Constantes et clés de navigation
│   └── widgets/
│       ├── loading_overlay.dart  # Widgets de chargement
│       └── error_dialog.dart      # Widgets de dialogues
├── pubspec.yaml                  # Dépendances Flutter
└── README.md                     # Documentation générale
```

---

## 🔗 3️⃣ Connexion au serveur backend

### Trouver votre IP locale

#### Sur Windows :
```cmd
ipconfig
```
*Cherchez **"Adresse IPv4"** sous votre carte réseau active (ex: `192.168.1.100`)*

#### Sur Mac/Linux :
```bash
ifconfig | grep "inet " | grep -v 127.0.0.1
# ou
ip a | grep "inet " | grep -v 127.0.0.1
```

### Configurer l'application

**Éditer le fichier** `lib/screens/home_screen.dart` :

Trouvez cette section (vers la ligne 20) :
```dart
// Configuration du client API
final RitaClient _client = RitaClient(
  baseUrl: 'http://10.0.2.2:8000', // URL pour émulateur Android
  apiKey: '', // À configurer via les paramètres
);
```

**Remplacez par l'IP de votre PC :**
```dart
// Pour un téléphone physique sur le même réseau WiFi
final RitaClient _client = RitaClient(
  baseUrl: 'http://192.168.1.100:8000', // Remplacez par VOTRE IP
  apiKey: '',
);
```

> ⚠️ **IMPORTANT :** Utilisez `10.0.2.2` uniquement pour l'**émulateur Android**. Pour un **téléphone physique**, utilisez votre **IP locale**. Pour l'**iOS Simulator**, utilisez `localhost` ou `127.0.0.1`.

---

## ⚙️ 4️⃣ Génération des fichiers nécessaires

Les modèles utilisent **[freezed](https://pub.dev/packages/freezed)** pour la génération automatique de code.

```bash
flutter pub run build_runner build
```

Ce événement génère les fichiers `*.g.dart` nécessaires dans `lib/models/` :
- `analysis_result.g.dart`

> ⚠️ **À exécuter après toute modification des modèles** dans `analysis_result.dart`

---

## 🚀 5️⃣ Lancement de l'application

### Démarrer le serveur backend

Dans un terminal **séparé** :
```bash
cd /c/Users/jacek/Downloads/RITA_Vision_V3_MISTRAL/RITA_Vision_V3_MISTRAL
python -m uvicorn server.main:app --reload
```

### Sur émulateur Android

```bash
# Lister les émulateurs disponibles
flutter emulators --launch <nom_emulateur>

# Lancer l'application
flutter run
```

### Sur iPhone (iOS Simulator)

```bash
flutter run -d iPhone
```

### Sur téléphone physique Android

1. **Activer le mode développeur** sur votre téléphone
   - Allez dans **Paramètres > À propos du téléphone**
   - Appuyez 7 fois sur **Numéro de build**
   - Retour à **Paramètres > Options pour les développeurs**
   - Activez **Débogage USB**

2. **Connecter votre téléphone** via câble USB

3. **Autoriser le débogage USB** sur votre téléphone

4. **Lancer l'application** :
```bash
# Voir les appareils connectés
flutter devices

# Lancer sur un appareil spécifique
flutter run -d <device_id>
```

---

## ✅ 6️⃣ Vérification de la connexion

### Au démarrage
- L'application affiche un **message** : **"API RITA connectée ✅"** dans une SnackBar verte
- Si vous voyez **"Impossible de se connecter"** → [Dépannage](#-dépannage)

### Test complet

1. Sélectionnez une image depuis la **galerie** ou la **caméra**
2. Cliquez sur **"Analyser l'image"**
3. Vérifiez que les résultats s'affichent avec :
   - ✅ **Moteur utilisé** : `mistral` (si votre clé API est valide)
   - ✅ **Légende vision** : Description de l'image
   - ✅ **Texte OCR** : Texte extrait de l'image
   - ✅ **Candidats** : Liste des produits identifiés
   - ✅ **Décision finale** : Classification recommandée

### Vérification des métadonnées
Dans l'écran de résultats, la carte **"Moteurs utilisés"** doit afficher :
- **Vision:** `mistral` (ou `florence (fallback)` si Mistral est indisponible)
- **OCR:** `mistral` (ou `paddle (fallback)` si Mistral est indisponible)

---

## 🔧 7️⃣ Dépannage

### ❌ "Impossible de se connecter au serveur"

**Causes possibles :**
1. **Serveur non démarré** → Vérifiez que `python -m uvicorn server.main:app` est en cours d'exécution
2. **Mauvaise IP** → Vérifiez votre IP locale avec `ipconfig` ou `ifconfig`
3. **Firewall** → Autorisez le port 8000 dans votre firewall
4. **Réseau différent** → Votre téléphone et votre PC doivent être sur le **même réseau WiFi**

**Solution :**
```bash
# Tester la connexion depuis votre PC
curl http://localhost:8000/health

# Tester depuis votre téléphone (remplacez l'IP)
curl http://192.168.1.100:8000/health
```

### ❌ "Timeout"

**Causes possibles :**
- Connexion réseau lente
- Image trop grande
- Serveur surchargé

**Solution :**
- Réduisez la taille de l'image avant l'envoi
- Vérifiez que votre connexion WiFi est stable
- Attendez que le modèle Florence-2 soit complètement chargé (si fallback)

### ❌ "No device found"

**Solution :**
```bash
# Vérifier les appareils connectés
flutter devices

# Si aucun appareil, vérifiez :
# - USB Debugging est activé
# - Le câble USB fonctionne
# - Les drivers ADB sont installés (Windows)
```

### ❌ Erreur freezed / modèles manquants

**Solution :**
```bash
flutter pub get
flutter pub run build_runner build
```

---

## 🌐 8️⃣ Configuration réseau avancée

### Utiliser ngrok pour tester hors du réseau local

1. Installer ngrok :
```bash
npm install -g ngrok
```

2. Exposer votre serveur :
```bash
ngrok http 8000
```

3. Copier l'URL ngrok (ex: `https://abc123.ngrok.io`)

4. Dans l'application, utiliser :
```dart
baseUrl: 'https://abc123.ngrok.io'
```

> ⚠️ **Attention :** ngrok génère une URL publique. Ne l'utilisez pas pour des données sensibles sans protection.

### Configurer dynamiquement l'URL via l'application

*(À implémenter dans une future version)*

Ajouter un écran de paramètres pour permettre à l'utilisateur de :
- Entrer l'URL du serveur
- Entrer la clé API (si nécessaire)
- Sauvegarder les préférences

Exemple de code à ajouter :
```dart
// Dans lib/utils/constants.dart
class PrefKeys {
  static const String apiUrl = 'api_url';
  static const String apiKey = 'api_key';
}

// Utiliser shared_preferences pour sauvegarder
final prefs = await SharedPreferences.getInstance();
await prefs.setString(PrefKeys.apiUrl, 'http://192.168.1.100:8000');
```

---

## 📜 9️⃣ Historique des étapes

| Date | Étape | Statut | Responsable |
|------|-------|--------|-------------|
| 29 oct 2024 | Création du projet Flutter | ✅ | Jacek |
| 29 oct 2024 | Implémentation du client API | ✅ | Jacek |
| 29 oct 2024 | Création des écrans (Home, Results) | ✅ | Jacek |
| 29 oct 2024 | Ajout des widgets (loading, error dialogs) | ✅ | Jacek |
| 29 oct 2024 | Configuration des modèles freezed | ✅ | Jacek |
| 30 oct 2024 | Test du fallback (V3.9.1) | ✅ | Vibe |
| 30 oct 2024 | **Enregistrement de la clé API Mistral** | ✅ | Jacek |
| 30 oct 2024 | **Validation du système complet** | ✅ | Vibe |
| 30 oct 2024 | **Documentation du déploiement mobile** | ✅ | Vibe |

---

## 🎯 Prochaines étapes recommandées

- [ ] Implémenter un écran de **paramètres** pour configurer l'URL et la clé API
- [ ] Ajouter un **historique des analyses** dans l'application
- [ ] Intégrer la **caméra native** (au lieu de juste ImagePicker)
- [ ] Améliorer le **design UI/UX** (thème, animations)
- [ ] Ajouter des **tests unitaires** pour le client API
- [ ] Implémenter la **gestion des erreurs** plus avancée

---

## 📚 Ressources utiles

- [Documentation Flutter](https://flutter.dev/docs)
- [Package http](https://pub.dev/packages/http)
- [Package image_picker](https://pub.dev/packages/image_picker)
- [Package freezed](https://pub.dev/packages/freezed)
- [RITA Vision Backend Documentation](README.md)

---

## 💬 Support

Pour toute question ou problème :
1. Vérifiez ce guide
2. Consultez les logs du serveur (`python -m uvicorn server.main:app`)
3. Testez avec `curl` pour isoler le problème

---

**🎉 Votre application mobile RITA Vision est prête à être déployée !**
