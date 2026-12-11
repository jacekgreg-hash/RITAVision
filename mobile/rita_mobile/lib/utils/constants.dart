/// Constantes utilisées dans l'application RITA Mobile

class AppConstants {
  // Nom de l'application
  static const String appName = 'RITA Vision Mobile';
  static const String appVersion = '1.0.0';

  // Configuration API par défaut
  static const String defaultApiUrl = 'http://10.0.2.2:8000';
  static const String defaultApiKey = ''; // À configurer par l'utilisateur

  // Endpoints API
  static const String analysisEndpoint = '/api/v1/analysis';
  static const String healthEndpoint = '/api/v1/health';
  static const String historyEndpoint = '/api/v1/history';

  // Messages
  static const String noImageSelected = 'Aucune image sélectionnée';
  static const String selectImageHint = 'Sélectionnez ou prenez une photo pour analyser';
  static const String analyzing = 'Analyse en cours...';
  static const String analysisSuccess = 'Analyse terminée';
  static const String connectionError = 'Erreur de connexion au serveur';
  static const String timeoutError = 'Timeout: La requête a pris trop de temps';
  static const String apiError = 'Erreur de l\'API';
  static const String unknownError = 'Une erreur inattendue est survenue';

  // Limits
  static const int maxImageSizeMB = 10; // Taille max de l'image en Mo
  static const int maxImageWidth = 1920; // Largeur max pour l'envoi
  static const int maxImageHeight = 1080; // Hauteur max pour l'envoi
  static const int imageQuality = 85; // Qualité JPEG (0-100)

  // Temps
  static const Duration defaultTimeout = Duration(seconds: 30);
  static const Duration snackbarDuration = Duration(seconds: 3);
  static const Duration longSnackbarDuration = Duration(seconds: 5);

  // Couleurs
  static const int primaryColorValue = 0xFF1E88E5; // Bleu RITA
  static const int secondaryColorValue = 0xFFFFC107; // Ambre
  static const int successColorValue = 0xFF4CAF50; // Vert
  static const int warningColorValue = 0xFFFF9800; // Orange
  static const int errorColorValue = 0xFFF44336; // Rouge
}

/// Clés pour les préférences utilisateur (shared_preferences)
class PrefKeys {
  static const String apiUrl = 'api_url';
  static const String apiKey = 'api_key';
  static const String useMistral = 'use_mistral';
  static const String themeMode = 'theme_mode';
  static const String lastAnalysis = 'last_analysis';
  static const String analysisHistory = 'analysis_history';
}

/// Clés pour les arguments de navigation
class RouteArgs {
  static const String analysisResult = 'analysis_result';
  static const String imageFile = 'image_file';
}

/// Noms des routes
class RouteNames {
  static const String home = '/';
  static const String results = '/results';
  static const String settings = '/settings';
  static const String history = '/history';
  static const String camera = '/camera';
}
