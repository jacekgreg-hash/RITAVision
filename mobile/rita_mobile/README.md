# RITA Mobile - Application Flutter

Application mobile pour interagir avec l'API **RITA Vision**. Permet de prendre des photos ou de sélectionner des images depuis la galerie, puis d'envoyer ces images à l'API centrale pour analyse.

## 📋 Fonctionnalités

- ✅ Sélection d'images depuis la galerie
- ✅ Prise de photos avec la caméra
- ✅ Envoi à l'API RITA Vision
- ✅ Affichage des résultats avec détection des fallbacks
- ✅ Gestion des erreurs (connexion, timeout, etc.)
- 🔜 Historique des analyses (à implémenter)
- 🔜 Configuration de l'URL et clé API (à implémenter)
- 🔜 Design avancé et thématique

## 🛠 Prérequis

- [Flutter SDK](https://flutter.dev/docs/get-started/install) (>= 3.0.0)
- [Dart SDK](https://dart.dev/get-dart) (>= 3.0.0)
- Un appareil Android/iOS ou un émulateur
- L'API RITA Vision démarrée localement ou accessible

## 🚀 Installation

### 1. Cloner le projet
```bash
cd RITA_Vision_V3_MISTRAL
# Le projet mobile est dans mobile/rita_mobile/
```

### 2. Installer les dépendances
```bash
cd mobile/rita_mobile
flutter pub get
```

### 3. Configurer l'URL de l'API

Par défaut, l'application utilise `http://10.0.2.2:8000` pour se connecter à l'API locale (fonctionne avec l'émulateur Android).

Pour tester sur un appareil physique, utilisez l'IP de votre machine locale :
- Exemple : `http://192.168.1.xx:8000`

**À implémenter** : Un écran de paramètres pour configurer l'URL et la clé API.

### 4. Démarrer l'API RITA
```bash
# Dans le dossier racine du projet RITA
python -m uvicorn server.main:app --reload --port 8000
```

### 5. Lancer l'application
```bash
# Sur émulateur Android
flutter run

# Sur appareil iOS
flutter run -d iPhone
```

## 📁 Structure du projet

```
lib/
├── api/
│   └── rita_client.dart      # Client API pour communiquer avec RITA
├── models/
│   └── analysis_result.dart  # Modèles de données (freezed)
├── screens/
│   ├── home_screen.dart      # Écran principal (sélection + analyse)
│   └── result_screen.dart    # Écran de résultats
├── widgets/
│   └── (à créer)             # Composants réutilisables
└── main.dart                 # Point d'entrée de l'application
```

## 📄 Modèles de données

Les modèles utilisent [freezed](https://pub.dev/packages/freezed) pour la génération automatique de code (toJson/fromJson, copyWith, etc.).

Pour générer le code après modification des modèles :
```bash
flutter pub run build_runner build
```

## 🔧 Configuration

### Variables d'environnement

Créez un fichier `.env` dans le dossier racine du projet Flutter :
```env
API_BASE_URL=http://10.0.2.2:8000
API_KEY=votre_clé_api_ici
```

**À implémenter** : Chargement de ces variables via [flutter_dotenv](https://pub.dev/packages/flutter_dotenv).

### Pour les émulateurs

| Plateforme | URL à utiliser |
|------------|----------------|
| Android Emulator | `http://10.0.2.2:8000` |
| iOS Simulator | `http://localhost:8000` |
| Appareil physique | `http://<IP_locale>:8000` |

## 🧪 Tests

### Tester la connexion API

1. Démarrez l'API RITA
2. Lancez l'application
3. Au démarrage, un message "API RITA connectée ✅" devrait apparaître

### Tester l'analyse

1. Sélectionnez une image depuis la galerie
2. Cliquez sur "Analyser l'image"
3. Les résultats devraient s'afficher avec :
   - Le moteur utilisé (Mistral ou fallback)
   - La légende vision
   - Le texte OCR
   - Les candidats identifiés
   - La décision finale

## 📝 Notes

### Gestion des fallbacks

L'application affiche clairement quand un fallback a eu lieu :
- Une bordure jaune/orange entoure la section "Moteurs utilisés"
- Un message d'avertissement est affiché
- Les noms des moteurs incluent "(fallback)"

### Dépendances principales

- `http`: Pour les requêtes HTTP
- `image_picker`: Pour sélectionner des images
- `camera`: Pour prendre des photos (à implémenter)
- `freezed_annotation`: Pour les modèles de données

## 🎯 Prochaines étapes

1. [x] Structure de base du projet
2. [x] Client API RITA
3. [x] Écran principal (Home)
4. [x] Écran de résultats
5. [ ] Historique des analyses
6. [ ] Écran de paramètres (URL + clé API)
7. [ ] Intégration de la caméra
8. [ ] Amélioration du design
9. [ ] Tests unitaires
10. [ ] Documentation complète

## 📬 Problèmes connus

- L'URL de l'API est actuellement codée en dur dans `home_screen.dart`
- La clé API n'est pas encore configurable via l'interface
- Les modèles freezed nécessitent `flutter pub run build_runner build` après modification

## 🤝 Contribution

Ce projet fait partie de **RITA Vision V3**. Pour toute question ou suggestion, consultez le repository principal.
