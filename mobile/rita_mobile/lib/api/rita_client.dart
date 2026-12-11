import 'dart:convert';
import 'dart:async';
import 'package:universal_io/io.dart';
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';
import 'package:image_picker/image_picker.dart';

/// Client pour communiquer avec l'API RITA Vision
/// Gère l'envoi d'images et la réception des résultats d'analyse
class RitaClient {
  final String baseUrl;
  final String apiKey;
  final Duration timeout;

  /// Crée un client RITA
  /// 
  /// Args:
  ///   baseUrl: URL de base de l'API (ex: http://10.0.2.2:8000 pour émulateur Android)
  ///   apiKey: Clé API pour l'authentification
  ///   timeout: Durée maximale pour les requêtes (défaut: 30 secondes)
  RitaClient({
    required this.baseUrl,
    required this.apiKey,
    this.timeout = const Duration(seconds: 30),
  });

  /// Analyse une image via l'API RITA
  /// 
  /// Args:
  ///   imageFile: Fichier image à analyser (XFile pour compatibilité web)
  /// 
  /// Returns:
  ///   Map contenant les données de l'analyse
  /// 
  /// Throws:
  ///   RitaApiException si l'API retourne une erreur
  ///   TimeoutException si la requête dépasse le timeout
  ///   SocketException si problème de connexion
  Future<Map<String, dynamic>> analyzeImage(XFile imageFile) async {
    try {
      var request = http.MultipartRequest(
        'POST',
        Uri.parse('$baseUrl/api/v1/analysis'),
      );

      // Ajouter l'image à la requête (compatible web)
      final imageBytes = await imageFile.readAsBytes();
      String fileName = imageFile.name;
      
      // Sur le web, imageFile.name peut être vide ou sans extension
      // Générer un nom par défaut si nécessaire
      if (fileName.isEmpty || !fileName.contains('.')) {
        fileName = 'upload_${DateTime.now().millisecondsSinceEpoch}.jpg';
      }
      
      // Détecter le type MIME à partir de l'extension du fichier
      final extension = fileName.split('.').last.toLowerCase();
      MediaType contentType;
      switch (extension) {
        case 'png':
          contentType = MediaType('image', 'png');
          break;
        case 'webp':
          contentType = MediaType('image', 'webp');
          break;
        case 'bmp':
          contentType = MediaType('image', 'bmp');
          break;
        default:
          contentType = MediaType('image', 'jpeg');
      }
      
      // Pour le web, si on a des bytes mais pas de content-type fiable,
      // on peut essayer de détecter à partir des magic bytes
      if (extension == fileName.split('.').last.toLowerCase() && 
          imageBytes.length >= 8) {
        // Détection rapide à partir des premiers bytes
        final header = String.fromCharCodes(imageBytes.take(8).toList());
        if (header.startsWith('\x89PNG')) {
          contentType = MediaType('image', 'png');
          fileName = fileName.replaceAll(RegExp(r'\.[^.]+$'), '.png');
        } else if (header.startsWith('RIFF') && imageBytes.length > 12) {
          // WebP signature
          contentType = MediaType('image', 'webp');
          fileName = fileName.replaceAll(RegExp(r'\.[^.]+$'), '.webp');
        } else if (header.startsWith('BM')) {
          contentType = MediaType('image', 'bmp');
          fileName = fileName.replaceAll(RegExp(r'\.[^.]+$'), '.bmp');
        }
      }
      
      request.files.add(
        http.MultipartFile.fromBytes(
          'image',
          imageBytes,
          filename: fileName,
          contentType: contentType,
        ),
      );

      // Ajouter les headers
      if (apiKey.isNotEmpty) {
        request.headers['X-API-Key'] = apiKey;
      }
      request.headers['Accept'] = 'application/json';

      // Envoyer la requête avec timeout
      final response = await request.send().timeout(timeout);

      // Lire la réponse
      final responseBody = await response.stream.bytesToString();

      if (response.statusCode == 200) {
        // Parser la réponse JSON
        try {
          final data = jsonDecode(responseBody) as Map<String, dynamic>;
          
          // Vérifier si l'API a retourné une erreur dans le body
          if (data.containsKey('error')) {
            throw RitaApiException(
              message: data['error']?.toString() ?? 'Erreur inconnue',
              statusCode: response.statusCode,
            );
          }
          
          return data;
        } catch (e) {
          throw RitaApiException(
            message: 'Erreur de parsing JSON: $e',
            statusCode: response.statusCode,
            rawResponse: responseBody,
          );
        }
      } else if (response.statusCode == 422) {
        // Erreur de validation FastAPI - extraire les détails
        try {
          final errorData = jsonDecode(responseBody) as Map<String, dynamic>;
          final detail = errorData['detail'] ?? errorData.toString();
          throw RitaApiException(
            message: 'Erreur de validation: $detail',
            statusCode: response.statusCode,
            rawResponse: responseBody,
          );
        } catch (e) {
          throw RitaApiException(
            message: 'Erreur 422: Données invalides. Vérifiez que vous envoyez une image valide (JPEG, PNG, WebP, BMP) et que le fichier n\'est pas trop grand (max 15 Mo). Details: $responseBody',
            statusCode: response.statusCode,
            rawResponse: responseBody,
          );
        }
      } else {
        throw RitaApiException(
          message: 'Erreur API: ${response.statusCode} - $responseBody',
          statusCode: response.statusCode,
        );
      }
    } catch (e) {
      if (e is SocketException) {
        throw RitaApiException(
          message: 'Impossible de se connecter à l\'API: ${e.message}',
          statusCode: 0,
          isConnectionError: true,
        );
      }
      if (e is TimeoutException) {
        throw RitaApiException(
          message: 'Timeout: La requête a pris trop de temps',
          statusCode: 0,
          isTimeout: true,
        );
      }
      throw RitaApiException(
        message: 'Erreur inattendue: $e',
        statusCode: 0,
      );
    }
  }

  /// Vérifie la santé de l'API
  Future<Map<String, dynamic>> checkHealth() async {
    try {
      final headers = {'Accept': 'application/json'};
      if (apiKey.isNotEmpty) {
        headers['X-API-Key'] = apiKey;
      }
      final response = await http.get(
        Uri.parse('$baseUrl/api/v1/health'),
        headers: headers,
      ).timeout(timeout);

      if (response.statusCode == 200) {
        return jsonDecode(response.body) as Map<String, dynamic>;
      } else {
        throw RitaApiException(
          message: 'Health check échoué: ${response.statusCode}',
          statusCode: response.statusCode,
        );
      }
    } catch (e) {
      if (e is SocketException) {
        throw RitaApiException(
          message: 'Impossible de se connecter: ${e.message}',
          statusCode: 0,
          isConnectionError: true,
        );
      }
      throw RitaApiException(
        message: 'Erreur health check: $e',
        statusCode: 0,
      );
    }
  }
}

/// Exception personnalisée pour les erreurs API RITA
class RitaApiException implements Exception {
  final String message;
  final int statusCode;
  final bool isConnectionError;
  final bool isTimeout;
  final String? rawResponse;

  const RitaApiException({
    required this.message,
    this.statusCode = 0,
    this.isConnectionError = false,
    this.isTimeout = false,
    this.rawResponse,
  });

  @override
  String toString() {
    return 'RitaApiException: $message (code: $statusCode)';
  }

  /// Message utilisateur-friendly
  String get userMessage {
    if (isConnectionError) {
      return 'Impossible de se connecter au serveur. Vérifiez votre connexion réseau et que l\'API RITA est démarrée.';
    }
    if (isTimeout) {
      return 'La requête a pris trop de temps. Réessayez avec une image plus petite.';
    }
    if (statusCode == 401) {
      return 'Clé API invalide. Vérifiez vos paramètres dans les réglages.';
    }
    if (statusCode == 404) {
      return 'Endpoint API non trouvé. Vérifiez l\'URL de l\'API.';
    }
    if (statusCode >= 500) {
      return 'Erreur serveur. Vérifiez que l\'API RITA est correctement démarrée.';
    }
    return message;
  }
}
